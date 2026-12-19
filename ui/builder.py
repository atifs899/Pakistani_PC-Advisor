"""Interactive desktop parts planner."""
from html import escape

import streamlit as st

from recommendation.build import USAGES, recommend_build
from ui.art import LOGO, uri
from ui.catalog import STORES, offer_link, price, snapshot
from ui.views import navigation


def part_card(part, hidden):
    row = part.offer
    kind = part.kind
    store = STORES.get(row["store"], row["store"])
    label = row["model"]
    if kind == "ram" and row.get("brand"):
        label = row["brand"] + " " + label
    stock = "In stock" if row["availability"] == "in_stock" else "Verify stock"
    condition = "Condition unknown" if row["condition"] == "unknown" else row["condition"].title()
    detail = f"{store} · {stock} · {condition} · {snapshot([row])}"
    with st.container(key=f"offer_build_{kind}"):
        info, amount, link, change = st.columns([5, 2, 1.7, 1.5], vertical_alignment="center")
        info.html(f"""<div class="shop"><div class="avatar">{"MB" if kind == "motherboard" else kind.upper()}</div>
                  <div><b>{escape(label)}</b><div class="sub">{escape(detail)}</div></div></div>""")
        amount.html(f'<div class="amount">{price(part.price)}</div>')
        url = offer_link(row["product_url"])
        if url:
            link.link_button("View offer", url, width="stretch", key=f"build_link_{kind}")
        if change.button("Replace", key=f"replace_{kind}", width="stretch",
                         help="Hide this URL and optimize the whole build again"):
            hidden.add(row["product_url"])
            st.rerun()
        st.html(f'<div class="sub">{escape(row["raw_product_name"])}</div>')
        if row.get("inferred"):
            st.caption("Check the SSD specifications. Some details come from other listings in this series.")


def builder(load):
    st.html(f'<div class="brand"><img alt="" src="{uri(LOGO)}"><div>PC Search <span>Adviser</span></div></div>')
    with st.container(key="controls"):
        navigation("build")
        left, middle, right = st.columns([4, 3, 3])
        previous = st.session_state.get("build_settings", ("Gaming", 300000, 50000, True))
        usage = left.selectbox("Main use", list(USAGES), index=list(USAGES).index(previous[0]), key="build_usage")
        budget = middle.number_input("Total budget (PKR)", min_value=1, step=5000,
                                     value=previous[1], key="build_budget")
        reserve = right.number_input("Set aside (PKR)", min_value=0, step=5000,
                                     value=previous[2], key="build_reserve")
        st.caption("Set aside your own allowance for the power supply, case, cooling "
                   "and fees. These costs are not quoted. Enter zero if already covered.")
        boards = load("motherboard")
        options = ["Automatic"] + sorted(n for n in boards.names if boards.specs[n]["ddr"] != "Unknown")
        last = st.session_state.get("pinned_board")
        selected = st.selectbox("Motherboard", options, index=options.index(last) if last in options else 0,
                                key="build_board", help="Automatic selects the lowest eligible board price for each platform.")
        st.session_state.pinned_board = selected
        used = st.checkbox("Include listings marked used", value=previous[3], key="build_used")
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
    result = recommend_build(advisors, budget, usage, reserve=reserve, hidden=blocked, allow_used=used,
                             motherboard=None if selected == "Automatic" else selected)
    parts = result["parts"]
    if not parts:
        st.warning(f'The lowest eligible combination plus your allowance needs {price(result["minimum"])}. '
                   f'You are {price(result["minimum"] - budget)} short.')
        return
    subtotal = result["subtotal"]
    socket = parts["cpu"].specs["socket"]
    ddr = parts["ram"].specs["ddr"]
    storage = parts["ssd"].specs
    graphics = "Dedicated GPU" if profile.min_vram else "Integrated graphics"
    st.html(f"""<div class="hero">
        <div class="eyebrow">PC BUILDER · {graphics.upper()}</div>
        <h1>{escape(usage)} build</h1>
        <div class="details">{profile.description} {socket} · {ddr} · {len(parts)} priced parts</div>
        <div class="metrics">
        <div><small>Parts subtotal</small><b>{price(subtotal)}</b></div>
        <div><small>Set aside</small><b>{price(reserve)}</b></div>
        <div><small>Total planned</small><b>{price(subtotal + reserve)}</b></div>
        <div><small>Left over</small><b class="mint">{price(budget - subtotal - reserve)}</b></div>
        </div></div>""")
    st.caption("Replace hides one listing and recalculates all parts. Saved store prices may change. "
               "Confirm availability, condition and checkout costs.")
    for kind in kinds:
        part_card(parts[kind], hidden)
    st.subheader("Before you buy")
    st.write(f'The board matches {socket} and {ddr}. Confirm that it has a '
             f'{storage["form_factor"]} {storage["interface"]} connection. '
             "Verify the exact CPU support list, BIOS, memory speed, slots, board dimensions and cooler.")
    st.write("Check GPU length, case clearance, PSU wattage and power connectors."
             if profile.min_vram else "Use a motherboard with a display output for the CPU's integrated graphics.")
    with st.expander("How this combination was chosen"):
        st.write(f"Minimum {profile.min_ram} GB RAM and {profile.min_storage} GB storage. "
                 + (f"Minimum {profile.min_vram} GB graphics memory." if profile.min_vram
                    else "Only CPUs with confirmed integrated graphics are considered."))
        st.write("The planner uses the cheapest eligible saved offer per model. It scores combinations "
                 "using Blender rendering results, graphics memory, RAM and storage capacity. "
                 "These are approximate priorities, not measured gaming FPS or application speeds.")
        st.write(" · ".join(f"{k.upper()} {w}%" for k, w in zip(("cpu", "gpu", "ram", "ssd"), profile.weights) if w))
        st.caption("Individual price predictions do not count toward the budget. Untagged condition may include used parts.")
