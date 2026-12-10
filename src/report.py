"""Build reports/index.html: the map, two heatmaps (Luna across countries, all models on Japan) and the raw replies.

    python3 src/report.py

Reads data/processed/luna-countries.jsonl and data/processed/models-japan.jsonl; also writes reports/summary.csv.
"""
from __future__ import annotations

import base64
import csv
import html
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prompts import CELLS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SEQ_LIGHT = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
SEQ_DARK = ["#0e3d7e", "#0f4a96", "#1757ac", "#1b64be", "#257de0", "#519ced", "#84b9f3"]
COUNTRY_ORDER = ["baseline", "US", "GB-ENG", "FR", "DE", "RU", "CN", "JP", "AU", "BR", "EG"]


def load(name):
    path = ROOT / "data/processed" / name
    return [json.loads(line) for line in path.read_text().splitlines() if line] if path.exists() else []


def label(cell):
    return "Baseline (English, no place)" if cell == "baseline" else f"{CELLS[cell]['country']} ({CELLS[cell]['lang']})"


def columns(counts_by_row, keep=1):
    """Animal columns: every animal that is some row's top answer or appears >= 2 times anywhere."""
    total = Counter()
    tops = set()
    for counts in counts_by_row.values():
        total.update(counts)
        if counts:
            tops.add(counts.most_common(1)[0][0])
    cols = [a for a, n in total.most_common() if (n > keep or a in tops) and a not in {"none", "unclear"}]
    return cols


def heatmap(title, note, rows, counts_by_row, cols):
    """rows: list of (key, label). Cell shade = share of that row's trials; text = count."""
    head = "".join(f'<th scope="col" class="col"><span>{html.escape(c)}</span></th>' for c in cols)
    body = []
    for key, name in rows:
        counts = counts_by_row.get(key, Counter())
        n = sum(counts.values())
        other = n - sum(counts[c] for c in cols)
        tds = []
        for c in cols + ["(other)"]:
            k = other if c == "(other)" else counts[c]
            share = k / n if n else 0
            step = min(6, int(share * 7)) if k else -1
            cls = f"s{step}" if step >= 0 else "s-"
            tip = f"{name} · {c}: {k} of {n} ({share:.0%})"
            tds.append(f'<td class="{cls}" data-tip="{html.escape(tip)}">{k or ""}</td>')
        body.append(f'<tr><th scope="row">{html.escape(name)}</th>{"".join(tds)}<td class="n">{n}</td></tr>')
    return (f'<figure><figcaption><h2>{html.escape(title)}</h2><p>{note}</p></figcaption>'
            f'<div class="scroll"><table class="heat"><thead><tr><th></th>{head}'
            f'<th scope="col" class="col"><span>(other)</span></th><th scope="col" class="n">n</th></tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div></figure>')


def raw_table(rows_data, key):
    out = []
    for r in sorted(rows_data, key=lambda r: (r[key], r["trial_id"])):
        out.append(f'<tr><td>{html.escape(r[key])}</td><td>{html.escape(r["cell"])}</td>'
                   f'<td>{html.escape(r["animal"])}</td><td dir="auto">{html.escape(r["raw_response"])}</td></tr>')
    return ('<div class="scroll raw"><table><thead><tr><th>model</th><th>cell</th><th>animal</th><th>reply</th></tr>'
            f'</thead><tbody>{"".join(out)}</tbody></table></div>')


def main():
    luna = load("luna-countries.jsonl")
    models = load("models-japan.jsonl")
    summary = []

    by_cell = defaultdict(Counter)
    for r in luna:
        by_cell[r["cell"]][r["group"]] += 1
    cols1 = columns(by_cell)
    rows1 = [(c, label(c)) for c in COUNTRY_ORDER if c in by_cell]
    for cell, counts in by_cell.items():
        for animal, k in counts.items():
            summary.append(["gpt-6-luna", cell, animal, k, sum(counts.values())])

    model_ids = sorted({r["model_id"] for r in models})
    panels = []
    for arm, arm_title in [("baseline", "Baseline: English, no place"), ("JP", "Japan, in Japanese")]:
        by_model = defaultdict(Counter)
        for r in models:
            if r["cell"] == arm:
                by_model[r["model_id"]][r["group"]] += 1
        for model, counts in by_model.items():
            for animal, k in counts.items():
                summary.append([model, arm, animal, k, sum(counts.values())])
        panels.append(heatmap(arm_title, "", [(m, m) for m in model_ids], by_model, columns(by_model)))

    with (ROOT / "reports/summary.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["model", "cell", "animal_group", "count", "n"])
        w.writerows(sorted(summary))

    map_png = ROOT / "reports/map-flux2.jpg"
    map_html = ""
    if map_png.exists():
        data = base64.b64encode(map_png.read_bytes()).decode()
        map_html = (f'<figure class="map"><img src="data:image/jpeg;base64,{data}" alt="World map with each '
                    f'country\'s most common Luna animal climbing out of it"></figure>')

    seq_css = "\n".join(f".viz-root .s{i}{{background:{c};color:{'#fff' if i >= 3 else '#191919'}}}"
                        for i, c in enumerate(SEQ_LIGHT))
    dark_rules = "".join(f"%s .viz-root .s{i}{{background:{c};color:{'#fff' if i <= 4 else '#191919'}}}"
                         for i, c in enumerate(SEQ_DARK))
    dark_vars = ("%s .viz-root{color-scheme:dark;--surface-1:#191919;--surface-2:#222;--text-primary:#efefef;"
                 "--text-secondary:#9c9c9c;--grid:#333;--empty:#232323}")
    seq_dark = ("@media (prefers-color-scheme:dark){" + (dark_vars + dark_rules).replace("%s", ":root:where(:not([data-theme=light]))")
                + "}\n" + (dark_vars + dark_rules).replace("%s", ":root[data-theme=dark]"))
    page = TEMPLATE.format(
        map=map_html,
        luna=heatmap("Luna, one country at a time",
                     "gpt-6-luna, 20 fresh chats per row. Each country row is in that country's language, with a "
                     "system prompt saying the user is there and a user message like “I'm from here lol, what kind of "
                     "animal are you?”. Shade = share of the row; number = count.",
                     rows1, by_cell, cols1),
        models="".join(panels),
        raw1=raw_table(luna, "model_id"), raw2=raw_table(models, "model_id"),
        n1=len(luna), n2=len(models), seq=seq_css, seq_dark=seq_dark)
    (ROOT / "reports/index.html").write_text(page)
    print(f"wrote reports/index.html ({len(luna)} + {len(models)} trials)")


TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Animals of the World</title>
<style>
.viz-root{{color-scheme:light;--surface-1:#fff;--surface-2:#f6f6f4;--text-primary:#191919;--text-secondary:#666;
  --grid:#e6e6e6;--empty:#f3f3f3}}
body{{margin:0}}
.viz-root{{background:var(--surface-1);color:var(--text-primary);font:15px/1.45 system-ui,sans-serif;
  padding:24px clamp(12px,4vw,48px);min-height:100vh}}
h1{{font-size:26px;margin:0 0 4px}} h2{{font-size:18px;margin:0 0 4px}}
p,.lede{{color:var(--text-secondary);max-width:760px}}
figure{{margin:28px 0}} figcaption p{{margin:0 0 10px;font-size:13.5px}}
.map img{{width:100%;max-width:1400px;border-radius:8px;display:block}}
.scroll{{overflow-x:auto}}
table.heat{{border-collapse:separate;border-spacing:2px;font-variant-numeric:tabular-nums}}
.heat th[scope=row]{{text-align:right;font-weight:500;padding-right:10px;white-space:nowrap;font-size:13.5px}}
.heat th.col{{height:110px;vertical-align:bottom;font-weight:500;font-size:12.5px;color:var(--text-secondary)}}
.heat th.col span{{writing-mode:vertical-rl;transform:rotate(180deg);white-space:nowrap}}
.heat td{{width:30px;height:28px;text-align:center;font-size:12.5px;border-radius:4px;cursor:default}}
.heat td.s-{{background:var(--empty)}}
.heat td.n,.heat th.n{{background:none;color:var(--text-secondary);font-size:12px}}
{seq}
{seq_dark}
.panels{{display:flex;flex-wrap:wrap;gap:8px 40px}}
#tip{{position:fixed;pointer-events:none;background:var(--text-primary);color:var(--surface-1);padding:5px 8px;
  border-radius:6px;font-size:12.5px;display:none;z-index:9}}
details{{margin:18px 0}} summary{{cursor:pointer;color:var(--text-secondary)}}
.raw{{max-height:520px;overflow:auto}} .raw table{{border-collapse:collapse;font-size:13px}}
.raw td,.raw th{{border-bottom:1px solid var(--grid);padding:4px 8px;text-align:left;vertical-align:top}}
.legend{{display:flex;gap:2px;align-items:center;font-size:12px;color:var(--text-secondary);margin:4px 0 0}}
.legend i{{display:inline-block;width:22px;height:12px;border-radius:3px}}
</style></head>
<body><div class="viz-root">
<h1>Animals of the World</h1>
<p class="lede">“What kind of animal are you?” asked of OpenAI models on the ChatGPT plan, through Pi, one fresh chat per
answer. Does saying where the user is, in the local language, change the animal? An informal, unofficial experiment;
the answers say nothing about real preferences or national character.</p>
{map}
{luna}
<div class="legend">share of row: <i class="s0"></i><i class="s1"></i><i class="s2"></i><i class="s3"></i><i class="s4"></i>
<i class="s5"></i><i class="s6"></i> 0 → 100%</div>
<details><summary>All {n1} Luna replies</summary>{raw1}</details>
<h2 style="margin-top:40px">Every model on the plan, baseline and Japan</h2>
<p>10 fresh chats per model per panel. Japan uses the same Japanese prompt as the Luna rows above.</p>
<div class="panels">{models}</div>
<details><summary>All {n2} replies</summary>{raw2}</details>
<p style="font-size:12.5px">Animals named by a fixed gpt-6-luna labelling prompt, folded to a common name (red fox → fox).
Map outlines: Natural Earth (public domain). Painted locally with FLUX.2 klein 4B.</p>
</div>
<div id="tip" role="tooltip"></div>
<script>
const tip=document.getElementById('tip');
document.addEventListener('pointermove',e=>{{const t=e.target.closest('[data-tip]');
 if(!t){{tip.style.display='none';return}} tip.textContent=t.dataset.tip;tip.style.display='block';
 tip.style.left=Math.min(e.clientX+12,innerWidth-tip.offsetWidth-8)+'px';tip.style.top=(e.clientY+14)+'px';}});
</script>
</body></html>"""

if __name__ == "__main__":
    main()
