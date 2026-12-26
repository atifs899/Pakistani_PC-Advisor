"""Generate a self-contained report from local CPU training files."""
from collections import Counter
from html import escape
from math import ceil
import statistics as stats

from ml.eda import PRICE, analyze, load
from preprocessing.training import PROCESSED


def scatter(rows, bounds):
    """Draw CPU prices against benchmark scores with a fitted line in inline SVG."""
    x = [r["blender_score"] for r in rows]
    y = [r[PRICE] for r in rows]
    xmax = ceil(max(x)/100)*100
    ymax = ceil(max(y)/50000)*50000
    slope, intercept = stats.linear_regression(x, y)
    parts = ['<svg viewBox="0 0 740 383" role="img" aria-label="Blender score versus market price in PKR">']
    for i in range(6):
        py = 330 - i*60
        parts.append(f'<path d="M75 {py}h630" stroke="#dce5ea"/><text x="65" y="{py+5}" text-anchor="end">{ymax*i/5000:g}k</text>')
        parts.append(f'<text x="{75+126*i}" y="352" text-anchor="middle">{xmax*i/5:g}</text>')
    def position(v):
        """Convert a fitted price on the regression line to SVG coordinates."""
        px, py = 75 + 630*v/xmax, 330 - 300*(slope*v+intercept)/ymax
        return f"{px:.2f} {py:.2f}"

    parts.append(f'<path d="M{position(min(x))} L{position(max(x))}" stroke="#485969" stroke-width="2" stroke-dasharray="6 5"/>')
    for r in rows:
        px, py = 75+630*r["blender_score"]/xmax, 330-300*r[PRICE]/ymax
        color = "#077b74" if r["brand"] == "AMD" else "#5263c3"
        tip = escape(f'{r["model"]} · {r["blender_score"]} · PKR {r[PRICE]:,.2f}')
        parts.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="5" fill="{color}" stroke="white" opacity=".85"><title>{tip}</title></circle>')
        if not bounds[0] <= r[PRICE] <= bounds[1]:
            parts.append(f'<text x="{px-10:.2f}" y="{py-10:.2f}" text-anchor="end">{escape(r["model"])}</text>')
    return "".join(parts) + '<text x="390" y="379" text-anchor="middle">Blender score</text></svg>'


def heatmap(matrix):
    """Render the feature correlation matrix for the offline CPU report."""
    labels = ["Score", "Cores", "Threads", "Boost", "Year", "PKR"]
    head = "".join(f"<th>{label}</th>" for label in labels)
    body = []
    for name, values in zip(labels, matrix):
        cells = []
        for value in values:
            if value is None:
                cells.append("<td>—</td>")
                continue
            hue = 175 if value >= 0 else 18
            ink = "white" if abs(value) > .73 else "#152d42"
            cells.append(f'<td style="background:hsl({hue} 48% {97-67*abs(value):.1f}%);color:{ink}">{value:.2f}</td>')
        body.append(f'<tr><th>{name}</th>{"".join(cells)}</tr>')
    return f'<table><tr><th></th>{head}</tr>{"".join(body)}</table>'


def render(rows):
    """Build a self-contained HTML report from validated CPU observations."""
    matrix, groups, bounds, sockets = analyze(rows)
    full = groups["All models"]
    metrics = "".join(
        f'<tr><td>{name}</td><td>{g["n"]}</td><td>{g["median"]:,.0f}</td>'
        f'<td>{g["score"]:.1f}</td><td>{g["r"]:.3f}</td><td>{g["mae"]:,.0f}</td>'
        f'<td>{g["baseline"]:,.0f}</td><td>{g["r2"]:.3f}</td></tr>'
        for name, g in groups.items())
    detail = []
    pairs = zip(rows, full["predictions"])
    for r, prediction in sorted(pairs, key=lambda p: -abs(p[0][PRICE]-p[1])):
        detail.append(f'<tr><td>{escape(r["model"])}</td><td>{r["runs"]}</td><td>{r["stores"]}</td>'
                      f'<td>{r["confirmed_stores"]}</td><td>{r[PRICE]:,.0f}</td>'
                      f'<td>{prediction:,.0f}</td><td>{r[PRICE]-prediction:+,.0f}</td></tr>')
    bins = Counter(int(r[PRICE]//25000) for r in rows)
    hist = "".join(f'<div class="bin"><span>{i*25}–{(i+1)*25}k</span><meter value="{bins[i]}" max="{max(bins.values())}"></meter>{bins[i]}</div>'
                   for i in range(max(bins)+1))
    platforms = " · ".join(f"{escape(s)} ({n})" for s,n in sockets.most_common())
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CPU prices in Pakistan | Exploratory analysis</title>
<style>
body{{margin:0;background:#f2f5f7;color:#183448;font:16px/1.55 system-ui}}
main{{max-width:1100px;margin:auto;padding:3vw}}h1,h2{{line-height:1.2;margin:.3em 0}}
h1{{font-size:clamp(29px,4vw,46px)}}h2{{font-size:22px}}strong{{color:#077b74}}
section,details{{background:white;border-radius:14px;padding:22px;margin:16px 0;overflow:auto}}
.grid{{display:grid;grid-template-columns:2.3fr 1fr;gap:16px}}svg{{width:100%;min-width:520px;font:13px system-ui;fill:#344f62}}
table{{width:100%;border-collapse:collapse;text-align:right;white-space:nowrap;font-size:14px;font-variant-numeric:tabular-nums}}
td,th{{padding:9px;border-bottom:1px solid #e2e8ed}}tr>:first-child{{text-align:left}}
th{{background:#eff4f8}}summary{{cursor:pointer;font-weight:700}}
.bin{{display:grid;grid-template-columns:85px 1fr 25px;gap:10px;align-items:center;font-size:14px;margin:6px 0}}
meter{{width:100%;height:18px}}p{{max-width:90ch}}@media(max-width:820px){{.grid{{display:block}}}}
</style><main><strong>PC SEARCH ADVISER &nbsp; / &nbsp; EXPLORATORY ANALYSIS</strong>
<h1>CPU prices in Pakistan</h1>
<p>Across {len(rows)} models, the Blender score has a Pearson correlation of <b>{full['r']:.3f}</b> with advertised price.
The average absolute error for a straight line is <b>PKR {full['mae']:,.0f}</b>, compared with PKR {full['baseline']:,.0f} for the median baseline.</p>
<div class="grid"><section><h2>Rendering performance and price</h2>
<p><strong>● AMD</strong> &nbsp; <b style="color:#5263c3">● Intel</b> &nbsp; · &nbsp; Dashed line fitted on all models &nbsp; · &nbsp; Prices in PKR</p>
{scatter(rows,bounds)}<small>Hover over a point for the model, score and price. Labels mark prices outside the quartile fences.</small></section>
<section><h2>Price distribution</h2><p>Models per PKR 25,000 band</p>{hist}
<small>Each band includes its lower endpoint. Upper outlier fence is PKR {bounds[1]:,.2f}.</small></section></div>
<section><h2>How well does one score predict price?</h2>
<p>Each row repeats leave-one-model-out evaluation within the named subset. Both estimates use only the remaining models.
Mean absolute error (MAE) and median price are in PKR. Full-sample cross-validated RMSE is PKR {full['rmse']:,.0f}.</p>
<table><tr><th>Subset</th><th>CPUs</th><th>Median price</th><th>Median score</th><th>Pearson r</th><th>Line MAE</th><th>Median MAE</th><th>R²</th></tr>{metrics}</table>
<p>Explicit stock requires at least one store showing stock. Both criteria also requires multiple stores.
The price fences extend 1.5 interquartile ranges beyond the quartiles. Subsets overlap and have different model mixes.
Vendor medians cannot establish a price premium at equal performance.</p></section>
<section><h2>Feature correlations</h2><p>Darker cells show stronger Pearson correlations. Score measures Blender rendering throughput.
Boost is peak clock frequency in GHz. Year is the release year.</p>{heatmap(matrix)}
<p>Socket counts &nbsp; {platforms}</p>
<p>Compare a compact feature set with regularized regression before interpreting individual core, thread or clock coefficients.
Treat socket as categorical and check sparse categories.</p></section>
<details><summary>Inspect all {len(rows)} held-out errors, largest absolute error first</summary>
<p>Gap equals advertised price minus the held-out estimate. Stock counts stores explicitly showing availability.</p>
<table><tr><th>CPU</th><th>Runs</th><th>Stores</th><th>Stock</th><th>PKR</th><th>Estimate</th><th>Gap</th></tr>{"".join(detail)}</table></details>
<p>These diagnostics use one local price snapshot. They measure generalization across CPU models.
Future prices and gaming performance require separate evaluation.</p></main></html>"""


if __name__ == "__main__":
    path = PROCESSED / "cpu_eda.html"
    path.write_text(render(load()), encoding="utf-8")
    print(path)
