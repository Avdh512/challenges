import html
import os

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer

ROOT = r"C:\Users\avdh\challenges"
SRC = os.path.join(ROOT, "challenges", "ptcg-ai-battle", "benchmarks", "official", "dp", "main.py")
OUT = os.path.join(ROOT, "docs", "dragapult-source.html")

code = open(SRC, encoding="utf-8").read()
nlines = code.count("\n") + 1

sections = [
    ("Deck & card IDs", 1, 53, "The 60-card list, the card table, and the named card constants."),
    ("Constants & plan", 54, 75, "UNNECESSARY, AttackPlan, and the module-level globals."),
    ("Immunity tables", 76, 93, "IDs Dragapult cannot damage or cannot put bench counters on. Crustle (345) is here."),
    ("Prize & target value", 94, 128, "prize_count and pokemon_score: how targets are ranked."),
    ("Card counting", 129, 167, "Tracks the deck, hand, discard, field and prizes by card ID."),
    ("Card lookup", 168, 190, "get_card for deck / hand / discard / active / bench / prize / stadium / looking."),
    ("Attack planner", 191, 287, "main_option_proc: Phantom Dive bench-counter allocation and plan A/B."),
    ("Agent setup", 288, 400, "State, logs, item lock, board counts, evolve checks."),
    ("Attach scoring", 401, 456, "attach_score: which Pokémon gets energy or a tool."),
    ("Hand / card scoring", 457, 598, "hand_score: play, supporter, search, energy and utility values."),
    ("Main option loop", 599, 855, "The actual scoring loop: play, attach, evolve, ability, retreat, attack, selection."),
]

formatter = HtmlFormatter(
    linenos="table",
    lineanchors="L",
    anchorlinenos=True,
    linespans="line",
    cssclass="hl",
    style="friendly",
)
body = highlight(code, PythonLexer(), formatter)
pyg_css = formatter.get_style_defs(".hl")

toc = "\n".join(
    f'<a href="#L{start}"><span class="n">{start:03d}</span><span>{html.escape(title)}</span></a>'
    for title, start, end, desc in sections
)
cards = "\n".join(
    f'<a class="map-card" href="#L{start}">'
    f'<span class="map-n">{start:03d}–{end:03d}</span>'
    f'<h3>{html.escape(title)}</h3>'
    f'<p>{html.escape(desc)}</p></a>'
    for title, start, end, desc in sections
)

page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Official Dragapult sample — source</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wght@400;600;700;800&family=IBM+Plex+Mono:wght@400;500;600&display=swap');
:root{{--paper:#f2ecdf;--paper2:#fbf7ee;--ink:#141414;--navy:#1e4b73;--red:#c8371c;--muted:#5c574c;--dim:#8a8375;--line:#c9c2b2;--mono:'IBM Plex Mono',monospace;--sans:'Archivo',system-ui,sans-serif}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--paper);background-image:radial-gradient(rgba(20,20,20,.045) .6px,transparent .6px);background-size:4px 4px;color:var(--ink);font-family:var(--sans);font-size:15px;line-height:1.55}}
a{{color:inherit;text-decoration:none}}
.wrap{{max-width:1380px;margin:0 auto;padding:0 24px}}
.nav{{background:var(--navy);border-bottom:2px solid var(--ink);position:sticky;top:0;z-index:20}}
.nav-in{{display:flex;align-items:center;justify-content:space-between;height:64px}}
.brand{{display:flex;align-items:center;gap:12px;color:var(--paper2)}}
.mark{{width:28px;height:28px;display:grid;place-items:center;background:var(--red);color:#fff;border:1.5px solid var(--ink);font-family:var(--mono);font-size:12px;font-weight:600}}
.brand b{{font-size:16px;letter-spacing:-.02em}}
.brand small{{display:block;color:#b9cde0;font-family:var(--mono);font-size:9px;letter-spacing:.12em;text-transform:uppercase}}
.nav a.link{{color:#dbe6f0;font-family:var(--mono);font-size:10px;letter-spacing:.08em;text-transform:uppercase;padding:8px 12px;border:1px solid rgba(255,255,255,.25)}}
.nav a.link:hover{{background:rgba(255,255,255,.1);color:#fff}}
.hero{{padding:54px 0 30px;border-bottom:2px solid var(--ink)}}
.eyebrow{{display:flex;gap:12px;align-items:center;font-family:var(--mono);font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:var(--navy);border-bottom:1.5px solid var(--ink);padding-bottom:10px;margin-bottom:24px}}
.eyebrow .dot{{width:8px;height:8px;background:var(--red)}}
.eyebrow .fill{{flex:1}}
h1{{font-size:clamp(40px,6vw,72px);line-height:.92;letter-spacing:-.045em;font-weight:800;margin:0 0 16px;max-width:18ch}}
h1 em{{font-style:normal;color:var(--red)}}
.lede{{color:#3f3a31;font-size:17px;max-width:72ch;margin:0 0 20px}}
.meta{{display:flex;gap:26px;flex-wrap:wrap;font-family:var(--mono);font-size:10px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}}
.meta b{{color:var(--ink)}}
.map{{padding:34px 0;border-bottom:2px solid var(--ink)}}
.map h2{{font-size:13px;font-family:var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--red);margin:0 0 16px}}
.map-grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}}
.map-card{{background:var(--paper2);border:1.5px solid var(--ink);padding:14px;transition:transform .15s,box-shadow .15s}}
.map-card:hover{{transform:translate(-2px,-2px);box-shadow:4px 4px 0 var(--ink)}}
.map-n{{font-family:var(--mono);font-size:9px;color:var(--red);letter-spacing:.08em}}
.map-card h3{{font-size:14px;margin:8px 0 4px;font-weight:800;letter-spacing:-.01em}}
.map-card p{{margin:0;color:var(--muted);font-size:11.5px}}
.layout{{display:grid;grid-template-columns:230px 1fr;gap:24px;padding:28px 0 60px}}
.side{{position:sticky;top:84px;align-self:start;border:1.5px solid var(--ink);background:var(--paper2);max-height:calc(100vh - 110px);overflow:auto}}
.side .hd{{font-family:var(--mono);font-size:9px;letter-spacing:.12em;text-transform:uppercase;color:var(--red);padding:12px 14px;border-bottom:1.5px solid var(--ink)}}
.side a{{display:flex;gap:10px;padding:8px 14px;border-bottom:1px solid var(--line);font-size:12px;color:var(--muted)}}
.side a:hover{{background:#efe8d9;color:var(--ink)}}
.side .n{{font-family:var(--mono);font-size:9px;color:var(--dim);padding-top:2px}}
.code{{border:2px solid var(--ink);background:var(--paper2);overflow:hidden}}
.code .bar{{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:10px 14px;border-bottom:1.5px solid var(--ink);background:var(--navy);color:var(--paper2);font-family:var(--mono);font-size:10px;letter-spacing:.08em;text-transform:uppercase}}
.code .bar b{{color:#fff}}
.note{{border:1.5px solid var(--ink);border-left:8px solid var(--red);background:#fff9ee;padding:16px 18px;margin:0 0 22px}}
.note .k{{font-family:var(--mono);font-size:9px;letter-spacing:.12em;text-transform:uppercase;color:var(--red);display:block;margin-bottom:6px}}
.note p{{margin:0;font-size:13px;color:#3f3a31}}
.note b{{color:var(--ink)}}
{pyg_css}
.hl{{background:var(--paper2);border:0}}
.hl table{{border-collapse:collapse;width:100%}}
.hl td.linenos{{width:1%;text-align:right;padding:0 12px;color:var(--dim);border-right:1px solid var(--line);vertical-align:top;user-select:none}}
.hl td.code{{padding:0 0 0 16px;vertical-align:top}}
.hl pre{{margin:0;font-family:var(--mono);font-size:12px;line-height:1.65;white-space:pre}}
.hl .linenodiv pre{{color:var(--dim)}}
.hl span.linenos{{padding:0}}
@media(max-width:1100px){{.map-grid{{grid-template-columns:repeat(2,1fr)}}}}
@media(max-width:820px){{.layout{{grid-template-columns:1fr}}.side{{position:static;max-height:none}}}}
@media(max-width:640px){{.map-grid{{grid-template-columns:1fr}}.wrap{{padding:0 16px}}.hl pre{{font-size:11px}}}}
</style>
</head>
<body>
<nav class="nav"><div class="wrap nav-in">
  <a class="brand" href="ptcg.html"><span class="mark">A</span><span><b>Challenges</b><small>/ 01 · Dragapult source</small></span></a>
  <a class="link" href="ptcg.html">Back to challenge</a>
</div></nav>

<header class="wrap hero">
  <div class="eyebrow"><span class="dot"></span><span>FIG. 02 / OFFICIAL SAMPLE — SOURCE</span><span class="fill"></span><span>E-2</span></div>
  <h1>Dragapult sample, <em>line by line.</em></h1>
  <p class="lede">The original official Kaggle sample agent for Dragapult ex. Read it, mark the line numbers, and send me the modifications. This is the <b>target to beat</b> — not our code.</p>
  <div class="meta">
    <span>File <b>benchmarks/official/dp/main.py</b></span>
    <span>Lines <b>{nlines}</b></span>
    <span>License <b>Apache-2.0</b></span>
    <span>Author <b>kiyotah / The Pokémon Company</b></span>
  </div>
</header>

<section class="wrap map">
  <h2>Review map — jump to a section</h2>
  <div class="map-grid">{cards}</div>
</section>

<div class="wrap layout">
  <aside class="side">
    <div class="hd">Sections</div>
    {toc}
  </aside>
  <main>
    <div class="note">
      <span class="k">Where to modify first</span>
      <p><b>Fezandipiti over-prioritization</b> — search <code>Fezandipiti_ex</code> in <code>hand_score</code> and <code>attach_score</code>.
      <b>Deck-out risk</b> — the draw/search scores do not check deck count. <b>Crustle</b> — <code>no_damage_dex</code> already includes 345; keep it.
      <b>Boss / retreat</b> — see <code>plan_a.attack</code> and <code>do_switch</code> in the main loop. Tell me the line number and the new score.</p>
    </div>
    <div class="code">
      <div class="bar"><span>benchmarks/official/dp/main.py</span><b>{nlines} lines · Python</b></div>
      {body}
    </div>
  </main>
</div>
</body>
</html>
"""

open(OUT, "w", encoding="utf-8").write(page)
print("wrote", OUT, len(page), "bytes", nlines, "lines")
