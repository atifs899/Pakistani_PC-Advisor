import json

from preprocessing.blender import aggregate, score


def run(value):
    return [dict(device_info=dict(device_type="CPU", compute_devices=[
                    dict(name="AMD Ryzen 5 5600X 6-Core Processor", type="CPU")]),
                 scene=dict(label=scene), system_info=dict(num_cpu_sockets=1),
                 stats=dict(samples_per_minute=value), blender_version=dict(label="5.0.0"))
            for scene in ("monster", "junkshop", "classroom")]


def test_median_of_complete_run_totals():
    lines = [json.dumps({"data": run(v)}).encode() for v in (10, 1000, 20)]
    assert list(aggregate(lines, {"AMD Ryzen 5 5600X"})) == [
        dict(version="5.0.0", model="AMD Ryzen 5 5600X", samples=3, blender_score=60)]
    assert not list(aggregate(lines, {"AMD Ryzen 5 5600"}))


def test_reject_mixed_or_invalid_runs():
    assert score(run(0)) is None
    assert score(run(10)[:2]) is None
    scenes = run(10)
    scenes[1]["device_info"]["device_type"] = "CUDA"
    assert score(scenes) is None
    scenes = run(10)
    scenes[0]["blender_version"]["label"] = "4.0.0"
    assert score(scenes) is None
