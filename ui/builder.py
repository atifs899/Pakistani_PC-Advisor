"""Interactive desktop parts planner."""
from html import escape
from pathlib import Path

import streamlit as st

from recommendation.build import USAGES, recommend_build
from ui.art import LOGO, uri
from ui.catalog import STORES, difference, offer_link, price, snapshot
from ui.views import navigation


TOWER = uri(Path(__file__).with_name("tower.svg").read_text(encoding="utf-8"))


def part_card(part, hidden, use_ml):
    row = part.offer
    kind = part.kind
    store = STORES.get(row["store"], row["store"])
    label = row["model"]
    if kind == "ram" and row.get("brand"):
        label = row["brand"] + " " + label
    stock = "In stock" if row["availability"] == "in_stock" else "Verify stock"
    condition = "Condition unknown" if row["condition"] == "unknown" else row["condition"].title()
    detail = f"{store} · {condition} · {snapshot([row])}"
    status = "available" if row["availability"] == "in_stock" else "verify"
    with st.container(key=f"offer_build_{kind}"):
        info, amount, link, change = st.columns([5, 2, 1.7, 1.5], vertical_alignment="center")
        info.html(f"""<div class="shop"><div class="avatar {kind}">{"MB" if kind == "motherboard" else kind.upper()}</div>
                  <div><b>{escape(label)}</b><div class="sub">{escape(detail)} <span class="{status}">{stock}</span></div></div></div>""")
        note = "No ML estimate"
        if part.estimate:
            note = (f'{part.estimate_source.title()} ML · {price(part.estimate)}<br>'
                    f'{difference(part.estimate - part.price)}')
        amount.html(f'<div class="amount">{price(part.price)}</div><div class="sub">{note}</div>')
        if use_ml and part.estimate:
            amount.caption("Used · no bonus" if row["condition"] == "used"
                           else f"ML bonus +{part.bonus:.2f}")
        url = offer_link(row["product_url"])
        if url:
            link.link_button("View offer", url, width="stretch", key=f"build_link_{kind}")
        if change.button("Replace", key=f"replace_{kind}", width="stretch",
                         help="Hide this URL and optimize the whole build again"):
            hidden.add(row["product_url"])
            st.rerun()
        if row["raw_product_name"] != label:
            st.html(f'<details class="listing"><summary>Retailer title</summary>{escape(row["raw_product_name"])}</details>')
        if row.get("inferred"):
            st.caption("Check the SSD specifications. Some details come from other listings in this series.")
        if kind == "ram" and part.specs["modules"] == "unknown":
            st.caption("Stick count unknown. Confirm the number of sticks and available motherboard slots before buying.")


def builder(load):
    st.html(f'<div class="brand"><img alt="" src="{uri(LOGO)}"><div>PC Search <span>Adviser</span></div></div>')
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
                                     value=None, key="build_reserve", placeholder="Auto")
        st.caption("Leave reserve blank for Auto, enter a fixed amount for the power supply, "
                   "case, cooling and fees, or use zero for parts only.")
        boards = load("motherboard")
        options = ["Automatic"] + sorted(n for n in boards.names if boards.specs[n]["ddr"] != "Unknown")
        last = st.session_state.get("pinned_board")
        selected = st.selectbox("Motherboard", options, index=options.index(last) if last in options else 0,
                                key="build_board", help="Automatic selects the lowest eligible board price for each platform.")
        st.session_state.pinned_board = selected
        used = st.toggle("Include used parts", value=previous[3], key="build_used")
        use_ml = st.toggle("ML-assisted ranking", value=st.session_state.get("ml_preference", True),
                           key="build_ml", help="Use estimated prices to help choose between close builds. "
                           "Turn off to compare with the original performance ranking.")
        st.session_state.ml_preference = use_ml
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
                                 motherboard=None if selected == "Automatic" else selected, use_ml=use_ml)
    except ValueError as exc:
        summary.error(str(exc))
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
                            "Clear the reserve field for Auto or lower your fixed reserve.")
        else:
            summary.warning(f"Even with zero reserve, you need {price(floor - budget)} more for parts. "
                            f"This profile requires at least {profile.min_ram} GB RAM and "
                            f"{profile.min_storage} GB storage."
                            + (f" GPU minimum is {profile.min_vram} GB VRAM." if profile.min_vram else ""))
        return
    subtotal = result["subtotal"]
    socket = parts["cpu"].specs["socket"]
    ddr = parts["ram"].specs["ddr"]
    storage = parts["ssd"].specs
    graphics = "Dedicated GPU" if profile.min_vram else "Integrated graphics"
    remaining = budget - subtotal - reserve
    summary.html(f"""<section class="plan">
        <img class="tower" alt="" src="{TOWER}">
        <div class="eyebrow">{"ML-ASSISTED BUILD" if use_ml else "PERFORMANCE BUILD"}</div>
        <h1>{escape(usage)} PC</h1>
        <div class="plan-spec">{socket} &nbsp; / &nbsp; {ddr} &nbsp; / &nbsp; {graphics}</div>
        <div class="plan-total">{price(subtotal + reserve)}</div>
        <div class="plan-limit">Planned out of {price(budget)}</div>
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
    elif automatic:
        summary.caption("Auto sets aside one sixth of your budget up to Rs. 50,000. "
                        "Check actual costs for the power supply, case, cooling and fees.")
    st.html(f'<div class="parts-heading">Recommended parts <span>{len(parts)}</span></div>')
    if profile.preferred_storage and int(storage["capacity_gb"]) < profile.preferred_storage:
        st.caption(f"Selected {storage['capacity_gb']} GB storage. The builder upgrades to "
                   f"{profile.preferred_storage} GB or more when an eligible build fits after the reserve.")
    if usage == "Gaming" and (int(parts["ram"].specs["capacity_gb"]) < 16
                              or int(parts["gpu"].specs["vram_gb"]) < 6):
        st.caption("Budget gaming build. Check the RAM and VRAM requirements of the games you play.")
    elif usage == "Programming" and int(parts["ram"].specs["capacity_gb"]) < 16:
        st.caption("Budget programming build. Consider 16 GB or more if you run virtual machines or several development tools together.")
    count = sum(p.estimate is not None for p in parts.values())
    if not count:
        st.info("No estimates for the selected parts. Their prices come from store listings.")
    elif not use_ml:
        st.caption("Performance ranking is active. ML estimates are shown for comparison only.")
    elif result["changed"]:
        changed = ", ".join(k.upper() if k != "motherboard" else k for k in result["changed"])
        saving = result["baseline_subtotal"] - subtotal
        cost = f"{price(saving)} less" if saving else "the same parts cost"
        st.info(f"Compared with performance ranking, ML changed {changed} for {cost}. "
                f"Workload score change {result['performance_delta']:+.2f} points. "
                f"Estimates available for {count} of {len(parts)} parts.")
    else:
        st.caption(f"Both rankings picked the same parts. Estimates available for {count} of {len(parts)} parts.")
    st.caption("Replace recalculates the entire build. Confirm stock, condition and final prices with each store.")
    for kind in kinds:
        part_card(parts[kind], hidden, use_ml)
    with st.expander("Before you buy", expanded=True):
        st.write(f'The board matches {socket} and {ddr}. Confirm that it has a '
                 f'{storage["form_factor"]} {storage["interface"]} connection. '
                 "Verify the exact CPU support list, BIOS, memory speed, slots, board dimensions and cooler.")
        st.write("Check GPU length, case clearance, PSU wattage and power connectors."
                 if profile.min_vram else "Use a motherboard with a display output for the CPU's integrated graphics.")
    with st.expander("How this combination was chosen"):
        st.write(profile.description)
        st.write(f"Minimum {profile.min_ram} GB RAM and {profile.min_storage} GB storage. "
                 + (f"Minimum {profile.min_vram} GB graphics memory." if profile.min_vram
                    else "Only CPUs with confirmed integrated graphics are considered."))
        st.write("The planner uses the cheapest eligible saved offer per model. It scores combinations "
                 "using Blender rendering results, graphics memory, RAM and storage capacity. "
                 "These are approximate priorities, not measured gaming FPS or application speeds.")
        st.write(" · ".join(f"{k.upper()} {w}%" for k, w in zip(("cpu", "gpu", "ram", "ssd"), profile.weights) if w))
        st.write("ML ranking first finds the performance build. It then searches within that parts subtotal. "
                 "Each eligible offer below its estimate earns up to one extra point. The bonus is the "
                 "percentage gap divided by the model’s average percentage error on held-out groups, "
                 "with a 10% minimum divisor and a 25% default when the metric is missing.")
        st.caption("A price gap is not a guaranteed saving. Used parts and missing estimates earn zero bonus. "
                   "Only store prices count toward the budget. Unknown condition may include used parts.")
