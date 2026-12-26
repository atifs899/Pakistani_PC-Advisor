"""Render component controls, price summaries and session-specific store comparisons."""
from html import escape

import streamlit as st

from ui.art import LOGO, chip, drive, graphics_card, memory, uri
from ui.catalog import CATEGORIES, STORES, difference, offer_link, price, snapshot


def header(advisor=None):
    """Explain the current workflow and show catalog provenance for component searches."""
    with st.container(horizontal=True, vertical_alignment="center", key="masthead"):
        st.html(f'<div class="brand"><img alt="" src="{uri(LOGO)}"><div>PC Search <span>Adviser</span></div></div>')
        if advisor is not None:
            stores = len({r["store"] for r in advisor.listings})
            st.html(f'<div class="fresh">{stores} stores · Saved {snapshot(advisor.listings)}</div>')
        with st.popover("How it works", icon=":material/help_outline:"):
            if advisor is None:
                st.write("Choose your main use and total budget. Change either to recalculate the parts.")
                st.write("Auto holds back up to one sixth of your budget for extras, capped at Rs. 50,000. "
                         "Use Build preferences to pick a board or change ranking.")
                st.write("Replace hides one listing and recalculates the entire build. Restore brings hidden offers back.")
            else:
                st.write("Choose a model and an optional spending limit, then select Compare prices. "
                         "The first tab shows up to three matching offers, cheapest first.")
                st.write("Hide an offer with the close button to see the next available listing. "
                         "This also excludes it from the builder until restored.")
            st.write("Prices are saved in Pakistani rupees. Estimates come from price models. "
                     "Confirm stock, condition, fees and prices with the store.")


def ram_filters(advisor, selected):
    """Narrow configurations by brand and successive memory specifications."""
    columns = st.columns([1.4, 1, 1, 1, 1.25])
    brands = ["All Brands"] + sorted({r["brand"] for r in advisor.listings
                                      if r.get("brand") and r["model"]})
    previous = st.session_state.get("ram_brand")
    choice = columns[0].selectbox("Brand", brands, key="filter_brand",
                                  index=brands.index(previous) if previous in brands else 0)
    brand = None if choice == "All Brands" else choice
    st.session_state.ram_brand = brand
    names = sorted(advisor.configurations(brand))
    fields = [("ddr", "Memory type", ""), ("capacity_gb", "Capacity", " GB"),
              ("speed_mt", "Speed", " MT/s"), ("form_factor", "Form factor", "")]
    for column, (field, label, unit) in zip(columns[1:], fields):
        def value(name):
            """Format the current filter field with its display unit."""
            return str(advisor.specs.get(name, {}).get(field, "Unknown")) + unit

        options = ["Any"] + sorted({value(n) for n in names}, key=lambda x: (len(x), x))
        key = "filter_" + field
        if st.session_state.get(key) not in options:
            st.session_state[key] = "Any"
        picked = column.selectbox(label, options, key=key)
        if picked != "Any":
            names = [n for n in names if value(n) == picked]
    if selected not in names:
        selected = names[0]
    return names, selected


def catalog_filters(advisor, selected, category):
    """Rebuild dependent SSD or board choices and clear invalid selections."""
    names = sorted(advisor.names)
    fields = (("brand", "Brand", "All Brands"), ("series", "Series", "All Series"),
              ("capacity_gb", "Capacity", "Any"), ("interface", "Interface", "Any"),
              ("form_factor", "Format", "Any"))
    if category == "motherboard":
        fields = (("brand", "Brand", "All Brands"), ("socket", "Socket", "Any"),
                  ("chipset", "Chipset", "Any"), ("ddr", "Memory", "Any"),
                  ("series", "Series", "All Series"))
    for column, (field, label, default) in zip(st.columns(5), fields):
        values = {name: str(advisor.specs.get(name, {}).get(field, "Unknown")) for name in names}
        if field == "capacity_gb":
            values = {name: value + " GB" for name, value in values.items()}
        options = [default] + sorted(set(values.values()), key=lambda x: (len(x), x)
                                     if field == "capacity_gb" else x)
        key = category + "_filter_" + field
        if st.session_state.get(key) not in options:
            st.session_state[key] = default
        choice = column.selectbox(label, options, key=key)
        if choice != default:
            names = [name for name in names if values[name] == choice]
    if selected not in names:
        available = {r["model"] for r in advisor.listings if r["status"] != "exclude"}
        selected = next((name for name in names if name in available), names[0])
    return names, selected


def navigation(key):
    """Switch categories while keeping each comparison in its own session state."""
    with st.container(horizontal=True, key="kinds"):
        if st.button("PC builder", icon=":material/desktop_windows:", key="category_build",
                     type="primary" if key == "build" else "secondary") and key != "build":
            st.session_state.category = "build"
            st.rerun()
        for code, option in CATEGORIES.items():
            if st.button(option.label, icon=f":material/{option.icon}:",
                         type="primary" if code == key else "secondary",
                         disabled=option.loader is None, key=f"category_{code}",
                         help="Coming soon" if option.loader is None else None):
                if code != key:
                    st.session_state.category = code
                    st.rerun()


def controls(key, advisor):
    """Return the selected model and optional budget for the current category."""
    category = CATEGORIES[key]
    names = sorted(advisor.names)
    if not names:
        st.warning("No models in this snapshot.")
        st.stop()
    initial = category.default if category.default in names else names[0]
    state_key = f"query_{key}"
    if state_key not in st.session_state or st.session_state[state_key][0] not in names:
        st.session_state[state_key] = (initial, None)
    selected, limit = st.session_state[state_key]
    navigation(key)
    with st.container(key="controls"):
        if key == "ram":
            names, selected = ram_filters(advisor, selected)
            if st.session_state.get("selection_ram") not in names:
                st.session_state.selection_ram = selected
            st.session_state[state_key] = (selected, limit)
        if key in {"ssd", "motherboard"}:
            names, selected = catalog_filters(advisor, selected, key)
            if st.session_state.get(f"selection_{key}") not in names:
                st.session_state[f"selection_{key}"] = selected
            st.session_state[state_key] = (selected, limit)
        with st.form(f"search_{key}", border=False):
            left, mid, right = st.columns([4.8, 2.7, 2.5], vertical_alignment="bottom")
            label = "RAM configuration" if key == "ram" else f"{category.label} model"
            name = left.selectbox(label, names, index=names.index(selected) if key not in {"ram", "ssd", "motherboard"} else None,
                                  key=f"selection_{key}")
            budget = mid.number_input("Budget (PKR)", min_value=1, step=1000, value=limit,
                                      placeholder="No limit", key=f"budget_{key}")
            if right.form_submit_button("Compare prices", icon=":material/search:", type="primary",
                                        width="stretch"):
                if not name:
                    st.info("Choose a model to compare prices.")
                    st.stop()
                st.session_state[state_key] = (name, budget)
    return st.session_state[state_key]


def hero(key, advisor, result):
    """Contrast the lowest exact offer with the available model estimate."""
    category = CATEGORIES[key]
    details = " &nbsp; · &nbsp; ".join(map(escape, category.details(advisor, result)))
    best = result["exact"][0] if result["exact"] else None
    delta = best["below_estimate_pkr"] if best else None
    label = "Above estimate" if delta is not None and delta < 0 else "Below estimate"
    if delta == 0:
        label = "At estimate"
    gap = price(abs(delta)) if delta is not None else "—"
    heading = result["model"].split(" MT/s ")[0] + " MT/s" if key == "ram" else result["model"]
    estimate_label = "Estimated price"
    if key == "ram" and result["brand"]:
        heading = result["brand"] + " · " + heading
        if result["estimate_source"] == "brand":
            estimate_label = "Brand estimate"
        elif result["estimate_source"] == "general":
            estimate_label = "General estimate"
    if key == "ssd":
        heading = result["model"].split(" NVMe ")[0].split(" SATA ")[0]
        if result["predicted_pkr"]:
            estimate_label = result["estimate_source"].title() + " estimate"
    if delta is None:
        label = "Price difference"
    artwork = {"cpu": chip, "gpu": graphics_card, "ram": memory, "ssd": drive}.get(key)
    image = f'<img alt="" src="{uri(artwork())}">' if artwork else ""
    st.html(f"""<div class="hero">{image}
        <div class="eyebrow">{category.label} PRICE OVERVIEW</div>
        <h1>{escape(heading)}</h1><div class="details">{details}</div>
        <div class="metrics">
        <div><small>Lowest offer</small><b class="mint">{price(best["price_pkr"]) if best else "No offer"}</b></div>
        <div><small>{estimate_label}</small><b>{price(result["predicted_pkr"])}</b></div>
        <div><small>{label}</small><b>{gap}</b></div></div></div>""")


def offer(row, section, hidden, key):
    """Render one ranked listing and let the user hide its URL for this session."""
    store = STORES.get(row["store"], row["store"])
    exact = section == "exact"
    title = store if exact else row["model"]
    if key == "ram" and row.get("brand"):
        title = row["brand"] + " · " + title
    labels = [store] if not exact else []
    if "packaging" in row:
        labels.append(row["packaging"].title() if row["packaging"] != "unknown" else "Packaging unknown")
    labels.append("Condition unknown" if row["condition"] == "unknown" else row["condition"].title())
    subtitle = " · ".join(labels)
    stock = row["availability"] == "in_stock"
    if exact:
        note = difference(row["below_estimate_pkr"])
    elif key == "motherboard":
        note = escape(row["chipset"])
    elif section == "similar":
        metric = {"ram": "transfer rate", "ssd": "capacity"}.get(key, "performance")
        note = f'{row["performance_change_pct"]:+.1f}% {metric}'
    else:
        unit = {"ram": "MT/s", "ssd": "GB"}.get(key, "pts")
        note = f'{row["score_per_1000_pkr"]:.2f} {unit} / Rs. 1,000'
    tag = f'{section}_{row["rank"]}'
    with st.container(key=f"offer_{tag}"):
        shop, status, amount, action, hide = st.columns([4, 1.8, 2.5, 1.85, .5], vertical_alignment="center")
        shop.html(f"""<div class="shop"><div class="avatar">{escape(store[:1])}</div>
          <div><b>{escape(title)}</b><div class="sub">{escape(subtitle)}</div></div></div>""")
        status.html('<span class="stock">In stock</span>' if stock else '<span class="stock check">Verify stock</span>')
        amount.html(f'<div class="amount">{price(row["price_pkr"])}</div><div class="sub">{note}</div>')
        url = offer_link(row["product_url"])
        if url:
            action.link_button("View offer", url, width="stretch", key=f"link_{tag}")
        if hide.button("", icon=":material/close:", type="tertiary", key=f"hide_{tag}",
                       help="Hide this offer and show the next available listing"):
            hidden.add(row["product_url"])
            st.rerun()
        if key in {"gpu", "ram", "ssd", "motherboard"} and row["raw_product_name"] != title:
            st.html(f'<details class="listing"><summary>Store listing</summary>{escape(row["raw_product_name"])}</details>')
        if key == "ssd" and row.get("inferred"):
            fields = row["inferred"].replace("form_factor", "format").replace("|", ", ")
            st.caption(f"Verify {fields} with the store. Inferred from other listings in this series.")
        flags = set(row["flags"].split("|"))
        if flags & {"url_model_conflict", "check_price", "price_gap", "check_packaging"}:
            st.caption("Check the model on the retailer page. Its URL names a different component."
                       if "url_model_conflict" in flags else "Verify this listing's price and packaging with the store.")


def remove_limit(key):
    """Preserve the selected model while clearing its saved and visible budget."""
    name, _ = st.session_state[f"query_{key}"]
    st.session_state[f"query_{key}"] = (name, None)
    st.session_state[f"budget_{key}"] = None


def results(key, result, hidden):
    """Display exact offers and alternatives with category-specific warnings and recovery actions."""
    if key == "gpu" and result["model"].startswith("RTX 5090 "):
        st.warning("RTX 5090 prices vary widely. Compare store offers before relying on the estimate.")
    if hidden and st.button(f"Restore hidden offers ({len(hidden)})", icon=":material/undo:"):
        hidden.clear()
        st.rerun()
    ram = key == "ram"
    if ram:
        if " Unspecified" in result["model"]:
            st.warning("These titles omit the form factor. Verify desktop DIMM or laptop SO-DIMM with the store.")
        if result["brand"] and result["estimate_source"] == "general":
            st.info("Limited brand data. The estimate uses matching specifications across all brands.")
        if result["brand"]:
            st.caption("Store offers match the selected brand. Similar RAM shows other brands. Best value includes all brands.")

    if key == "ssd":
        if result.get("capacity_gb") == 8000 or " 8TB " in result["model"]:
            st.warning("8TB estimates have limited evidence. Check store prices carefully.")
        if result["estimate_source"] in {"brand", "general"}:
            st.caption("Limited series data. Using a " + result["estimate_source"] + " estimate.")

    if key == "motherboard":
        st.caption("Verify CPU support and BIOS version with the board manufacturer.")
        if result["model"].endswith(" Unknown"):
            st.warning("Memory generation unconfirmed. This board is excluded from automatic builds.")
    metric = {"ram": "transfer rate", "ssd": "capacity"}.get(key, "score")
    labels = ["Store offers", "Similar RAM" if ram else f"Similar {CATEGORIES[key].label}s", "Best value"]
    if key == "motherboard":
        labels = ["Store offers", "Same chipset", "Lowest platform prices"]
    for section, tab in zip(("exact", "similar", "value"), st.tabs(labels, key="results")):
        with tab:
            if key == "motherboard" and section != "exact":
                if result["model"].endswith(" Unknown"):
                    st.info("Matching alternatives require a confirmed memory generation.")
                    continue
                if section == "similar":
                    st.caption("Same chipset and memory type, lowest prices first.")
                elif result["value_cap_pkr"]:
                    st.caption(f'Same socket and memory type up to {price(result["value_cap_pkr"])}. Check BIOS and CPU support.')
                else:
                    st.info("Enter a budget for platform alternatives.")
                    continue
            elif section != "exact":
                if not result.get(CATEGORIES[key].score_field):
                    st.info("Alternatives require a known drive format and interface." if key == "ssd" else
                            "Alternatives require a known form factor and memory specifications." if ram else
                            "No comparable benchmark data for this model.")
                    continue
                if section == "similar":
                    st.caption(f"Within 10% of the selected {metric}, closest first. " + CATEGORIES[key].guidance)
                else:
                    cap = result["value_cap_pkr"]
                    if not cap:
                        st.info("Enter a budget to compare value.")
                        continue
                    measure = metric if key in {"ram", "ssd"} else "performance"
                    st.caption(f"Highest {measure} per Rs. 1,000 up to {price(cap)}, with at least 90% of the selected {metric}. " + CATEGORIES[key].guidance)
            if not result[section]:
                if section == "exact" and result.get("lowest_outside_budget"):
                    lowest = result["lowest_outside_budget"]
                    st.info(f"No matching offers within budget. The cheapest is {price(lowest)}, "
                            f"{price(lowest - result['budget_pkr'])} over your limit.")
                    st.button("Show offers without a budget", on_click=remove_limit, args=(key,))
                    continue
                st.info("No matching offers. Try a higher budget or restore hidden offers."
                        if result["budget_pkr"] or hidden else "No eligible offers in this snapshot.")
            for row in result[section]:
                offer(row, section, hidden, key)
