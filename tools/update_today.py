import json
import re

ROOT = r"C:\Users\avdh\challenges"
html_path = ROOT + r"\docs\ptcg.html"
s = open(html_path, encoding="utf-8").read()

s = re.sub(r'<div class="kicker">Tomorrow.*?</div>', '<div class="kicker">Today · 2026-12-08</div>', s, count=1)
s = s.replace('<h2 class="h2">What we upload next</h2>', '<h2 class="h2">What we uploaded</h2>')
s = re.sub(
    r'<p class="section-note">Five submission slots.*?</p>',
    '<p class="section-note">One submission used (ref 59548759). Four slots in reserve. Projection is from validation, not the ladder.</p>',
    s, count=1,
)

notice = '''    <div class="notice">
      <span class="k">Today · 2026-12-08</span>
      <p>Submitted <b>testrun_1</b> (ref <b>59548759</b>) - our balanced Dragapult. <b>4 slots in reserve.</b> Score appears after rated games.</p>
    </div>
'''
# Insert after the disclosure notice, before the closing section tag.
anchor = 'submissions on them without asking first'
idx = s.find(anchor)
if idx != -1:
    end = s.find('</section>', idx)
    if end != -1 and 'Today · 2026-12-08</span>' not in s[idx:end]:
        s = s[:end] + notice + s[end:]
open(html_path, "w", encoding="utf-8").write(s)

p = ROOT + r"\docs\data\status.json"
d = json.load(open(p, encoding="utf-8"))
d["next"]["recommendation"] = (
    "Submitted testrun_1 (ref 59548759). testrun_5 and testrun_3 are backups for the remaining 4 slots. "
    "testrun_6 is the meta pick; skip testrun_4."
)
open(p, "w", encoding="utf-8").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
open(ROOT + r"\docs\data\status.js", "w", encoding="utf-8").write(
    "window.PTCG_DATA = " + json.dumps(d, indent=2, ensure_ascii=False) + ";\n"
)
print("updated html and recommendation")
