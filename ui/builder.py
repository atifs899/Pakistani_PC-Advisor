"""Interactive desktop parts planner."""
from html import escape
from pathlib import Path

import streamlit as st

from recommendation.build import USAGES, recommend_build
from recommendation.shortlist import cost
from ml.ranking import choices, explain
from ui.art import uri
from ui.catalog import STORES, difference, offer_link, price, snapshot
from ui.views import header, navigation


TOWER = uri(Path(__file__).with_name("tower.svg").read_text(encoding="utf-8"))


def part_card(part, hidden):
    """Show a selected offer and allow its URL to be excluded from the next build."""
    row = part.offer
    kind = part.kind
    store = STORES.get(row["store"], row["store"])
    label = row["model"]
    if kind == "ram" and row.get("brand"):
        label = row["brand"] + " " + label
    stock = "In stock" if row["availability"] == "in_stock" else "Verify stock"
    condition = "Condition unknown" if row["condition"] == "unknown" else row["condition"].title()
    detail = f"{store} · {condition}"
    status = "available" if row["availability"] == "in_stock" else "verify"
    with st.container(key=f"offer_build_{kind}"):
        info, amount, link, change = st.columns([5, 2.35, 1.85, 1.6], vertical_alignment="center")
        info.html(f"""<div class="shop"><div class="avatar {kind}">{"MB" if kind == "motherboard" else kind.upper()}</div>
                  <div><b>{escape(label)}</b><div class="sub">{escape(detail)} <span class="{status}">{stock}</span></div></div></div>""")
        note = f"Est. {price(part.estimate)}" if part.estimate else "No estimate"
        amount.html(f'<div class="amount">{price(part.price)}</div><div class="sub">{note}</div>')
        url = offer_link(row["product_url"])
        if url:
            link.link_button("View offer", url, width="stretch", key=f"build_link_{kind}")
        if change.button("Replace", key=f"replace_{kind}", width="stretch",
                         help="Hide this URL and optimize the whole build again"):
            hidden.add(row["product_url"])
            st.rerun()
        if row.get("inferred"):
            st.caption("Confirm the SSD specifications with the store. Some were inferred.")
        if kind == "ram" and part.specs["modules"] == "unknown":
            st.caption("Stick count unknown. Check available RAM slots.")


def shopping_list(result):
    """Format a downloadable text summary with store links, dates and separate reserve costs."""
    lines = [f"PC Search Adviser | {result['usage']}", f"Budget {price(result['budget'])}"]
    for part in result["parts"].values():
        row = part.offer
        lines.extend(["", f"{part.kind.upper()} | {row['raw_product_name']}",
                      f"{STORES.get(row['store'], row['store'])} | {price(part.price)} | {snapshot([row])}",
                      offer_link(row["product_url"]) or "Link unavailable"])
    lines.extend(["", f"Parts {price(result['subtotal'])}", f"Reserve {price(result['reserve'])}",
                  f"Planned total {price(result['subtotal'] + result['reserve'])}",
                  "Check stock, compatibility, condition and final prices before buying."])
    return "\n".join(lines)


def reset_reserve():
    """Clear the fixed amount so the next rerun uses the adaptive reserve."""
    st.session_state.build_reserve = None


def builder(load):
    """Gather session preferences, run the optimizer and explain the selected parts or shortfall."""
    header()
    navigation("build")
    with st.container(key="dashboard"):
        settings, summary = st.columns([.94, 1.46], gap="medium")
    with settings.container(key="controls"):
        st.html('<div class="setup-title">Build settings</div>')
        previous = st.session_state.get("build_settings", ("Gaming", 300000, None, True))
        usage = st.selectbox("Main use", list(USAGES), index=list(USAGES).index(previous[0]), key="build_usage")
        with st.container(key="budget_inputs"):
            middle, right = st.columns(2, gap="small")
        budget = middle.number_input("Budget (PKR)", min_value=1, step=5000,
                                     value=previous[1], key="build_budget")
        if "build_reserve" not in st.session_state:
            st.session_state.build_reserve = previous[2]
        reserve = right.number_input("Reserve (PKR)", min_value=0, step=5000,
                                     value=None, key="build_reserve", placeholder="Auto",
                                     help="Auto reserves up to one sixth of the budget, capped at Rs. 50,000. "
                                          "Enter a fixed amount, zero for parts only, or clear to reset.")
        st.caption("Leave blank for Auto. Reserve covers the power supply, case, cooling and fees.")
        used = st.toggle("Include used parts", value=previous[3], key="build_used",
                         help="Turning this off excludes known used parts. Some stores omit the condition.")
        use_ml = st.toggle("ML-assisted ranking", value=st.session_state.get("ml_preference", True),
                           key="build_ml", help="Turn off to use the performance rules alone.")
        st.session_state.ml_preference = use_ml
        method = "rules"
        if use_ml:
            mode = st.selectbox("Ranking model", ["Price-assisted", "Learned ranking (experimental)"],
                                key="ranking_mode", index=st.session_state.get("rank_index", 0))
            method = "assisted" if mode == "Price-assisted" else "learned"
            st.session_state.rank_index = int(method == "learned")
        with st.expander("Build preferences"):
            boards = load("motherboard")
            options = ["Automatic"] + sorted(n for n in boards.names if boards.specs[n]["ddr"] != "Unknown")
            last = st.session_state.get("pinned_board")
            selected = st.selectbox("Motherboard", options, index=options.index(last) if last in options else 0,
                                    key="build_board", help="Automatic lets the builder choose a compatible board.")
            st.session_state.pinned_board = selected
        st.session_state.build_settings = usage, budget, reserve, used
    hidden = st.session_state.setdefault("build_hidden", set())
    if hidden and st.button(f"Restore hidden build offers ({len(hidden)})", key="restore_build"):
        hidden.clear()
        st.rerun()
    profile = USAGES[usage]
    kinds = ["cpu", "motherboard", "ram", "ssd"]
    if profile.min_vram:
        kinds.insert(1, "gpu")
    advisors = {k: load(k) for k in kinds}
    blocked = hidden.union(*(st.session_state.get(f"hidden_{k}", set()) for k in kinds))
    if blocked - hidden:
        st.caption("Offers hidden in component searches are also excluded. Restore them in the corresponding tab.")
    try:
        result = recommend_build(advisors, budget, usage, reserve=reserve, hidden=blocked, allow_used=used,
                                 motherboard=None if selected == "Automatic" else selected, use_ml=use_ml,
                                 include_candidates=True)
    except ValueError as exc:
        summary.error(str(exc))
        if reserve is not None and reserve >= budget:
            summary.button("Use automatic reserve", on_click=reset_reserve)
        return
    parts = result["parts"]
    automatic = reserve is None
    reserve = result["reserve"]
    if not parts:
        minimum = result["minimum"]
        floor = minimum - reserve
        summary.html(f"""<section class="plan">
            <img class="tower" alt="" src="{TOWER}">
            <div class="eyebrow">MINIMUM BUDGET</div>
            <h1>{escape(usage)} PC</h1>
            <div class="plan-spec">With your current filters</div>
            <div class="plan-total">{price(minimum)}</div>
            <div class="plan-limit">{price(floor)} in parts + {price(reserve)} reserve</div>
        </section>""")
        if floor <= budget:
            summary.warning(f"Parts fit with up to {price(budget - floor)} reserved. "
                            "Lower the reserve or switch to Auto.")
            summary.button("Use automatic reserve", on_click=reset_reserve)
        else:
            summary.warning(f"Even with zero reserve, you need {price(floor - budget)} more for parts. "
                            f"This profile requires at least {profile.min_ram} GB RAM and "
                            f"{profile.min_storage} GB storage."
                            + (f" GPU minimum is {profile.min_vram} GB VRAM." if profile.min_vram else ""))
        return
    alternatives = choices(result, method)
    if alternatives[0]["warning"]:
        st.warning(alternatives[0]["warning"])
    if alternatives[0]["method"] == "learned":
        st.caption(f"Experimental LambdaRank model · {len(result['candidates'])} candidate builds · "
                   f"{alternatives[0]['label_source'].title()} ratings. Buyer preferences remain unverified.")
    pick = 0
    if len(alternatives) > 1:
        labels = [f"#{i + 1}  {price(a['subtotal'] + reserve)}" for i, a in enumerate(alternatives)]
        selected_label = st.radio("Compare build totals including reserve", labels, horizontal=True,
                                  key=f"option_{method}_{usage}_{budget}_{reserve}_{used}_{len(blocked)}_{selected}")
        pick = labels.index(selected_label)
    result = alternatives[pick]
    parts = result["parts"]
    subtotal = result["subtotal"]
    socket = parts["cpu"].specs["socket"]
    ddr = parts["ram"].specs["ddr"]
    storage = parts["ssd"].specs
    graphics = f'{parts["gpu"].specs["vram_gb"]} GB VRAM' if profile.min_vram else "Integrated graphics"
    ram = parts["ram"].specs["capacity_gb"]
    capacity = int(storage["capacity_gb"])
    drive = f"{capacity // 1000} TB" if capacity % 1000 == 0 else f"{capacity} GB"
    remaining = budget - subtotal - reserve
    summary.html(f"""<section class="plan">
        <img class="tower" alt="" src="{TOWER}">
        <div class="eyebrow">{socket} &nbsp; / &nbsp; {ddr}</div>
        <h1>{escape(usage)} PC</h1>
        <div class="plan-spec">{ram} GB RAM · {drive} SSD<br>{graphics}</div>
        <div class="plan-total">{price(subtotal + reserve)}</div>
        <div class="plan-limit">Planned spend · {price(budget)} budget</div>
        <div class="allocation" aria-hidden="true">
          <i style="width:{100 * subtotal / budget:.4f}%"></i>
          <i style="width:{100 * reserve / budget:.4f}%"></i>
        </div>
        <div class="breakdown">
          <div><small>Parts subtotal</small><b>{price(subtotal)}</b></div>
          <div><small>{"Auto reserve" if automatic else "Reserve"}</small><b>{price(reserve)}</b></div>
          <div><small>Left over</small><b>{price(remaining)}</b></div>
        </div>
    </section>""")
    if reserve < result["target_reserve"]:
        summary.warning(f"Auto reduced the reserve to {price(reserve)} to fit the parts. "
                        "Power supply, case, cooling and fees may exceed this amount.")
    selected_rows = [p.offer for p in parts.values()]
    stores = len({r["store"] for r in selected_rows})
    stock_checks = sum(r["availability"] != "in_stock" for r in selected_rows)
    heading, download = st.columns([4, 1.3], vertical_alignment="center")
    heading.html(f'<div class="parts-heading">Recommended parts <span>{len(parts)}</span></div>'
                 f'<div class="sub">{stores} {"stores" if stores != 1 else "store"} · '
                 f'Saved prices {snapshot(selected_rows)}'
                 + (f' · {stock_checks} stock {"check" if stock_checks == 1 else "checks"} needed' if stock_checks else '') + '</div>')
    download.download_button("Save list", shopping_list(result), "pc-parts.txt", "text/plain",
                             icon=":material/download:", on_click="ignore", width="stretch")
    if profile.preferred_storage and int(storage["capacity_gb"]) < profile.preferred_storage:
        st.caption(f"Selected {storage['capacity_gb']} GB storage. The builder upgrades to "
                   f"{profile.preferred_storage} GB or more when an eligible build fits after the reserve.")
    if usage == "Gaming" and (int(parts["ram"].specs["capacity_gb"]) < 16
                              or int(parts["gpu"].specs["vram_gb"]) < 6):
        st.caption("Budget gaming build. Check the RAM and VRAM requirements of the games you play.")
    elif usage == "Programming" and int(parts["ram"].specs["capacity_gb"]) < 16:
        st.caption("Budget programming build. Consider 16 GB or more if you run virtual machines or several development tools together.")
    for kind in kinds:
        part_card(parts[kind], hidden)
    with st.expander("Compare ranking methods"):
        comparison = [("Performance rules", result["baseline"]), ("Price-assisted", result["assisted"])]
        learned = alternatives[0] if method == "learned" else choices(result, "learned")[0]
        if learned["method"] == "learned":
            comparison.append(("Learned (experimental)", learned["parts"]))
            st.caption(f"The learned model uses {learned['label_source']} ratings. "
                       "These are first choices, even if you selected an alternative.")
        elif method != "learned":
            st.caption(learned["warning"])
        st.table([{"Method": name, "Parts (PKR)": f"{cost(items):,}",
                   **{k.upper(): items[k].offer["model"] for k in kinds}} for name, items in comparison])
    with st.expander("Before you buy"):
        st.write("Confirm stock, condition and checkout prices with each store. Replace hides the offer and rebuilds the list.")
        for kind in kinds:
            row = parts[kind].offer
            st.html(f'<div class="sub"><b>{kind.upper()}</b> · {escape(row["raw_product_name"])} · {snapshot([row])}</div>')
        st.write(f'The board matches {socket} and {ddr}. Confirm that it has a '
                 f'{storage["form_factor"]} {storage["interface"]} connection. '
                 "Verify the exact CPU support list, BIOS, memory speed, slots, board dimensions and cooler.")
        st.write("Check GPU length, case clearance, PSU wattage and power connectors."
                 if profile.min_vram else "Use a motherboard with a display output for the CPU's integrated graphics.")
    with st.expander("How this combination was chosen"):
        count = sum(p.estimate is not None for p in parts.values())
        if result["method"] == "learned" or pick:
            gap = result["baseline_subtotal"] - subtotal
            st.write(f"Option {pick + 1} of {len(alternatives)}. "
                     + (f"Parts cost {price(gap)} less than the performance build." if gap
                        else "Parts cost the same as the performance build."))
            if result["method"] == "learned":
                st.write("The model ranks whole builds using the workload, benchmarks, capacities, prices "
                         "and price estimates. The compatibility and spending checks run first.")
                if result["changed"]:
                    reasons = explain(result)
                    if reasons:
                        st.caption("Largest contributions to the model score difference versus the performance build. "
                                   "These are ranking points, not predicted FPS or percentages.")
                        st.write(", ".join(f"{name} {v:+.2f}" for name, v in reasons))
        elif not count:
            st.info("No estimates for the selected parts. Their prices come from store listings.")
        elif not use_ml:
            st.caption("Performance ranking is active. ML estimates are shown for comparison only.")
        elif result["changed"]:
            changed = ", ".join(k.upper() if k != "motherboard" else k for k in result["changed"])
            saving = result["baseline_subtotal"] - subtotal
            comparison_cost = f"{price(saving)} less" if saving else "the same parts cost"
            st.info(f"Compared with performance ranking, ML changed {changed} for {comparison_cost}. "
                    f"Workload score change {result['performance_delta']:+.2f} points. "
                    f"Estimates available for {count} of {len(parts)} parts.")
        else:
            st.caption(f"Both rankings picked the same parts. Estimates available for {count} of {len(parts)} parts.")
        for part in parts.values():
            if part.estimate:
                bonus = f" · ML bonus +{part.bonus:.2f}" if result["method"] == "assisted" else ""
                st.caption(f"{part.kind.upper()} · {part.estimate_source.title()} estimate "
                           f"{price(part.estimate)} · {difference(part.estimate - part.price)}{bonus}")
        st.write(profile.description)
        st.write(f"Minimum {profile.min_ram} GB RAM and {profile.min_storage} GB storage. "
                 + (f"Minimum {profile.min_vram} GB graphics memory." if profile.min_vram
                    else "Only CPUs with confirmed integrated graphics are considered."))
        st.write("The planner uses the cheapest eligible saved offer per model. It scores combinations "
                 "using Blender rendering results, graphics memory, RAM and storage capacity. "
                 "These are approximate priorities, not measured gaming FPS or application speeds.")
        st.write(" · ".join(f"{k.upper()} {w}%" for k, w in zip(("cpu", "gpu", "ram", "ssd"), profile.weights) if w))
        st.write("Price-assisted ranking first finds the performance build. It then searches within that parts subtotal. "
                 "Each eligible offer below its estimate earns up to one extra point. The bonus is the "
                 "percentage gap divided by the model’s average percentage error on held-out groups, "
                 "with a 10% minimum divisor and a 25% default when the metric is missing.")
        st.caption("A price gap is not a guaranteed saving. Used parts and missing estimates earn zero bonus. "
                   "Only store prices count toward the budget. Unknown condition may include used parts.")
