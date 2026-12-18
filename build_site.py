#!/opt/homebrew/bin/python3
"""
Build docs/index.html from the tracker's snapshots, changes.jsonl,
manual_sources.json, and content/story.html. GitHub Actions runs this after
check_schedules.py. Without a remote, run_hourly.sh does the same on the Mac.
"""

import html
import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path

BASE = Path(__file__).resolve().parent
SNAP_DIR = BASE / "snapshots"
CHANGES_JSONL = BASE / "changes.jsonl"
MANUAL = BASE / "manual_sources.json"
STORY = BASE / "content" / "story.html"
SCHOOLS = json.loads((BASE / "schools.json").read_text())
SITE_DIR = BASE / "docs"
OUT = SITE_DIR / "index.html"
GAME_DATE_TOKEN = "Sep 30 (Wed)"

FIELD_ORDER = ["Date", "Time", "Home or away", "Opponent", "Location", "Status", "Note"]

CSS = """
/* Brand layer: IBM Plex type, type scale, control size.
   Source: ~/.claude/skills/design/assets/brand.css (version 2026-11-08). Rules: references/brand.md. */
:root{--font-sans:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;--font-mono:"IBM Plex Mono",ui-monospace,"SF Mono",Menlo,Consolas,monospace;--fs-caption:.75rem;--fs-small:.875rem;--fs-body:1rem;--fs-h3:1.25rem;--fs-h2:1.5rem;--fs-h1:2rem;--control-h:36px;--control-gap:8px}
:root{color-scheme:light;--edge:rgba(37,39,59,.1);--bg:#faf7f4;--fg:#1d1d1b;--muted:#5d5d58;--card:#ffffff;--line:#e3dcd7;--gray:#ebe8e4;--link:#1c5d99;--accent:#1c5d99;--ncaa:#0a4f8f;--ncaa-fill:#0a4f8f;--shadow:0 1px 2px rgba(29,29,27,.06),0 2px 8px rgba(29,29,27,.08);--c-north_central:#c30202;--c-uchicago:#880000}
:root[data-theme="dark"]{color-scheme:dark;--edge:rgba(255,255,255,.1);--bg:#161312;--fg:#ecece6;--muted:#a3a39b;--card:#221c1b;--line:#3a302e;--gray:#2a2524;--link:#7fb3e6;--accent:#7fb3e6;--ncaa:#6fa8dc;--ncaa-fill:#1d5a94;--shadow:0 1px 2px rgba(0,0,0,.4),0 2px 8px rgba(0,0,0,.35);--c-north_central:#ff7a7a;--c-uchicago:#f29b9b}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark;--edge:rgba(255,255,255,.1);--bg:#161312;--fg:#ecece6;--muted:#a3a39b;--card:#221c1b;--line:#3a302e;--gray:#2a2524;--link:#7fb3e6;--accent:#7fb3e6;--ncaa:#6fa8dc;--ncaa-fill:#1d5a94;--shadow:0 1px 2px rgba(0,0,0,.4),0 2px 8px rgba(0,0,0,.35);--c-north_central:#ff7a7a;--c-uchicago:#f29b9b}}
.top{display:flex;flex-wrap:wrap;align-items:flex-start;justify-content:space-between;gap:12px 24px}.top>div:first-child{flex:1 1 520px}
.ctl{display:flex;flex-direction:column;gap:4px}.seglabel{font-size:var(--fs-caption);letter-spacing:.027em;font-weight:500;color:var(--muted);padding-left:2px}
.seg{display:inline-flex;align-items:stretch;border:1px solid var(--line);border-radius:999px;overflow:hidden;background:var(--card)}.seg button{display:inline-flex;align-items:center;justify-content:center;gap:4px;border:0;background:transparent;color:var(--muted);min-height:var(--control-h);padding:4px 12px;font:inherit;font-size:var(--fs-body);cursor:pointer;min-width:min-content}.seg button+button{border-left:1px solid var(--line)}
.seg button::before{content:"";display:inline-block;width:.8em;text-align:left}.seg button.active{background:var(--accent);color:#fff;font-weight:600}.seg button.active::before{content:"\\2713"}
.seg .lbl{display:inline-flex;flex-direction:column}.seg .lbl::after{content:attr(data-t);font-weight:600;height:0;overflow:hidden;visibility:hidden}:root[data-theme="dark"] .seg button.active{color:#161312}@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .seg button.active{color:#161312}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:400 var(--fs-body)/1.5 var(--font-sans);overflow-wrap:break-word}
code,kbd,samp,pre{font-family:var(--font-mono);font-weight:400}:not(pre)>code{font-size:.875em}
h1,h2,h3,h4,strong,b,th{font-weight:600}h1,h2{letter-spacing:-.01em}button{font:inherit}
main{max-width:900px;margin:0 auto;padding:24px 16px 64px}h1{font-size:var(--fs-h1);line-height:1.15;margin:.2em 0}h2{font-size:var(--fs-h2);margin-top:2em}h2,h3{line-height:1.2}
p.sub{color:var(--muted);margin-bottom:1.5em}a{color:var(--link)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(17.5rem,100%),1fr));gap:16px}
.card{background:var(--card);border:1px solid transparent;border-radius:12px;overflow:hidden;box-shadow:0 0 0 1px var(--edge),var(--shadow)}
.card header{display:flex;align-items:center;gap:12px;padding:12px 16px;color:#fff}
.card header img{width:44px;height:44px;object-fit:contain;background:#fff;border-radius:50%;padding:4px}
.card header .who{font-weight:600;font-size:var(--fs-body);line-height:1.25}.card header .what{font-size:var(--fs-small)}
.card .body{padding:14px 16px 16px}.status{font-size:var(--fs-h2);font-weight:600;line-height:1.25;margin:0 0 .5em}
dl{display:grid;grid-template-columns:fit-content(45%) minmax(0,1fr);gap:4px 14px;margin:0;font-size:var(--fs-body)}dt{color:var(--muted)}dd{margin:0;overflow-wrap:break-word}
.meta{color:var(--muted);font-size:var(--fs-small);margin-top:.9em}
.tablewrap{max-width:100%;overflow-x:auto;margin:.6em 0 1.2em}table{border-collapse:collapse;width:auto;font-size:var(--fs-body)}
th,td{border-bottom:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}th.num,td.num{text-align:right}td:first-child,th:first-child{white-space:nowrap}
ul{padding-left:1.2em}li{margin:.35em 0}.timeline li{margin:.7em 0}.timeline time{font-weight:600}
.rules h3{margin:1.5em 0 .3em;font-size:var(--fs-h3)}blockquote{margin:.6em 0;padding:.5em 1em;border:1px solid transparent;background:var(--card);border-radius:8px;box-shadow:0 0 0 1px var(--edge),var(--shadow)}blockquote p{margin:.4em 0}
.event{margin:1.2em 0}.event h3{margin:0 0 .3em;font-size:var(--fs-body)}.small{color:var(--muted);font-size:var(--fs-small)}
.musings{margin-top:3em;padding:18px 20px;border-radius:12px;background:var(--gray);box-shadow:var(--shadow)}.musings h2{margin:0 0 .3em;font-size:var(--fs-h3)}.musings .note{margin:0 0 .9em;font-size:var(--fs-small);font-weight:600;color:var(--muted)}.musings blockquote{margin:0;padding:0;border:0;background:none;box-shadow:none;font-style:italic}.musings blockquote p{margin:.6em 0}
.more{margin-top:3em;padding:16px 18px;border:1px solid transparent;border-radius:12px;background:var(--card);box-shadow:0 0 0 1px var(--edge),var(--shadow)}.more h2{margin:0 0 .4em;font-size:var(--fs-h3)}.more p{margin:0}
p.detail{margin:0 0 .5em}
footer{margin-top:2em;color:var(--muted);font-size:var(--fs-caption);letter-spacing:.027em;border-top:1px solid var(--line);padding-top:1em}
@media (max-width:600px){:root{--control-h:44px}}
thead th[aria-sort]{cursor:pointer;user-select:none}thead th[aria-sort]::after{content:"";display:inline-block;width:.9em;color:var(--faint,var(--muted))}thead th[aria-sort="ascending"]::after{content:"\\25B4"}thead th[aria-sort="descending"]::after{content:"\\25BE"}
"""

JS = r"""
(function(){
const root=document.documentElement,KEY='kerfuffle';
const saved=(()=>{try{return localStorage.getItem(KEY+'-theme')}catch(e){return null}})();
if(saved==='dark'||saved==='light')root.setAttribute('data-theme',saved);
function isDark(){const t=root.getAttribute('data-theme');return t==='dark'||(!t&&matchMedia('(prefers-color-scheme:dark)').matches)}
function paintTheme(){const dark=isDark();document.querySelectorAll('.th').forEach(b=>b.classList.toggle('active',(b.dataset.theme==='dark')===dark));document.querySelectorAll('meta[name=theme-color]').forEach(m=>{m.removeAttribute('media');m.content=dark?'#161312':'#faf7f4'});}
document.querySelectorAll('.th').forEach(b=>b.addEventListener('click',()=>{root.setAttribute('data-theme',b.dataset.theme);try{localStorage.setItem(KEY+'-theme',b.dataset.theme)}catch(e){}paintTheme();}));
matchMedia('(prefers-color-scheme:dark)').addEventListener('change',paintTheme);
paintTheme();
})();
// Sortable tables. Click a header to sort by that column. Click again to reverse.
(function(){
function cellKey(td){if(!td)return '';const t=td.querySelector('time[datetime]');const raw=td.dataset.sort!==undefined?td.dataset.sort:t?t.getAttribute('datetime'):td.textContent.trim();const n=parseFloat(String(raw).replace(/[,%#$]/g,''));return isNaN(n)||!/^[-+#$]?[\d.,]+%?$/.test(String(raw).replace(/\s/g,''))?String(raw).toLowerCase():n;}
document.querySelectorAll('table').forEach(t=>{
  const head=t.tHead,body=t.tBodies[0];if(!head||!body||body.rows.length<2)return;
  const ths=[...head.rows[head.rows.length-1].cells];
  ths.forEach((th,i)=>{th.setAttribute('aria-sort','none');th.tabIndex=0;
    const go=()=>{const dir=th.getAttribute('aria-sort')==='ascending'?'descending':'ascending';ths.forEach(h=>h.setAttribute('aria-sort','none'));th.setAttribute('aria-sort',dir);
      const rows=[...body.rows];rows.sort((a,b)=>{const x=cellKey(a.cells[i]),y=cellKey(b.cells[i]);const r=typeof x==='number'&&typeof y==='number'?x-y:typeof x==='number'?-1:typeof y==='number'?1:String(x).localeCompare(String(y));return dir==='ascending'?r:-r;});
      rows.forEach(r=>body.appendChild(r));};
    th.addEventListener('click',go);th.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();go();}});});
});
})();
"""

CITY_RE = re.compile(r"^[A-Z][A-Za-z.' -]+, ([A-Z][a-z]{1,4}\.?|[A-Z]{2})$")
TIME_RE = re.compile(r"^(\d{1,2}(:\d{2})? ?(AM|PM)( ?\(?[A-Z]{2,3}\)?)?|TBA|TBD)$")
STATUS_RE = re.compile(r"(?i)postpone|cancel|forfeit|no contest|suspend|^tba$|^ppd$")
RESULT_RE = re.compile(r"^(W|L|T),?$")
SCORE_RE = re.compile(r"^\d+-\d+(\s*\(.*\))?$")
RANK_RE = re.compile(r"^(#\d+|RV|No\. ?\d+)$")
NOISE_RE = re.compile(r"^(Watch.*|Listen.*|Live Stats|Game Day Program|Tickets)$")


def esc(text):
    return html.escape(str(text), quote=True)


def structure_row(row):
    """Turn a normalized schedule row into labeled fields."""
    tokens = [t.strip() for t in row.split("|") if t.strip() and not NOISE_RE.match(t.strip())]
    fields = {}
    if not tokens:
        return fields
    fields["Date"] = tokens[0]
    rest = tokens[1:]
    if rest and re.match(r"^[A-Z][a-z]{2} \d{1,2} \(", rest[0]):
        fields["Date"] += " to " + rest.pop(0)  # multi-day tournament rows
    if rest and TIME_RE.match(rest[0]):
        fields["Time"] = rest.pop(0)
    marker = next((i for i, t in enumerate(rest) if t in ("vs", "at", "vs.")), None)
    if marker is not None:
        fields["Home or away"] = "Home" if rest[marker].startswith("vs") else "Away"
        rest = rest[marker + 1:]
        if rest and RANK_RE.match(rest[0]):
            fields["Opponent"] = f"{rest.pop(0)} "
        if rest:
            fields["Opponent"] = fields.get("Opponent", "") + rest.pop(0)
    elif rest:
        fields["Opponent"] = rest.pop(0)
    note, location, status = [], [], []
    i = 0
    while i < len(rest):
        token = rest[i]
        if RESULT_RE.match(token) and i + 1 < len(rest) and SCORE_RE.match(rest[i + 1]):
            status.append(f"{token.rstrip(',')} {rest[i + 1]}")
            i += 2
            continue
        if STATUS_RE.search(token) and location:
            status.append(token)  # the result cell comes after the venue
        elif STATUS_RE.search(token) and not location and TIME_RE.match(token):
            status.append(token)
        elif CITY_RE.match(token):
            location.append(token)
        elif location and not status:
            location.append(token)  # venue name follows the city
        else:
            note.append(token)  # promotion or sponsor text sits before the location
        i += 1
    if location:
        fields["Location"] = ", ".join(location)
    if status:
        fields["Status"] = "; ".join(status)
    if note:
        fields["Note"] = "; ".join(note)
    return fields


def load_snapshot(slug):
    path = SNAP_DIR / f"{slug}.json"
    return json.loads(path.read_text()) if path.exists() else None


def game_for(snapshot, prefix=GAME_DATE_TOKEN):
    return next((g for g in snapshot["games"] if g["key"].startswith(prefix)), None)


def fields_html(fields):
    parts = []
    for name in FIELD_ORDER:
        if name in fields:
            parts.append(f'<dt>{esc(name)}</dt><dd data-ste="quote">{esc(fields[name])}</dd>')
    return "<dl>" + "".join(parts) + "</dl>"


def school_card(school):
    snap = load_snapshot(school["slug"])
    head = (f'<header style="background:{school["color"]};color:{school["text"]}">'
            f'<img src="{esc(school["logo"])}" alt="{esc(school["name"])} logo">'
            f'<div><div class="who">{esc(school["name"])} {esc(school["mascot"])}</div>'
            f'<div class="what">Official schedule page</div></div></header>')
    if snap is None:
        return f'<div class="card">{head}<div class="body"><p>No snapshot yet.</p></div></div>'
    game = game_for(snap)
    fields = structure_row(game["row"]) if game else {}
    status = fields.get("Status") or ("Listed, no status shown" if game else "Game not listed")
    overall = re.sub(r"\s+", " ", next((r for r in snap["record"] if r.startswith("Overall")), ""))
    checked = datetime.fromisoformat(snap["fetched_at"]).strftime("%Y-%m-%d %H:%M") + " Central"
    return (f'<div class="card">{head}<div class="body">'
            f'<p class="status" style="color:var(--c-{school["slug"]})" data-ste="quote">{esc(status)}</p>'
            f'{fields_html(fields)}'
            f'<p class="meta"><span data-ste="quote">{esc(overall)}</span><br>Checked {esc(checked)} &middot; <a href="{esc(school["schedule_url"])}">schedule page</a></p>'
            f'</div></div>')


def manual_cards():
    if not MANUAL.exists():
        return ""
    cards = []
    for src in json.loads(MANUAL.read_text()):
        cards.append(
            f'<div class="card"><header style="background:var(--ncaa-fill);color:#fff">'
            f'<div><div class="who">{esc(src["name"])}</div><div class="what">Official scoreboard</div></div></header>'
            f'<div class="body"><p class="status" style="color:var(--ncaa)">{esc(src["status"])}</p>'
            f'<p class="detail">{esc(src["detail"])}</p>'
            f'<p class="meta">Checked {esc(src["checked"])} Central &middot; <a href="{esc(src["url"])}">scoreboard</a></p>'
            f'</div></div>')
    return "\n".join(cards)


def diff_table(old_fields, new_fields):
    rows = []
    for name in FIELD_ORDER:
        before, after = old_fields.get(name, ""), new_fields.get(name, "")
        if before != after:
            rows.append(f"<tr><td>{esc(name)}</td><td data-ste=\"quote\">{esc(before) or '&mdash;'}</td><td data-ste=\"quote\">{esc(after) or '&mdash;'}</td></tr>")
    if not rows:
        return "<p class=\"small\">Only expanded details changed.</p>"
    return "<div class=\"tablewrap\"><table><thead><tr><th>Field</th><th>Before</th><th>After</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>"


def record_table(old, new):
    pairs = {}
    for line in old:
        name, _, value = re.sub(r"\s+", " ", line).partition(" ")
        pairs.setdefault(name, ["", ""])[0] = value
    for line in new:
        name, _, value = re.sub(r"\s+", " ", line).partition(" ")
        pairs.setdefault(name, ["", ""])[1] = value
    rows = [f"<tr><td>{esc(k)}</td><td data-ste=\"quote\">{esc(v[0])}</td><td data-ste=\"quote\">{esc(v[1])}</td></tr>" for k, v in pairs.items() if v[0] != v[1]]
    return "<div class=\"tablewrap\"><table><thead><tr><th>Record line</th><th>Before</th><th>After</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>"


def change_log_html():
    if not CHANGES_JSONL.exists():
        return "<p>No checks recorded yet.</p>"
    events = [json.loads(line) for line in CHANGES_JSONL.read_text().splitlines() if line.strip()]
    if not events:
        return "<p>No checks recorded yet.</p>"
    blocks = []
    for event in reversed(events):
        when = datetime.fromisoformat(event["time"]).strftime("%Y-%m-%d %H:%M") + " Central"
        school = event["school"]
        kind = event["type"]
        if kind == "baseline":
            body = f'<p class="small">Tracking started. The schedule page listed {event["games"]} games.</p>'
            title = f"{school}: first snapshot"
        elif kind == "record":
            title = f"{school}: published record changed"
            body = record_table(event["old"], event["new"])
        elif kind == "changed":
            title = f"{school}: game listing changed"
            body = f'<p class="small" data-ste="quote">{esc(event["key"].replace(" | ", ", "))}</p>' + diff_table(structure_row(event["old"]), structure_row(event["new"]))
        elif kind == "added":
            title = f"{school}: game added"
            body = fields_html(structure_row(event["new"]))
        elif kind == "removed":
            title = f"{school}: game removed"
            body = fields_html(structure_row(event["old"]))
        else:
            title = f"{school}: expanded details changed"
            body = f'<p class="small" data-ste="quote">{esc(event.get("key", "").replace(" | ", ", "))}</p>'
        blocks.append(f'<div class="event"><h3>{esc(when)} &middot; {esc(title)}</h3>{body}</div>')
    return "\n".join(blocks)


def main():
    SITE_DIR.mkdir(exist_ok=True)
    story = STORY.read_text() if STORY.exists() else ""
    built = datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d %H:%M")  # same clock on the Mac and on GitHub runners
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="darkreader-lock">
<meta name="theme-color" content="#faf7f4" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#161312" media="(prefers-color-scheme: dark)">
<title>Chicago and North Central Kerfuffle</title>
<meta name="ste-allow" content="III, II, CT, ET, IA, MA, OH, PK, TBA, DIII, NPI, CCIW, UAA">
<meta name="description" content="How UChicago, North Central (IL), and the NCAA list the September 30, 2026 women's soccer game the teams did not play. Updated about every 10 days.">
<link rel="icon" href="assets/uchicago.png">
<script data-goatcounter="https://chicagoandnorthcentralkerfuffle.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:ital,wght@0,400;1,400&family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400&display=swap">
<style>{CSS}</style></head><body><main>
<div class="top"><div><h1>The Chicago and North Central Kerfuffle</h1>
<p class="sub">UChicago and North Central (IL) did not play their September 30, 2026 women's soccer game. UChicago lists it as a forfeit. North Central and the NCAA list it as canceled. The tracker checks both schools' schedule pages about every 10 days and records each change.</p></div>
<div class="ctl"><span class="seglabel" id="lbl-theme">Theme</span><div class="seg" role="group" aria-labelledby="lbl-theme"><button type="button" class="th" data-theme="light"><span class="lbl" data-t="Light">Light</span></button><button type="button" class="th" data-theme="dark"><span class="lbl" data-t="Dark">Dark</span></button></div></div></div>
<h2 id="now">Current listings</h2>
<div class="cards">
{chr(10).join(school_card(s) for s in SCHOOLS)}
{manual_cards()}
</div>
{story}
<h2 id="changes">Change log</h2>
{change_log_html()}
<section class="musings">
<h2 id="musings">Scott's Musings</h2>
<p class="note">This is my opinion. The sections above cite their sources. This box does not, and I have no idea what occurred in the Chicago vs. North Central (IL) game.</p>
<blockquote data-ste="quote">
<p>&ldquo;The NCAA may very well have a good reason for the rule that a game that has not started can only be a no-contest, but especially in the NPI world, it creates some perverse incentives.</p>
<p>A team that is above the at-large cutline (either real or projected, depending on the time in the season), doesn't have much of an incentive to play a final game, especially one they might lose. This creates the incentive to &ldquo;invent&rdquo; a reason to not play the game.</p>
<p>I assumed that pure pride, decency, competitiveness, or conference-specific rules would prevent such occurrences.</p>
<p>But even a single one occurring would be an extremely bad look for that team and the NCAA.&rdquo;</p>
</blockquote>
</section>
<section class="more">
<h2 id="more">More Division III numbers</h2>
<p>The Chicago and North Central Kerfuffle is a side project of <a href="https://thed3statlab.com/">The D3 Stat Lab</a>, an independent Division III women's basketball analytics site. It publishes NCAA Power Index (NPI) rankings, season simulations with tournament odds, composite ratings, and conference rankings through the season. If the NPI angle in this story interests you, that site explains and tracks the metric.</p>
</section>
<footer>Built {esc(built)} Central. This site is not affiliated with either school, the CCIW, the UAA, or the NCAA. Schedule data comes from the schools' public schedule pages. Quotes come from the linked public posts. Logos belong to their schools.</footer>
</main><script>{JS}</script></body></html>
"""
    # Every external link opens in a new tab, including the ones inside content/story.html.
    page = re.sub(r'<a href="(https?://[^"]*)"(?![^>]*\btarget=)', r'<a href="\1" target="_blank" rel="noopener"', page)
    OUT.write_text(page)
    print(f"wrote {OUT} ({len(page)} bytes)")


if __name__ == "__main__":
    main()
