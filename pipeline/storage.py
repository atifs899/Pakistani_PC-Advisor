"""File publication journal. Readers see complete files, one replacement at a time."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil


@contextmanager
def exclusive(folder):
    """Hold an OS file lock for the lifetime of an update or rollback."""
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "pipeline.lock").open("a+b") as handle:
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError("Another pipeline update is running") from exc
        yield


def write_json(path, value):
    """Replace a journal or report only after the complete JSON has been written."""
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, allow_nan=False), encoding="utf-8")
    temp.replace(path)


def digest(path):
    """Return a file checksum, using None to represent an absent file in the journal."""
    if not path.exists():
        return None
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def outputs(stage, mode, saved):
    """Yield publishable files for this mode without republishing cached raw inputs."""
    if mode != "train":
        yield from (stage / "data/processed").glob("*.csv")
        if not saved:
            yield from (stage / "data/raw").glob("*.csv")
        yield from (stage / "data/external").glob("*")
    if mode != "prices":
        yield from (stage / "models").glob("*")


def restore(home, journal):
    """Verify the entire journal before undoing a publication or resuming recovery."""
    run = journal.parent
    changes = json.loads(journal.read_text(encoding="utf-8"))
    # Check all files before reverting any. A pending run may be partly restored.
    work = []
    for key, (before, after) in changes.items():
        rel = Path(key)
        if (rel.parent.as_posix() not in {"models", "data/raw", "data/processed", "data/external"}
                or not (home / rel).resolve().is_relative_to(home.resolve())):
            raise ValueError(f"Invalid backup path {key}")
        dest = home / rel
        backup = run / "backup" / rel
        current = digest(dest)
        if current == before and journal.name == "pending.json":
            continue
        if current != after or digest(backup) != before:
            raise ValueError(f"File changed or backup incomplete for {key}. Refusing rollback.")
        work.append((dest, backup, run / "withdrawn" / rel))
    pending = run / "pending.json"
    if journal != pending:
        journal.replace(pending)
    for dest, backup, withdrawn in work:
        if backup.exists():
            temp = run / "restoring.tmp"
            shutil.copyfile(backup, temp)
            temp.replace(dest)
        else:
            withdrawn.parent.mkdir(parents=True, exist_ok=True)
            dest.replace(withdrawn)
    pending.replace(run / "restored.json")


def publish(home, run, stage, mode, saved):
    """Back up changed files, journal replacements and restore on an interrupted write."""
    changes = {}
    for source in outputs(stage, mode, saved):
        rel = source.relative_to(stage)
        dest = home / rel
        before, after = digest(dest), digest(source)
        if before == after:
            continue
        if before:
            backup = run / "backup" / rel
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dest, backup)
        changes[rel.as_posix()] = (before, after)
    if not changes:
        return 0
    pending = run / "pending.json"
    write_json(pending, changes)
    try:
        for key in changes:
            dest = home / key
            dest.parent.mkdir(parents=True, exist_ok=True)
            (stage / key).replace(dest)
        pending.replace(run / "published.json")
    except BaseException:
        restore(home, pending)
        raise
    return len(changes)
