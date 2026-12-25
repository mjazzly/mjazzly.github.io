#!/usr/bin/env python3
"""Pre-publish checks for mjazzly.github.io. Exit 1 on any failure.
Run from the repo root: python3 scripts/check.py
       python3 scripts/check.py --draft   (Routes: stops held back are counted instead of failing)
"""
import re, sys, json, pathlib, html.parser, subprocess

PAGES = ["index.html", "systems.html", "routes.html", "built.html", "aiwork.html", "dashboards.html", "clarity.html", "frames.html", "deconstruct.html", "scorecard.html", "output-01.html", "output-01-board.html", "output-02.html", "output-03.html", "output-04.html", "output-06.html", "casefiles.html", "operator.html", "models.html", "knowledge.html", "chapters.html", "tayori-terminal.html"]
BANNED_WORDS = ["marketing", "enablement", "agentic", "FDE", "real users", "What it is, in brief"]   # never on the site, in any case (the last: the home block's old quiet link, replaced by "Take a quick look first")
BANNED_CHARS = {"\u2014": "em dash", "\u2013": "en dash"}
failures = []

class Balance(html.parser.HTMLParser):
    VOID = {"meta", "link", "br", "img", "input", "hr", "source", "track"}
    def __init__(self):
        super().__init__(); self.stack = []; self.bad = []
    def handle_starttag(self, t, a):
        if t not in self.VOID: self.stack.append(t)
    def handle_endtag(self, t):
        if self.stack and self.stack[-1] == t: self.stack.pop()
        else: self.bad.append((t, self.getpos()))

def spare_route_words(src):
    """routes.html without the one use of a banned word it may make: "marketing" in a string that comes
    from scripts/routes/marketing.json, inside that route's own section, and in its title, which is its name. Each must match
    the data whole, so a word typed into the page, the head, the description or another route still fails. The route's
    switch button is written by routes.js from the same name."""
    f = pathlib.Path("scripts/routes/marketing.json")
    if not f.is_file(): return src
    d = json.loads(f.read_text(encoding="utf-8")); own = {d["name"] + ", "}
    def gather(x):
        if isinstance(x, str): own.add(x)
        for y in x.values() if isinstance(x, dict) else x if isinstance(x, list) else []: gather(y)
    gather({k: v for k, v in d.items() if k != "note"})
    own |= {"#" + s["id"] for s in d["stops"]}   # a related stop's link is the stop's own id with a "#" before it
    def one(m): return " " if all(t in own for t in html.unescape(m.group(0)).split("|")) else m.group(0)
    return re.sub(r'<section class="rt-route" id="%s".*?(?=<section class="rt-route"|<!--/ROUTES-->)' % d["industry"],
                  lambda s: re.sub(r'(?<=>)[^<]+(?=<)|(?<==")[^"]*(?=")', one, s.group(0)), src, flags=re.S)

def visible_text(src):
    # strip comments (markers and comments are allowed to contain anything)
    return re.sub(r"<!--.*?-->", "", src, flags=re.S)

for page in PAGES:
    path = pathlib.Path(page)
    if not path.exists():
        failures.append(f"{page}: missing"); continue
    src = path.read_text(encoding="utf-8")
    vis = visible_text(src)
    for ch, name in BANNED_CHARS.items():
        n = vis.count(ch)
        if n: failures.append(f"{page}: {n} {name}(s) in visible content")
    for w in BANNED_WORDS:
        text = visible_text(spare_route_words(src)) if page == "routes.html" and w == "marketing" else vis
        for m in re.finditer(w, text, flags=re.I):
            line = text[:m.start()].count("\n") + 1
            failures.append(f"{page}: banned word '{w}' at line ~{line}")
    b = Balance(); b.feed(vis)
    if b.stack: failures.append(f"{page}: unclosed tags {b.stack}")
    if b.bad: failures.append(f"{page}: mismatched closing tags {b.bad[:3]}")
    # nav: the three shelves, in order, with every page under its shelf (written by scripts/nav.py)
    shelves = re.findall(r'data-shelf="([a-z]+)"', src)
    if shelves != ["craft", "compass", "bookshelf"]:
        failures.append(f"{page}: shelves are {shelves}, run scripts/nav.py")
    navm = re.search(r'<nav class="top.*?</nav>', src, re.S)
    order = re.findall(r'class="go" href="([^"]+)"', navm.group(0)) if navm else []
    want = ["aiwork.html", "dashboards.html", "casefiles.html", "built.html", "systems.html", "routes.html", "operator.html", "models.html", "clarity.html", "frames.html", "deconstruct.html", "knowledge.html", "chapters.html"]
    if order != want:
        failures.append(f"{page}: nav pages are {order}, run scripts/nav.py")

# The walk (tour.js): every stop that is on opens on a page of the site, at an anchor that exists, and lights
# parts that sit inside it; its words keep the site's rules; the start links point at stop 1 and count the stops
class Tree(html.parser.HTMLParser):
    VOID = Balance.VOID
    def __init__(self):
        super().__init__(); self.nodes = []; self.open = []
    def handle_starttag(self, t, a):
        a = dict(a)
        self.nodes.append({"tag": t, "id": a.get("id"), "cls": (a.get("class") or "").split(), "attrs": a,
                           "up": self.open[-1] if self.open else None})
        if t not in self.VOID: self.open.append(len(self.nodes) - 1)
    def handle_endtag(self, t):
        for k in range(len(self.open) - 1, -1, -1):
            if self.nodes[self.open[k]]["tag"] == t: del self.open[k:]; break

def simple(node, sel):
    m = re.fullmatch(r"([a-z0-9]*)((?:[#.][\w-]+)*)", sel)
    if not m: return False
    if m.group(1) and node["tag"] != m.group(1): return False
    for kind, name in re.findall(r"([#.])([\w-]+)", m.group(2)):
        if kind == "#" and node["id"] != name: return False
        if kind == "." and name not in node["cls"]: return False
    return True

def select(tree, query):
    *ups, last = query.split()
    found = []
    for i, node in enumerate(tree.nodes):
        if not simple(node, last): continue
        want, up = list(ups), node["up"]
        while want and up is not None:
            if simple(tree.nodes[up], want[-1]): want.pop()
            up = tree.nodes[up]["up"]
        if not want: found.append(node)
    return found

tour = pathlib.Path("tour.js")
# the two walks: their marker, the pages that carry a start link to stop 1, the prefix in ?tour=, and words
# kept off that walk's cards beyond the site's own rules (the data tour: SQL never named, dbt models are tested tables)
WALKS = [("STOPS", ("index.html", "aiwork.html"), "", []),
         ("STOPS:data", ("index.html", "dashboards.html"), "data-", [r"\bSQL\b", r"\bdbt\b"])]
if not tour.exists():
    failures.append("tour.js: missing")
else:
    tsrc = tour.read_text(encoding="utf-8")
    for ch, name in BANNED_CHARS.items():
        if ch in tsrc: failures.append(f"tour.js: {name} in the walk")
    words = " ".join(re.findall(r'"(?:try|shows)":\s*"([^"]*)"', tsrc) + re.findall(r'END_LINE = "([^"]*)"', tsrc))
    for w in BANNED_WORDS + [r"\bwar\b", r"\bthings?\b"]:
        if re.search(w, words, flags=re.I): failures.append(f"tour.js: banned word '{w}' in the card words")
    for mark, starts, pre, banned in WALKS:
        tag = "the AI tour" if not pre else "the data tour"
        m = re.search(r"/\*" + re.escape(mark) + r"\*/(.*?)/\*/" + re.escape(mark) + r"\*/", tsrc, re.S)
        if m is None: failures.append(f"tour.js: no stop list between the {mark} markers"); continue
        try: stops = json.loads(m.group(1))
        except ValueError as e: failures.append(f"tour.js: {tag}'s stop list is not plain JSON ({e})"); continue
        own = " ".join(x for s in stops for x in (s.get("try", ""), s.get("shows", "")))
        for w in banned:
            if re.search(w, own): failures.append(f"tour.js: '{w}' in {tag}'s card words")
        on = [s for s in stops if s.get("on")]
        for k, s in enumerate(on, 1):
            where = f"tour.js {tag} stop {k}"
            page = pathlib.Path(s["page"])
            if s["page"] not in PAGES or not page.exists():
                failures.append(f"{where}: page {s['page']} is not on the site"); continue
            src = page.read_text(encoding="utf-8")
            tree = Tree(); tree.feed(src)
            if not select(tree, "#" + s["anchor"]):
                failures.append(f"{where}: no #{s['anchor']} on {s['page']}"); continue
            scripts = "".join(pathlib.Path(x).read_text(encoding="utf-8") for x in re.findall(r'<script src="([\w.-]+\.js)', src) if pathlib.Path(x).exists())
            for q in s["lit"]:
                if not q.startswith("#" + s["anchor"] + " "):
                    failures.append(f"{where}: lit part '{q}' does not start inside #{s['anchor']}")
                elif not select(tree, q):
                    # a part the page's own script draws (the Check-in's printed pass) passes when that script names it
                    drawn = re.search(r"[.]([\w-]+)$", q)
                    if not (drawn and f'"{drawn.group(1)}"' in scripts):
                        failures.append(f"{where}: lit part '{q}' not found on {s['page']}")
            if s.get("open"):
                links = select(tree, s["open"])
                if not links or links[0]["tag"] != "a" or links[0]["attrs"].get("target") != "_blank":
                    failures.append(f"{where}: its Open it link '{s['open']}' is not an outside link on {s['page']}")
            if s.get("folded") and not select(tree, "#" + s["anchor"] + " .case-toggle"):
                failures.append(f"{where}: marked folded, but #{s['anchor']} holds no .case-toggle")
            ic = f'id="ic-{s["icon"]}"'
            if ic not in src: failures.append(f"{where}: icon ic-{s['icon']} is not in the sprite")
        if on:
            # each start pill points at stop 1, and the card it is described by (aria-describedby) names the stop count
            first = f'href="{on[0]["page"]}?tour={pre}1#{on[0]["anchor"]}"'
            say = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"][len(on)] + " stops"
            for page in starts:
                src = pathlib.Path(page).read_text(encoding="utf-8")
                pill = re.search(r'<div class="tour-start">.*?<span class="tour-pick"><a ' + re.escape(first) + r' aria-describedby="([\w-]+)">', src, re.S)
                card = pill and re.search(r'<span class="tour-card" id="' + re.escape(pill.group(1)) + r'" role="tooltip">([^<]*)</span>', src)
                if not pill:
                    failures.append(f"{page}: no start pill pointing at {tag}'s stop 1 ({first})")
                elif not card:
                    failures.append(f"{page}: {tag}'s start pill has no card #{pill.group(1)}")
                elif not card.group(1).lower().startswith(say):
                    failures.append(f"{page}: {tag}'s start card does not open with '{say.capitalize()}'")

# WORK-05 and the Scorecard page against the scorecard's records: the table and every data-sc number
sc = pathlib.Path("..", "scorecard")
if not (sc / "results").is_dir():
    failures.append("../scorecard not found: WORK-05's numbers cannot be checked against its records")
else:
    try:
        fetched = subprocess.run(["git", "-C", str(sc), "fetch", "--quiet"], capture_output=True, timeout=30).returncode == 0
    except subprocess.TimeoutExpired:
        fetched = False
    behind = subprocess.run(["git", "-C", str(sc), "rev-list", "--count", "HEAD..@{u}"], capture_output=True, text=True).stdout.strip()
    if not fetched:
        print("note: ../scorecard could not be fetched; WORK-05 checked against its local records")
    elif behind not in ("", "0"):
        failures.append(f"../scorecard is {behind} commit(s) behind its origin: pull it, then run scripts/scorecard.py")
    r = subprocess.run([sys.executable, "scripts/scorecard.py", "--check"], capture_output=True, text=True)
    if r.returncode:
        failures += [f"{line}: run scripts/scorecard.py" for line in (r.stdout + r.stderr).strip().splitlines()]

# WORK-10 on AI Work against the sourced brief's records (scripts/work10.py). ../sourced-brief is read only:
# git is never run there, so its HEAD is read from its own .git files and its origin's main from GitHub
sbr = pathlib.Path("..", "sourced-brief")
if not (sbr / "eval" / "results-graph").is_dir():
    failures.append("../sourced-brief not found: WORK-10's numbers cannot be checked against its records")
else:
    def head_of(repo):
        g = repo / ".git"
        ref = (g / "HEAD").read_text().strip()
        if not ref.startswith("ref: "): return ref
        name = ref[5:]
        if (g / name).exists(): return (g / name).read_text().strip()
        packed = g / "packed-refs"
        for ln in (packed.read_text().splitlines() if packed.exists() else []):
            if ln.endswith(" " + name): return ln.split()[0]
        return ""
    try:
        r = subprocess.run(["git", "ls-remote", "https://github.com/mjazzly/sourced-brief", "refs/heads/main"], capture_output=True, text=True, timeout=30)
        origin = r.stdout.split()[0] if r.returncode == 0 and r.stdout.strip() else ""
    except subprocess.TimeoutExpired:
        origin = ""
    local = head_of(sbr)
    if not origin:
        print("note: the sourced brief's origin could not be reached; WORK-10 checked against its local records")
    elif local != origin:
        failures.append(f"../sourced-brief is at {local[:7]}, its origin's main at {origin[:7]}: pull it, then run scripts/work10.py")
    r = subprocess.run([sys.executable, "scripts/work10.py", "--check"], capture_output=True, text=True)
    if r.returncode:
        failures += [f"{line}: run scripts/work10.py" for line in (r.stdout + r.stderr).strip().splitlines()]
aj = pathlib.Path("aiwork.js")
if not aj.exists():
    failures.append("aiwork.js: missing")
else:
    asrc = aj.read_text(encoding="utf-8")
    for ch, name in BANNED_CHARS.items():
        if ch in asrc: failures.append(f"aiwork.js: {asrc.count(ch)} {name}(s)")
    for w in BANNED_WORDS + [r"\bwar\b", r"\bthings?\b"]:
        if re.search(w, asrc, flags=re.I): failures.append(f"aiwork.js: banned word '{w}'")

# Deconstruct: every word of its pieces lives in deconstruct.js, so the word rules are checked there too;
# DECONSTRUCT-03's record and the page's no-JavaScript view must match what scripts/deconstruct.py writes
dj = pathlib.Path("deconstruct.js")
if not dj.exists():
    failures.append("deconstruct.js: missing")
else:
    dsrc = dj.read_text(encoding="utf-8")
    for ch, name in BANNED_CHARS.items():
        if ch in dsrc: failures.append(f"deconstruct.js: {dsrc.count(ch)} {name}(s)")
    for w in BANNED_WORDS + [r"\bwar\b", r"\bthings?\b"]:
        for m in re.finditer(w, dsrc, flags=re.I):
            failures.append(f"deconstruct.js: banned word '{w}' at line ~{dsrc[:m.start()].count(chr(10)) + 1}")
    if re.search(r"(?:US)?\$\s?\d|\bUSD\b|\bRM\s?\d", dsrc): failures.append("deconstruct.js: a money amount")
    r = subprocess.run([sys.executable, "scripts/deconstruct.py", "--check"], capture_output=True, text=True)
    if r.returncode:
        failures += [f"{line}: run scripts/deconstruct.py" for line in (r.stdout + r.stderr).strip().splitlines()]

# Dashboards: the picture's guided read, the record and the definitions are written by scripts/dashboards.py
# from ../data-answers; the page must match what it writes, and every repo link must point at a file there
r = subprocess.run([sys.executable, "scripts/dashboards.py", "--check"], capture_output=True, text=True)
if r.returncode:
    failures += [f"{line}: run scripts/dashboards.py" for line in (r.stdout + r.stderr).strip().splitlines()]
dbj = pathlib.Path("dashboards.js")
if not dbj.exists():
    failures.append("dashboards.js: missing")
else:
    dbsrc = dbj.read_text(encoding="utf-8")
    for ch, name in BANNED_CHARS.items():
        if ch in dbsrc: failures.append(f"dashboards.js: {dbsrc.count(ch)} {name}(s)")
    for w in BANNED_WORDS + [r"\bwar\b", r"\bthings?\b"]:
        for m in re.finditer(w, dbsrc, flags=re.I):
            failures.append(f"dashboards.js: banned word '{w}' at line ~{dbsrc[:m.start()].count(chr(10)) + 1}")

# The night: a page that links night.css keeps the shared system's shape. night.css comes before any
# page stylesheet; a page with an arrival band names its own seam (data-seam is the file's own name, so no page
# draws another's), loads night.js and carries the canvas and the seam; its knots land on a thread of the home page;
# its ending points at the next page in the reading order (scripts/nav.py); no inline styles outside drawings; and
# the brief's words stay off it ("thing", "war"). ", not " is printed as a note for review, since a pattern cannot
# tell an "X, not Y" sentence from a plain one.
sys.path.insert(0, "scripts")
import nav as navmod
THREADS = {"hood", "sys", "chaos", "pilot"}
notes = []
def words_of(src):
    src = re.sub(r"<!--.*?-->|<script.*?</script>|<style.*?</style>|<svg.*?</svg>|<template.*?</template>", " ", src, flags=re.S)
    return re.sub(r"<[^>]+>", " ", src)
PLACE_PAGES = navmod.PLACE_PAGES   # places of their own beside the shelves: checked on their own terms below
for page in PAGES:
    src = pathlib.Path(page).read_text(encoding="utf-8") if pathlib.Path(page).exists() else ""
    links = re.findall(r'<link rel="stylesheet" href="([\w.-]+\.css)', src)
    if "night.css" not in links: continue
    own = [c for c in links if c not in ("style.css", "motion.css", "night.css")]
    if links[:3] != ["style.css", "motion.css", "night.css"]:
        failures.append(f"{page}: night.css must follow style.css and motion.css, before {own or 'any page stylesheet'}")
    nx = re.search(r'<!--NEXT-->\s*<nav class="next-seam"[^>]*><a href="([^"]+)"', src)
    if page in PLACE_PAGES:
        pass   # a place carries no ending (its own block checks that)
    elif not nx or nx.group(1) != navmod.next_href(page):
        failures.append(f"{page}: its ending does not point at {navmod.next_href(page)}: run scripts/nav.py")
    if re.search(r"\sstyle=", re.sub(r"<svg.*?</svg>", "", src, flags=re.S)):
        failures.append(f"{page}: an inline style outside a drawing")
    band = re.search(r'<header class="arrival" data-seam="([^"]*)"', src)
    if page != "index.html" and page not in PLACE_PAGES:
        if not band or band.group(1) != page[:-5]:
            failures.append(f"{page}: its arrival band must carry data-seam=\"{page[:-5]}\"")
        if '<canvas class="arrival-field"' not in src or '<svg class="arrival-seam"' not in src:
            failures.append(f"{page}: its arrival band lacks the field canvas or the seam")
        if '<script src="night.js' not in src:
            failures.append(f"{page}: an arrival band without night.js")
    for k in re.findall(r'class="thread-knots".*?</ul>', src, re.S):
        for href in re.findall(r'href="([^"]+)"', k):
            m = re.fullmatch(r"index\.html#thread-(\w+)", href)
            if not m or m.group(1) not in THREADS:
                failures.append(f"{page}: a thread knot points at {href}, not at a thread on the home page")
    vis = words_of(src)
    for w in [r"\bwar\b", r"\bthings?\b"]:
        for m in re.finditer(w, vis, flags=re.I):
            failures.append(f"{page}: '{m.group(0)}' in the page's words")
    for m in re.finditer(r"[^.]{0,50}, not [^.]{0,40}", re.sub(r"(\d+ of \d+), not met", r"\1 not met", vis)):   # a verdict in a table ("7 of 8, not met") is no contrast
        notes.append(f"{page}: \"{' '.join(m.group(0).split())}\"")
# The skies: a night page's data-sky is its shelf's (Craft craft, Compass compass, Bookshelf bookshelf),
# so no page is left in a trial sky; home carries none, and the pages that hang from AI Work count as Craft. Its knots
# are its row of the threads table, in order.
SHELF_OF = {f: key for key, _, _, _, items in navmod.GROUPS for f, *_ in items}
KNOTS = {"aiwork.html": ["sys", "chaos", "pilot"], "dashboards.html": ["sys", "chaos"], "casefiles.html": ["sys", "hood"],
         "built.html": ["hood", "pilot"], "systems.html": ["sys", "chaos"], "routes.html": ["pilot", "sys"], "frames.html": ["pilot", "sys"],
         "clarity.html": ["hood", "pilot"], "deconstruct.html": ["hood", "chaos"], "models.html": ["chaos", "sys"],
         "operator.html": ["hood", "sys"], "knowledge.html": ["hood", "sys"], "chapters.html": ["chaos", "pilot"],
         # the pages that hang from AI Work: an output page is the look under the hood of one run
         "output-01.html": ["hood", "pilot"], "output-01-board.html": ["hood", "pilot"], "output-02.html": ["hood", "sys"],
         "output-03.html": ["hood", "sys"], "output-04.html": ["hood", "sys"], "output-06.html": ["hood", "pilot"],
         "scorecard.html": ["sys", "chaos"]}
for page in PAGES:
    src = pathlib.Path(page).read_text(encoding="utf-8") if pathlib.Path(page).exists() else ""
    if not re.search(r'<link rel="stylesheet" href="night\.css', src): continue
    if page in PLACE_PAGES: continue   # a place's sky and its lack of knots are checked in its own block
    sky = re.search(r'<html[^>]*\sdata-sky="([^"]*)"', src)
    want = None if page == "index.html" else SHELF_OF.get(navmod.HERE.get(page, page))
    if (sky.group(1) if sky else None) != want:
        failures.append(f"{page}: its sky is {sky.group(1) if sky else 'none'}, its shelf's is {want or 'none'}")
    knots = re.search(r'class="thread-knots".*?</ul>', src, re.S)
    if page != "index.html" and page not in KNOTS:
        failures.append(f"{page}: a night page with no row in the threads table")
    if page in KNOTS and knots:
        got = re.findall(r'index\.html#thread-(\w+)', knots.group(0))
        if got != KNOTS[page]:
            failures.append(f"{page}: its knots are {', '.join(got)}; the threads table gives {', '.join(KNOTS[page])}")

# AI Work's counts: the number words in the arrival's title and line, "N entries, at a glance" and the
# nav line must agree with the entries on the page and with each group's; each group's row in the index holds a
# tile for every entry in that group. Hidden entries (<template data-hidden>) are left out.
NUMS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
aw = re.sub(r"<template.*?</template>", " ", pathlib.Path("aiwork.html").read_text(encoding="utf-8"), flags=re.S)
def nums_in(text): return [NUMS.index(w.lower()) for w in re.findall(r"[A-Za-z]+", re.sub(r"<[^>]+>", " ", text)) if w.lower() in NUMS]
works = [m.start() for m in re.finditer(r'<section id="work-\d+">', aw)]
groups = [m.start() for m in re.finditer(r'<section class="group"', aw)]
per_group = [sum(1 for w in works if g < w < (groups[i + 1] if i + 1 < len(groups) else len(aw))) for i, g in enumerate(groups)]
band = re.search(r'<header class="arrival".*?<h1>(.*?)</h1>.*?<p class="arrival-line">(.*?)</p>', aw, re.S)
if not band:
    failures.append("aiwork.html: no arrival title and line to count")
else:
    t = nums_in(band.group(1))
    if not t or t[0] != len(works):
        failures.append(f"aiwork.html: the title says {NUMS[t[0]] if t else 'no number'} entries, the page has {NUMS[len(works)]}")
    if nums_in(band.group(2)) != per_group:
        failures.append(f"aiwork.html: the arrival line counts {', '.join(NUMS[n] for n in nums_in(band.group(2)))}; the groups hold {', '.join(NUMS[n] for n in per_group)}")
glance = re.search(r"([A-Za-z]+) entries, at a glance", aw)
if not glance or nums_in(glance.group(1)) != [len(works)]:
    failures.append(f"aiwork.html: \"{glance.group(0) if glance else 'N entries, at a glance'}\" does not match the {NUMS[len(works)]} entries")
nav_line = next(line for key, _, _, _, items in navmod.GROUPS for f, _, _, line in items if f == "aiwork.html")
if nums_in(nav_line)[:1] != [len(works)]:
    failures.append(f"scripts/nav.py: the AI Work line \"{nav_line}\" does not match the {NUMS[len(works)]} entries")
rows = re.split(r'<div class="entry-group">', aw.split('<section id="entries">', 1)[-1].split("</section>", 1)[0])[1:]
tiles = [r.count('class="tile entry"') for r in rows]
if tiles != per_group:
    failures.append(f"aiwork.html: the index's groups hold {tiles} tiles; the groups hold {per_group} entries")

# Round 2: the counts on Dashboards, Case Files and Built, read from the pages themselves, so a title,
# a line or a number never drifts from what the page holds.
def first_num(text):
    n = nums_in(text)
    return n[0] if n else None
def say(n): return NUMS[n] if n is not None and n < len(NUMS) else str(n)
nav_lines = {f: line for key, _, _, _, items in navmod.GROUPS for f, _, _, line in items}
# Dashboards: the arrival title, "N dashboards, at a glance", the coda and the nav line count the DASH entries, the
# index holds a tile for each, and each guided read's opening line counts its own steps.
db = re.sub(r"<template.*?</template>", " ", pathlib.Path("dashboards.html").read_text(encoding="utf-8"), flags=re.S)
dash = re.findall(r'<section id="dash-\d+">', db)
dband = re.search(r'<header class="arrival".*?<h1>(.*?)</h1>', db, re.S)
for label, text in [("the arrival title", dband.group(1) if dband else ""),
                    ("\"at a glance\"", (re.search(r"([A-Za-z]+) dashboards, at a glance", db) or [None, ""])[1]),
                    ("the coda", (re.search(r'<p class="coda">(.*?)</p>', db) or [None, ""])[1]),
                    ("the nav line", nav_lines["dashboards.html"])]:
    if first_num(text) != len(dash):
        failures.append(f"dashboards.html: {label} says {say(first_num(text))} dashboards, the page has {say(len(dash))}")
dindex = re.search(r'<section id="index">.*?</section>', db, re.S)
if not dindex or dindex.group(0).count('class="tile entry"') != len(dash):
    failures.append(f"dashboards.html: the index's tiles do not match the {say(len(dash))} dashboards")
for m in re.finditer(r'<ol class="db-steps"[^>]*data-line="([^"]*)"[^>]*>(.*?)</ol>', db, re.S):
    if first_num(m.group(1)) != m.group(2).count("<li"):
        failures.append(f"dashboards.html: \"{m.group(1)}\" but the read has {say(m.group(2).count('<li'))} parts")
# Case Files: the arrival line, "N cases, at a glance" and the nav line count the cases, the index holds a tile for
# each, and each cue between cases links the next case by its id and its title.
cf = re.sub(r"<template.*?</template>", " ", pathlib.Path("casefiles.html").read_text(encoding="utf-8"), flags=re.S)
cases = re.findall(r'<div class="case" id="(case-\d+)">.*?<h3>(.*?)</h3>', cf, re.S)
cline = re.search(r'<p class="arrival-line">(.*?)</p>', cf)
for label, text in [("the arrival line", cline.group(1) if cline else ""),
                    ("\"at a glance\"", (re.search(r"([A-Za-z]+) cases, at a glance", cf) or [None, ""])[1]),
                    ("the nav line", nav_lines["casefiles.html"])]:
    if first_num(text) != len(cases):
        failures.append(f"casefiles.html: {label} says {say(first_num(text))} cases, the page has {say(len(cases))}")
cindex = re.search(r'<section id="index">.*?</section>', cf, re.S)
if not cindex or cindex.group(0).count('class="tile entry"') != len(cases):
    failures.append(f"casefiles.html: the index's tiles do not match the {say(len(cases))} cases")
for m in re.finditer(r'<a class="case-next" href="#(case-\d+)">.*?<span>(.*?)</span></a>', cf, re.S):
    before = [cid for cid, _ in cases if cf.index(f'id="{cid}"') < m.start()]
    nxt = cases[len(before)] if len(before) < len(cases) else None
    want = f"Next: {nxt[0].upper()} · {nxt[1]}" if nxt else None
    if not nxt or m.group(1) != nxt[0] or m.group(2) != want:
        failures.append(f"casefiles.html: the cue \"{m.group(2)}\" should read \"{want}\" and link #{nxt[0] if nxt else '?'}")
# Built: "N depths" counts the steps and the shapes run in order; the tools and skills numbers add up from the steps;
# the assistants line names AI Work's count and adds up; the tracker's record rows match "N cases plus N"; and the
# builds in the tracker's shape are the AI Work entries whose tool server holds their tools (WORK-01 to 04 today).
bt = re.sub(r"<template.*?</template>", " ", pathlib.Path("built.html").read_text(encoding="utf-8"), flags=re.S)
stairs = re.findall(r'<div class="stair">(.*?)</ul>', bt, re.S)
depths = re.search(r"([A-Za-z]+) depths, from prompting", bt)
if not depths or first_num(depths.group(1)) != len(stairs):
    failures.append(f"built.html: the depths heading does not match the {say(len(stairs))} steps")
shapes = [int(n) for n in re.findall(r"Shape (\d+)</span>", bt)]
if shapes != list(range(1, len(stairs) + 1)):
    failures.append(f"built.html: the shapes run {shapes}")
def stat(what):
    m = re.search(r'<div class="n">([\d,]+)</div><div class="what">' + re.escape(what), bt)
    return int(m.group(1).replace(",", "")) if m else None
def item_spans(st): return re.findall(r"<li><b>(.*?)</b><span>(.*?)</span></li>", st)
tool_step = next((st for st in stairs if "A tool server the model calls" in st), "")
tools = sum(NUMS.index(w) for _, sp in item_spans(tool_step) for w in re.findall(r"\b([a-z]+) (?:tools|for the library check)\b", sp) if w in NUMS)
if stat("tools the model calls by itself") != tools:
    failures.append(f"built.html: the tools number is {stat('tools the model calls by itself')}, the tool-server step adds up to {tools}")
skills = 0
for st in stairs:
    if "<h3>A skill" not in st: continue
    for b, _ in item_spans(st):
        k = re.match(r"([A-Za-z]+) working skills", b)
        skills += NUMS.index(k.group(1).lower()) if k else 1
if stat("reusable skills") != skills:
    failures.append(f"built.html: the skills number is {stat('reusable skills')}, the skill steps name {skills}")
am = re.search(r"([A-Z][a-z]+) of the ([a-z]+) on AI Work \([^)]*\), (.*?)\.</div>", bt)
if not am:
    failures.append("built.html: no \"N of the N on AI Work\" line under the assistants number")
else:
    named = len(re.split(r", | and ", am.group(3)))
    if NUMS.index(am.group(2)) != len(works):
        failures.append(f"built.html: the assistants line says the {am.group(2)} on AI Work, AI Work has {NUMS[len(works)]}")
    if stat("assistants tested against answers written first") != NUMS.index(am.group(1).lower()) + named:
        failures.append(f"built.html: the assistants number does not add up from its line ({am.group(1)} plus {named})")
rec = re.search(r'<p class="rec-head"><b>Tested:</b> ([a-z]+) cases plus ([a-z]+) it must decline', bt)
for row in re.findall(r'<span class="marks">(.*?)</span>', bt):
    plain, dec = len(re.findall(r"<i(?: class=\"miss\")?></i>", row)), row.count('class="decline"')
    if not rec or (plain, dec) != (NUMS.index(rec.group(1)), NUMS.index(rec.group(2))):
        failures.append(f"built.html: a record row holds {plain} cases and {dec} decline, the head says otherwise")
servers = [w for w, body in re.findall(r'<section id="(work-\d+)">(.*?)</section>', aw, re.S) if "tool server on my machine holds the" in body]
shape = re.search(r"The tracker and ([a-z]+) more builds in the same shape", bt)
if not shape or NUMS.index(shape.group(1)) != len(servers) - 1:
    failures.append(f"built.html: the tracker's line should say {NUMS[max(len(servers) - 1, 0)]} more builds ({', '.join(servers)} hold tool servers)")
across = re.search(r"Across ([a-z]+) tool servers", bt)
if not across or NUMS.index(across.group(1)) != len(servers):
    failures.append(f"built.html: \"Across N tool servers\" should count {NUMS[len(servers)]}")

# Round 3: the counts stated on Frames, Clarity and Deconstruct agree with what each page and its
# script hold, so a new frame, game, piece, step, case or row can't leave a number behind.
def meta_desc(src): m = re.search(r'<meta name="description" content="([^"]*)"', src); return m.group(1) if m else ""
def band_title(src): m = re.search(r'<header class="arrival".*?<h1>(.*?)</h1>', src, re.S); return m.group(1) if m else ""
def nav_line_of(page): return next((line for _, _, _, _, items in navmod.GROUPS for f, _, _, line in items if f == page), "")
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
def word_num(w):
    """A number written as digits or words up to ninety-nine ("40", "Forty", "twenty-four"); None for any other word."""
    w = w.lower()
    if w.isdigit(): return int(w)
    if w in NUMS: return NUMS.index(w)
    head, _, tail = w.partition("-")
    if head in TENS and (not tail or (tail in NUMS and 0 < NUMS.index(tail) < 10)): return TENS[head] + (NUMS.index(tail) if tail else 0)
    return None
def lead_num(text): n = nums_in(text); return n[0] if n else None
def count_check(page, label, text, want):
    got = lead_num(text)
    if got != want: failures.append(f"{page}: {label} says {say(got) if got is not None else 'no number'}, the page holds {say(want)}")

fr = re.sub(r"<template.*?</template>", " ", pathlib.Path("frames.html").read_text(encoding="utf-8"), flags=re.S)
frt = pathlib.Path("frames.html").read_text(encoding="utf-8")
films = len(re.findall(r'<section id="frame-\d+" class="film">', fr))
intro = re.search(r'<div class="intro">(.*?)</div>', fr, re.S)
coda = re.search(r'<p class="coda">(.*?)</p>', fr, re.S)
for label, text in (("the band's title", band_title(fr)), ("the intro", intro.group(1) if intro else ""), ("the nav line", nav_line_of("frames.html")),
                    ("the meta description", meta_desc(fr)), ("the coda", coda.group(1) if coda else "")):
    count_check("frames.html", label, text, films)
strip = re.search(r'<div class="tiles entries frames">(.*?)</div>\s*\n', fr, re.S)
if not strip or strip.group(1).count('class="tile entry"') != films: failures.append(f"frames.html: the film strip should hold one cell per frame ({films})")
def part_of(fid):
    m = re.search(r'<section id="' + fid + r'" class="film">(.*?)</section>', frt, re.S); return m.group(1) if m else ""
def cell_k(n):
    cells = re.findall(r'<a class="tile entry" href="#frame-0' + str(n) + r'">.*?<div class="k">(.*?)</div>', fr, re.S); return cells[0] if cells else ""
f1, f2, f3, f4 = (part_of(f"frame-0{i}") for i in (1, 2, 3, 4))
board = re.search(r'<ol class="says board">(.*?)</ol>\s*</div>', f1, re.S); board = board.group(1) if board else ""
stages, posts = len(re.findall(r'<li class="say" id="f1-', board)), len(re.findall(r'class="part post"', board))
lab = re.search(r'FRAME-01 · ([A-Za-z]+) stages, ([a-z]+) checkpoints', f1)
if not lab or (NUMS.index(lab.group(1).lower()), NUMS.index(lab.group(2))) != (stages, posts):
    failures.append(f"frames.html: FRAME-01's label should read {say(stages).capitalize()} stages, {say(posts)} checkpoints")
if cell_k(1) != f"{stages} stages · {posts} checkpoints": failures.append(f"frames.html: FRAME-01's cell should read {stages} stages · {posts} checkpoints")
song = len(re.findall(r'class="part seg', f2))
loop = re.search(r'<div class="map loop">(.*?)</ol>', f2, re.S); loop_n = len(re.findall(r'<a class="part"', loop.group(1))) if loop else 0
if cell_k(2) != f"{song} parts, {loop_n} steps": failures.append(f"frames.html: FRAME-02's cell should read {song} parts, {loop_n} steps")
pts = sum(int(x) for x in re.findall(r'<span class="pts">(\d+)</span>', f2))
if pts != 100: failures.append(f"frames.html: the song bar's points add to {pts}, the writing grade is out of 100")
cases = re.search(r'<ul class="cases"[^>]*>(.*?)</ul>', f2, re.S); n_cases = cases.group(1).count("<li") if cases else 0
for m in re.finditer(r"([a-z]+) cases written first", f2):
    if NUMS.index(m.group(1)) != n_cases: failures.append(f"frames.html: \"{m.group(0)}\" but the rehearsal holds {n_cases} cases")
for m in re.finditer(r"quality (\d+), speed (\d+), cost (\d+)", f2):
    if sum(int(x) for x in m.groups()) != 100: failures.append(f"frames.html: the output grade \"{m.group(0)}\" does not add to 100")
roads = re.search(r'<div class="map lanes roads">(.*?)<ol class="says">', f3, re.S); roads = roads.group(1) if roads else ""
stops, gates = len(re.findall(r'<a class="part', roads)), len(re.findall(r'<a class="part gate', roads))
if cell_k(3) != f"{stops} steps, {gates} gates": failures.append(f"frames.html: FRAME-03's cell should read {stops} steps, {gates} gates")
asks = len(re.findall(r'<div class="tile part" data-step', f3))
q4 = re.search(r"answer ([a-z]+) questions", f3)
if not q4 or NUMS.index(q4.group(1)) != asks: failures.append(f"frames.html: the brief asks for N questions, its card holds {asks}")
floors, sources = len(re.findall(r'class="part floor"', f4)), len(re.findall(r'<div class="tile" data-on=', f4))
if cell_k(4) != f"{floors} stages, {sources} sources": failures.append(f"frames.html: FRAME-04's cell should read {floors} stages, {sources} sources")
desk = re.search(r'<ol class="desk-qs">(.*?)</ol>', f1, re.S); desk = desk.group(1) if desk else ""
qs, finals = len(re.findall(r'<li class="desk-q">', desk)), len(re.findall(r'<li class="desk-q final">', desk))
ci = re.search(r"<b>([A-Za-z]+) questions about your stage, then ([a-z]+) about your checkpoint</b>", f1)
if not ci or (NUMS.index(ci.group(1).lower()), NUMS.index(ci.group(2))) != (qs, finals):
    failures.append(f"frames.html: the Check-in's lead should count {say(qs)} questions, then {say(finals)}")
taps = re.search(r'"page": "frames.html".*?"try": "[^"]*?([A-Za-z]+) taps at most', tsrc if tour.exists() else "", re.S)
if taps and NUMS.index(taps.group(1).lower()) != qs + finals: failures.append(f"tour.js: the Check-in stop says {taps.group(1)} taps, the desk asks {qs + finals} questions")

cl = pathlib.Path("clarity.html").read_text(encoding="utf-8"); cj = pathlib.Path("clarity.js").read_text(encoding="utf-8")
games = re.findall(r'<section id="(ex-\d+)">(.*?)</section>', cl, re.S)
for label, text in (("the band's title", band_title(cl)), ("the nav line", nav_line_of("clarity.html")), ("the meta description", meta_desc(cl))):
    count_check("clarity.html", label, text, len(games))
cards = re.findall(r'<a class="tile entry" href="#(ex-\d+)">.*?<div class="k">(\d+) (\w+)</div>', cl, re.S)
if [c[0] for c in cards] != [g[0] for g in games]: failures.append("clarity.html: the game cards should be one per game, in order")
def arr(name):
    m = re.search(r"var " + name + r" = \[(.*?)\n  \];", cj, re.S); return m.group(1) if m else ""
lists = {"ex-01": len(re.findall(r'\bfrom: "', arr("REQUESTS"))), "ex-02": len(re.findall(r'\{ text: "', arr("CASES"))),
         "ex-03": len(re.findall(r'\{ text: "', arr("CASES_03"))), "ex-04": len(re.findall(r'\{ text: "', arr("CASES_04")))}
for gid, n, unit in cards:
    if int(n) != lists.get(gid): failures.append(f"clarity.html: {gid}'s card says {n} {unit}, clarity.js holds {lists.get(gid)}")
for gid, body in games:
    rules = len(re.findall(r'<div class="tile"><span class="badge">', body))
    for m in re.finditer(r"\b([a-z]+) (requests|moments|containers|moves|tiers)\b", re.sub(r"<[^>]+>", " ", body).lower()):
        if m.group(1) not in NUMS: continue
        want = rules if m.group(2) in ("containers", "moves", "tiers") else lists[gid]
        if NUMS.index(m.group(1)) != want: failures.append(f"clarity.html: {gid} says \"{m.group(0)}\", the game holds {want}")

dc = pathlib.Path("deconstruct.html").read_text(encoding="utf-8")
pieces = re.findall(r'<section id="(deconstruct-\d+)" class="dx-film">(.*?)</section>', dc, re.S)
for label, text in (("the band's title", band_title(dc)), ("the nav line", nav_line_of("deconstruct.html")), ("the meta description", meta_desc(dc))):
    count_check("deconstruct.html", label, text, len(pieces))
dcards = re.findall(r'<a class="tile entry" href="#(deconstruct-\d+)">.*?<div class="k">(\d+) questions</div>', dc, re.S)
if [c[0] for c in dcards] != [p[0] for p in pieces]: failures.append("deconstruct.html: the piece cards should be one per piece, in order")
for pid, n in dcards:
    k = pid[-2:]
    m = re.search(r"/\*PIECE:" + k + r"\*/(.*?)/\*/PIECE:" + k + r"\*/", dsrc if dj.exists() else "", re.S)
    if not m: failures.append(f"deconstruct.js: no PIECE:{k} block"); continue
    d = json.loads(m.group(1))
    if int(n) != len(d["guide"]["steps"]): failures.append(f"deconstruct.html: {pid}'s card says {n} questions, its guide holds {len(d['guide']['steps'])}")
    settings = 1
    for layer in d["layers"]:
        if "options" in layer: settings *= len(layer["options"])
    rows = len(d.get("rows", []))
    after = next((b for i, b in pieces if i == pid), "")
    after = re.search(r'<p class="dx-after">(.*?)</p>', after, re.S); after = after.group(1) if after else ""
    for text in (after, d["guide"]["free"]["q"]):
        m2 = re.search(r"([A-Za-z]+) settings", text)
        if m2 and NUMS.index(m2.group(1).lower()) != settings: failures.append(f"{pid}: \"{m2.group(0)}\" but its choices make {say(settings)}")
    if rows:
        for text in [d["guide"]["open"]["line"]] + [l.get("what", "") for l in d["layers"]] + [d["words"].get("tray", ""), d["words"].get("table", "")]:
            for m2 in re.finditer(r"\b(\d+|[A-Za-z]+(?:-[a-z]+)?) (contacts|flights)\b", text):
                v = word_num(m2.group(1))
                if v is not None and v != rows: failures.append(f"{pid}: \"{m2.group(0)}\" but the piece holds {rows} rows")

# the horizon between skies and the slow dissolve: a shelf's last page in the reading order carries the
# next sky on its ending and no other page does; every night page loads sky.js in its head
for page in PAGES:
    src = pathlib.Path(page).read_text(encoding="utf-8") if pathlib.Path(page).exists() else ""
    if not re.search(r'<link rel="stylesheet" href="night\.css', src): continue
    head = src.split("</head>", 1)[0]
    if '<script src="sky.js' not in head: failures.append(f"{page}: a night page without sky.js in its head")
    got = re.search(r'<nav class="next-seam"(?: data-next-sky="(\w+)")?', src)
    want = navmod.next_sky(page)
    if got and got.group(1) != want: failures.append(f"{page}: its ending's next sky is {got.group(1) or 'none'}, it should be {want or 'none'}: run scripts/nav.py")

# every link into the game (Tayori Terminal, launch) reads its address exactly, with the closing slash and no tag or query
TT_URL = "https://tayoriterminal.com/"
for page in PAGES:
    for href in re.findall(r'href="([^"]*tayori-?terminal\.(?!html)[^"]*)"', pathlib.Path(page).read_text(encoding="utf-8") if pathlib.Path(page).exists() else "", re.I):
        if href != TT_URL: failures.append(f"{page}: a link into the game reads \"{href}\"; it should read {TT_URL} exactly")
home = pathlib.Path("index.html").read_text(encoding="utf-8")
for anchor in ["main", "threads", "works", "terminal", "tours"] + ["thread-" + t for t in sorted(THREADS)]:
    if f'id="{anchor}"' not in home: failures.append(f"index.html: no #{anchor} (the knots, the skip link or the start pills rely on it)")
if '<script src="home.js' not in home: failures.append("index.html: home.js is not loaded")
# the terminal (Tayori Terminal, round 2): after the works and before the tours, its call straight to the terminal's own
# address in a new tab (the same address as the page's call), its quiet link to the page, and its still lazy on disk
at = {a: home.find(f'<section id="{a}"') for a in ("works", "terminal", "tours")}
if not (0 <= at["works"] < at["terminal"] < at["tours"]): failures.append("index.html: the terminal block should sit after #works and before #tours")
tblock = re.search(r'<section id="terminal" class="home-sec tt-home">(.*?)</section>', home, re.S)
tblock = tblock.group(1) if tblock else ""
hgo = re.findall(r'<a class="tt-go" href="([^"]+)" target="_blank" rel="noopener">', tblock)
pgo = re.findall(r'<a class="tt-go" href="([^"]+)" target="_blank" rel="noopener">', pathlib.Path("tayori-terminal.html").read_text(encoding="utf-8"))
if hgo != [TT_URL]: failures.append(f"index.html: the terminal block's call should open {TT_URL} in a new tab (target _blank, rel noopener)")
if hgo != pgo: failures.append("index.html: the terminal block's call and the page's call should point at the same address")
TT_LINE = "A calm airport where you fly a paper plane and get to know AI. <b>Ten gates, one idea at each.</b>"
if re.findall(r'<p class="lead">(.*?)</p>', tblock, re.S) != [TT_LINE]: failures.append(f"index.html: the terminal block's line should read, word for word: {TT_LINE}")
quiet = re.findall(r'<a class="quiet" href="([^"]+)">(.*?)</a>', tblock)
if quiet != [("tayori-terminal.html", "Take a quick look first")]: failures.append("index.html: the terminal block's quiet link should read \"Take a quick look first\" and point at tayori-terminal.html")
for img in re.findall(r"<img [^>]*>", tblock) or ["<img>"]:
    f = (re.search(r'src="([^"]+)"', img) or [None, ""])[1]
    if not pathlib.Path(f).is_file() or not all(re.search(r"\s" + a + r'="[^"]+"', img) for a in ("width", "height", "alt")) or 'loading="lazy"' not in img or 'decoding="async"' not in img:
        failures.append(f"index.html: the terminal block's still {f or '(none)'} should be on disk, with its width, height and alt, lazy and decoded async")
for f in ["night.css", "night.js", "home.js", "sky.js", "clarity.js", "frames.js", "operator.js", "tayori.js", "routes.js"]:
    t = pathlib.Path(f).read_text(encoding="utf-8") if pathlib.Path(f).exists() else ""
    if not t: failures.append(f"{f}: missing"); continue
    for ch, name in BANNED_CHARS.items():
        if ch in t: failures.append(f"{f}: {t.count(ch)} {name}(s)")
    if f.endswith(".js"):
        strings = " ".join(re.findall(r'"([^"\n]*)"', t))
        for w in BANNED_WORDS + [r"\bwar\b", r"\bthings?\b"]:
            if re.search(w, strings, flags=re.I): failures.append(f"{f}: banned word '{w}' in its words")

# Round 4: Models, Operator and Knowledge keep their counts, the home threads keep their quotes word for
# word, and every link inside the site that carries a # lands on an id that exists.
import html as htmlmod
def plain(t):
    t = re.sub(r"</?(?:b|i|em|strong|a|span)\b[^>]*>", "", re.sub(r"<svg.*?</svg>", " ", t, flags=re.S))   # inline tags leave no gap, so "word</b>," stays "word,"
    return " ".join(htmlmod.unescape(re.sub(r"<[^>]+>", " ", t)).split())
def read(f): return pathlib.Path(f).read_text(encoding="utf-8") if pathlib.Path(f).exists() else ""
def nums_in(t): return [NUMS.index(w.lower()) for w in re.findall(r"[A-Za-z]+", t) if w.lower() in NUMS]
def nav_line(f): return next(d for _, _, _, _, items in navmod.GROUPS for href, _, _, d in items if href == f)
def desc_of(src): return htmlmod.unescape(re.search(r'<meta name="description" content="([^"]*)"', src).group(1))
def squash(t): return re.sub(r"[^a-z]", "", re.sub(r"^the ", "", t.strip().lower()))

# Models: "five" in the band, the nav line and the intro is the cards; the strip and the meta description name them in order
mo = read("models.html")
m_cards = re.findall(r'<div class="model[^"]*"[^>]*>.*?<h3>(.*?)</h3>', mo, re.S)
m_h1 = plain(re.search(r"<h1>(.*?)</h1>", mo, re.S).group(1))
m_intro = plain(re.search(r'<div class="intro">(.*?)</div>', mo, re.S).group(1))
for where, text in [("its title", m_h1), ("its nav line", nav_line("models.html")), ("its intro", m_intro)]:
    for n in nums_in(text):
        if n not in (1, len(m_cards)): failures.append(f"models.html: {where} says {NUMS[n]}, the page holds {len(m_cards)} models")
if "fifth" in m_intro and len(m_cards) != 5: failures.append(f"models.html: its intro says \"the fifth\", the page holds {len(m_cards)} models")
m_strip = [plain(b) for b in re.findall(r"<b>(.*?)</b>", re.search(r'<div class="spine">(.*?)</div>\s*</div>', mo, re.S).group(1))]
if len(m_strip) != len(m_cards) or any(not squash(plain(c)).startswith(squash(n)) for n, c in zip(m_strip, m_cards)):
    failures.append(f"models.html: the strip names {m_strip}; the cards are {[plain(c) for c in m_cards]}")
m_meta = [x for x in re.split(r",\s*(?:and\s+)?", desc_of(mo).split(":", 1)[1].strip(" .")) if x]
if len(m_meta) != len(m_cards) or any(not squash(plain(c)).startswith(squash(n)) for n, c in zip(m_meta, m_cards)):
    failures.append(f"models.html: its description names {m_meta}; the cards are {[plain(c) for c in m_cards]}")

# The home threads: each quote is on its source page word for word, and the person a spool names is the card's author
home_js = read("home.js")
spools = dict(re.findall(r'data-t="(\w+)"[^>]*>.*?<span class="sp-src">(.*?)</span>', read("index.html"), re.S))
quotes = re.findall(r'(\w+): \{ q: "(.*?)", s: \'(.*?)\' \}', home_js)
if {k for k, _, _ in quotes} != THREADS: failures.append(f"home.js: the threads' quotes are {[k for k, _, _ in quotes]}, the threads are {sorted(THREADS)}")
for key, q, s_ in quotes:
    href = re.search(r'href="([\w-]+\.html)(?:#([\w-]+))?"', s_)
    if not href: failures.append(f"home.js: the {key} quote names no source page"); continue
    tgt = read(href.group(1)); q = plain(q)
    card = re.search(r'<div class="model[^"]*" id="' + re.escape(href.group(2)) + r'">(.*?)\n    </div>', tgt, re.S) if href.group(2) else None
    where = plain(card.group(1)) if card else plain(tgt)
    if q not in where: failures.append(f"home.js: the {key} quote \"{q}\" is not word for word on {href.group(0)[6:-1]}")
    who = re.fullmatch(r"From ([A-Z][\w.]+(?: [A-Z][\w.]+)+)", spools.get(key, ""))
    if who and card:
        src_line = " ".join(re.findall(r"<b>(.*?)</b>", (re.search(r'<p class="src">(.*?)</p>', card.group(1), re.S) or [""] * 2)[1]))   # the people the card is from, in bold
        names = who.group(1).split()
        if names[0] not in src_line or names[-1] not in src_line: failures.append(f"index.html: the {key} spool says \"{spools[key]}\", its card says \"{src_line}\"")

# Operator: three assessments, the top five and the top three, and each bar's width is its number
op = read("operator.html")
o_secs = re.findall(r'<section id="(\w+)">', op)
o_assess = [x for x in o_secs if x != "interlock"]
o_intro = plain(re.search(r'<div class="intro">(.*?)</div>', op, re.S).group(1))
for where, text in [("its band", plain(re.search(r'<p class="arrival-line">(.*?)</p>', op, re.S).group(1))), ("its nav line", nav_line("operator.html")), ("its intro", o_intro)]:
    m = re.search(r"(\w+) assessments", text, re.I)
    if m and m.group(1).lower() in NUMS and NUMS.index(m.group(1).lower()) != len(o_assess):
        failures.append(f"operator.html: {where} says \"{m.group(0)}\", the page holds {len(o_assess)}")
o_strengths = re.findall(r'<div class="strength"(?: id="[\w-]+")?><span class="rank">#(\d+)</span><div><h3>(.*?)</h3>', op)
o_roles = re.findall(r'<div class="b-card"(?: id="[\w-]+")?><span class="b-rank">Role (\d+)</span><h3>(.*?)</h3>', op)
for label, got in [("strengths", o_strengths), ("Belbin roles", o_roles)]:
    if [int(n) for n, _ in got] != list(range(1, len(got) + 1)): failures.append(f"operator.html: the {label} are ranked {[n for n, _ in got]}")
for m in re.finditer(r"<h2>.*?top (\d+)</h2>", op):
    want = len(o_strengths) if "Clifton" in m.group(0) else len(o_roles)
    if int(m.group(1)) != want: failures.append(f"operator.html: a heading says top {m.group(1)}, the section holds {want}")
tell = re.search(r"two themes that generate, two that filter, one that fuels|the order tells a story: ([^.]*)\.", plain(op))
if tell and sum(nums_in(tell.group(0))) != len(o_strengths): failures.append(f"operator.html: \"{tell.group(0)}\" does not add up to {len(o_strengths)} strengths")
d = re.search(r"top (\d+) \(([^)]*)\)", desc_of(op))
if d and (int(d.group(1)) != len(o_strengths) or [x.strip() for x in d.group(2).split(",")] != [h for _, h in o_strengths]):
    failures.append(f"operator.html: its description lists {d.group(2)}; the page ranks {[h for _, h in o_strengths]}")
o_traits = re.findall(r'<div class="trait-head"><span>(\w+)</span><span class="pct" data-to="(\d+)">(\d+)%</span></div>\s*<div class="bar"><svg aria-hidden="true"><rect class="fill" width="(\d+)%"', op)
if len(o_traits) != op.count('<div class="trait">'): failures.append("operator.html: a trait's bar is not in the expected shape (name, data-to, the number, the rect's width)")
for name, to, shown, width in o_traits:
    if not to == shown == width: failures.append(f"operator.html: {name} counts to {to}, shows {shown}% and its bar is {width}% wide")
o_by = {name.lower(): to for name, to, _, _ in o_traits}
o_lead = plain(re.search(r'</div>\s*<p class="lead">(The clearest trait.*?)</p>', op, re.S).group(1)) if "The clearest trait" in op else ""
for m in re.finditer(r"(\w+) at (\d+)%", o_lead):
    if o_by.get(m.group(1).lower()) != m.group(2): failures.append(f"operator.html: \"{m.group(0)}\" but its bar says {o_by.get(m.group(1).lower())}")
for m in re.finditer(r"(\d+)% (introver|intuiti|feeling|judging|assertive)", o_lead, re.I):
    bar = next((to for name, to in o_by.items() if name.startswith(m.group(2).lower()[:6])), None)
    if bar != m.group(1): failures.append(f"operator.html: \"{m.group(0)}\" but its bar says {bar}")

# Knowledge: one spine per idea, in page order, each named as its card; each group holds its section's cards; one Next slot
kn = read("knowledge.html")
k_shelf = re.search(r'<svg class="diagram shelf has-tips".*?</svg>', kn, re.S).group(0)
k_books = re.findall(r'<a href="#([\w-]+)" data-tip="([^"]*)"[^>]*>.*?<rect class="spine[^"]*" x="([\d.]+)" y="[\d.]+" width="([\d.]+)"', k_shelf, re.S)
k_cards = re.findall(r'<div class="model[^"]*" id="([\w-]+)">.*?<h3>(.*?)</h3>', kn, re.S)
if [b[0] for b in k_books] != [c[0] for c in k_cards]:
    failures.append(f"knowledge.html: the shelf holds {[b[0] for b in k_books]}; the cards, in order, are {[c[0] for c in k_cards]}")
titles = {i: plain(h) for i, h in k_cards}
for i, tip, _, _ in k_books:
    if i in titles and htmlmod.unescape(tip) != titles[i]: failures.append(f"knowledge.html: the book for #{i} is named \"{tip}\", its card \"{titles[i]}\"")
k_secs = [(sid, len(re.findall(r'<div class="model[ "]', body))) for sid, body in re.findall(r'<section id="(\w+)">(.*?)</section>', kn, re.S)]
k_labels = [t.lower() for t in re.findall(r'<text class="k-text m d-fade"[^>]*>(\w+)</text>', k_shelf)]
if k_labels != [sid for sid, _ in k_secs]: failures.append(f"knowledge.html: the shelf's groups are {k_labels}; the sections are {[sid for sid, _ in k_secs]}")
groups, run = [], 1
for a, b in zip(k_books, k_books[1:]):
    if float(b[2]) - (float(a[2]) + float(a[3])) > 25: groups.append(run); run = 1   # a gap wider than a leaning book leaves is a new group
    else: run += 1
groups.append(run)
if groups != [n for _, n in k_secs]: failures.append(f"knowledge.html: the shelf's groups hold {groups} books; the sections hold {[n for _, n in k_secs]} ideas")
k_slot = re.findall(r'<rect class="k-gold k-dash[^"]*" x="([\d.]+)"', k_shelf)
if len(k_slot) != 1 or len(re.findall(r">Next</text>", k_shelf)) != 1 or (k_books and float(k_slot[0]) < float(k_books[-1][2])):
    failures.append("knowledge.html: the shelf must end in exactly one empty slot marked Next")
k_src = " ".join(plain(x) for x in re.findall(r'<p class="src">(.*?)</p>', kn, re.S))
named = re.search(r"from ((?:[A-Z][\w.]+(?: [A-Z][\w.]+)*(?:,? (?:and|to) )?)+)", desc_of(kn))
for who in (re.split(r",? (?:and|to) ", named.group(1)) if named else []):
    if who and who.split()[-1] not in k_src: failures.append(f"knowledge.html: its description names {who}, no card is from them")

# Operator's ring: each small card beside a name says what the page's own card for that name says, word
# for word, and leads to it; and the ring's names and step words are the interlock rows', step by step.
o_tpl = re.search(r"<template data-defs>(.*?)</template>", op, re.S)
o_ring = re.search(r'<svg class="diagram constellation".*?</svg>', op, re.S)
if not o_tpl or not o_ring: failures.append("operator.html: the ring or its small cards (template data-defs) are missing")
else:
    o_defs = re.findall(r'<div data-def="(\w+)" data-src="([^"]*)" data-go="#([\w-]+)"><b>(.*?)</b>(.*?)</div>', o_tpl.group(1), re.S)
    def card_words(key):
        m = re.search(r'<div class="strength" id="' + key + r'"><span class="rank">#(\d+)</span><div><h3>(.*?)</h3><p>(.*?)</p>', op)
        if m: return "CliftonStrengths #" + m.group(1), m.group(2), plain(m.group(3)), True
        m = re.search(r'<div class="b-card" id="' + key + r'"><span class="b-rank">Role (\d+)</span><h3>(.*?)</h3><p>(.*?)</p>', op)
        if m: return "Belbin, role " + m.group(1), m.group(2), plain(m.group(3)), True
        m = re.search(r'<section id="' + key + r'">(.*?)</section>', op, re.S)
        return ("16Personalities", "INFJ-A", plain(m.group(1)), False) if m else None
    for key, src_, go, name, body in o_defs:
        if go not in re.findall(r'\sid="([\w-]+)"', op): failures.append(f"operator.html: the small card for {name} leads to #{go}, which is not on the page"); continue
        page_card = card_words(go)
        if not page_card: failures.append(f"operator.html: the small card for {name} leads to #{go}, which is no card or section"); continue
        want_src, want_name, want_words, whole = page_card
        said = [plain(re.sub(r'<p class="prac"><span>In practice</span>', "<p>In practice:", x)) for x in re.findall(r"<p[^>]*>.*?</p>", body, re.S)]
        if src_ != want_src: failures.append(f"operator.html: the small card for {name} is marked \"{src_}\", its card is {want_src}")
        if whole and (name != plain(want_name) or " ".join(said) != want_words):
            failures.append(f"operator.html: the small card for {name} says \"{' '.join(said)}\"; its card says \"{want_words}\"")
        if not whole and any(x not in want_words for x in said):
            failures.append(f"operator.html: the small card for {name} carries a line that is not in #{go}: {[x for x in said if x not in want_words]}")
    ring = o_ring.group(0)
    ring_names = {k: plain(v) for k, v in re.findall(r'<text class="(?:star|core)-label[^"]*" data-def="(\w+)"[^>]*>(.*?)</text>', ring)}   # a name may sit on two lines (tspan)
    if set(ring_names) != {k for k, *_ in o_defs} or any(ring_names.get(k) != plain(n) for k, _, _, n, _ in o_defs):
        failures.append(f"operator.html: the ring's names are {sorted(ring_names.values())}; its small cards are {sorted(plain(n) for _, _, _, n, _ in o_defs)}")
    o_rows = re.findall(r'<div class="link-row" data-step="(\w+)"><span class="stage">(.*?)</span><span class="desc">(.*?)</span></div>', op)
    ring_steps = re.findall(r'<text class="stage[^"]*" data-step="(\w+)"[^>]*>(.*?)</text>', ring)
    if ring_steps != [(k, w) for k, w, _ in o_rows]: failures.append(f"operator.html: the ring's steps are {ring_steps}; the interlock rows are {[(k, w) for k, w, _ in o_rows]}")
    if re.findall(r'<path class="thread[^"]*"[^>]*data-step="(\w+)"', ring) != [k for k, _, _ in o_rows]: failures.append("operator.html: the ring needs one arc for each interlock row, in order")
    by_step = {}
    for key, st in re.findall(r'<text class="star-label[^"]*" data-def="(\w+)" data-step="(\w+)"', ring): by_step.setdefault(st, []).append(ring_names[key])
    for k, w, desc in o_rows:
        named = re.findall(r"<b>(.*?)</b>", desc)
        if named != by_step.get(k, []): failures.append(f"operator.html: the {w} row names {named}; the ring puts {by_step.get(k, [])} on that step")
    if any(len(set(re.findall(r'data-def="' + k + r'"[^>]*data-step="(\w+)"', ring))) > 1 for k in ring_names): failures.append("operator.html: a name on the ring sits on two steps")

# Round 5: the pages that hang from AI Work. Each names the entry it hangs from, the same way in its
# kicker, its link pills, its ending and AI Work's own link to it; its counts are read from what the scripts wrote;
# an output page names its run once and its model once; and wherever the site counts the scorecard's models, the
# number is the model columns of the scorecard's table.
aw_all = read("aiwork.html")
def section(src, sid):
    m = re.search(r'<section id="' + sid + r'"[^>]*>.*?</section>', src, re.S)
    return m.group(0) if m else ""
def count_word(text, pattern):
    m = re.search(pattern, plain(text), re.I)
    return NUMS.index(m.group(1).lower()) if m and m.group(1).lower() in NUMS else None
for page, entry in navmod.ENTRY.items():
    src = read(page)
    if "night.css" not in src: continue
    kick = plain((re.search(r'<p class="kicker">(.*?)</p>', src, re.S) or [None, ""])[1])
    want = "Scorecard" if page == "scorecard.html" else entry.upper()
    if kick != f"Craft · AI Work · {want}":
        failures.append(f"{page}: its kicker reads \"{kick}\", not \"Craft · AI Work · {want}\"")
    intro = (re.search(r'<div class="intro">.*?</div>\s*</div>', src, re.S) or re.search(r'<div class="intro">.*?</div>', src, re.S))
    if not intro or f'href="aiwork.html#{entry}"' not in intro.group(0):
        failures.append(f"{page}: no link under its band to aiwork.html#{entry}, the entry it hangs from")
    back = "output-01.html" if page == "output-01-board.html" else "aiwork.html"
    holder = read(back) if back != "aiwork.html" else section(aw_all, entry)
    if f'href="{page}"' not in holder:
        failures.append(f"{page}: {back}{'' if back != 'aiwork.html' else '#' + entry} carries no link to it")
    if page != "scorecard.html":
        vis = words_of(src)
        runs = src.count('class="out-run"')
        if runs != 1: failures.append(f"{page}: the run line appears {runs} times, not once")
        named = re.findall(r"claude-[a-z0-9-]+", vis)
        if len(named) != 1: failures.append(f"{page}: the model is named {len(named)} times ({', '.join(named)}); the run line names it once")
def said(page, src, what, pattern, have):
    n = count_word(src, pattern)
    if n != have: failures.append(f"{page}: {what} says {NUMS[n] if n is not None else 'no number'}, the page shows {have}")
o6 = read("output-06.html"); stops = section(o6, "stops").count('class="step"')
desc = lambda src: (re.search(r'name="description" content="([^"]*)"', src) or [None, ""])[1]
said("output-06.html", (re.search(r'<div class="intro">.*?</div>', o6, re.S) or [""])[0], "the intro", r"the (\w+) stops", stops)
said("output-06.html", section(o6, "stops"), "the heading", r"The (\w+) stops", stops)
said("output-06.html", desc(o6), "the description", r"the (\w+) stops", stops)
o2 = read("output-02.html"); sheets = o2.count('class="panel side sheet"')
said("output-02.html", (re.search(r'<div class="intro">.*?</div>', o2, re.S) or [""])[0], "the intro", r"(\w+) of them sit as they arrived", sheets)
said("output-02.html", section(o2, "pair"), "the heading", r"(\w+) files as they arrived", sheets)
o3 = read("output-03.html"); refused = len(re.findall(r'class="ans panel refused', o3))
said("output-03.html", (re.search(r'<div class="intro">.*?</div>', o3, re.S) or [""])[0], "the intro", r"Then (\w+) question the system refused", refused)
said("output-03.html", desc(o3), "the description", r"and (\w+) refusal", refused)
sc_page = read("scorecard.html")
sc_builds = (re.search(r'<section id="numbers">.*?<div class="n">(\d+)</div>', sc_page, re.S) or [None, "-1"])[1]
said("scorecard.html", (re.search(r"<h1>(.*?)</h1>", sc_page, re.S) or [None, ""])[1], "the title", r"(\w+) AI builds", int(sc_builds))
said("scorecard.html", desc(sc_page), "the description", r"(\w+) AI builds", int(sc_builds))
# the scorecard's models: counted from its table's columns, never typed
cols = (re.search(r'<table class="costs">\s*<thead><tr>(.*?)</tr>', sc_page, re.S) or [None, ""])[1].count("<th ") - 1
tile05 = (re.search(r'<a class="tile entry" href="#work-05">.*?</a>', aw_all, re.S) or [""])[0]
about_sc = {"scorecard.html": desc(sc_page) + " " + words_of(re.sub(r'<nav class="top".*?</nav>', " ", sc_page, flags=re.S)),   # the menu's own lines are not about the scorecard
            "aiwork.html": " ".join([section(aw_all, "work-05"), tile05] + re.findall(r"<p class=\"lead\">Tests of the builds above.*?</p>", aw_all) + re.findall(r"<li><b>Sweep\.</b>.*?</li>", aw_all)),
            "built.html": " ".join(re.findall(r"<li><b>Scorecard</b>.*?</li>", read("built.html")))}
for f, text in about_sc.items():
    text = plain(text)
    if cols < 1: failures.append("scorecard.html: no model columns found in the builds table"); break
    if re.search(r"\bevery model\b(?! call)", text):
        failures.append(f"{f}: \"every model\" said of the scorecard; its table holds {NUMS[cols]} models")
    for m in re.finditer(r"\b(" + "|".join(NUMS) + r"|both) models\b", text, re.I):
        n = 2 if m.group(1).lower() == "both" else NUMS.index(m.group(1).lower())
        if n != cols: failures.append(f"{f}: \"{m.group(0)}\" said of the scorecard; its table holds {NUMS[cols]} model columns")
if not any(re.search(r"\b" + NUMS[cols] + r" models\b", plain(t), re.I) for t in about_sc.values()) and cols > 0:
    failures.append("no line names the scorecard's models by their number: the check has nothing to hold")

# Chapters' timeline: every dot has its tap target, written by scripts/taps.py from the dots themselves
r = subprocess.run([sys.executable, "scripts/taps.py", "--check"], capture_output=True, text=True)
if r.returncode: failures += [f"{line}: run scripts/taps.py" for line in (r.stdout + r.stderr).strip().splitlines()]

# Routes: the page against its data. A stop its file holds back fails here, on the page or in any route file that
# routes.json lists; --draft turns that one failure into a printed count. Every check below runs over each route.
DRAFT = "--draft" in sys.argv
r = subprocess.run([sys.executable, "scripts/routes.py", "--check"] + (["--draft"] if DRAFT else []), capture_output=True, text=True)
for line in (r.stdout + r.stderr).strip().splitlines():
    if line.startswith("note:"): print(line)
    else: failures.append(line)
if r.returncode and not (r.stdout + r.stderr).strip(): failures.append("scripts/routes.py --check failed without a word")
rt = read("routes.html"); rt_routes = re.findall(r'<section class="rt-route" id="([\w-]+)" data-name="([^"]+)" data-functions="[^"]*">(.*?)(?=<section class="rt-route"|<!--/ROUTES-->)', rt, re.S)
if not rt_routes: failures.append("routes.html: no route on the page")
for rid, rname, body in rt_routes:   # each route's own line counts its own stops
    m = re.search(r'<template>.*?<p class="arrival-line">(\d+) terms', body, re.S)
    if not m or int(m.group(1)) != body.count('<article class="rt-entry"'): failures.append(f"routes.html: {rname}'s line counts {m.group(1) if m else 'no'} terms, the route holds {body.count('<article class=')}")
    shown = [re.sub(r"<[^>]+>", "", t) for t in re.findall(r"<template>(.*?)</template>", body, re.S)] + re.findall(r'data-(?:label|fn|lines)="([^"]*)"', body)   # its title, line and the names the drawing shows, which words_of does not read
    for w in re.findall(r"\b(?:war|things?)\b", " | ".join(shown), re.I): failures.append(f"routes.html: '{w}' in the names or the title of {rname}")
# the view by function: its title, line and groups count and name what the page holds, in the site's own words
bw = re.search(r'<template class="rt-by-words" data-name="([^"]+)" data-note="([^"]+)">(.*?)</template>', rt, re.S)
if not bw: failures.append("routes.html: the words of the view by function are missing (python3 scripts/routes.py)")
else:
    said_by = html.unescape(" | ".join([bw.group(1), bw.group(2), re.sub(r"<[^>]+>", " ", bw.group(3))]))
    for w in re.findall(r"\b(?:war|things?)\b", said_by, re.I): failures.append(f"routes.html: '{w}' in the view by function")
    if f"{rt.count('<article class=' + chr(34) + 'rt-entry')} terms from" not in said_by: failures.append("routes.html: the view by function does not count the page's terms")
    for gid in re.findall(r'data-group="([^"]+)"', bw.group(3)):
        if not re.search(rf'data-groups="[^"]*\b{gid}\b', rt): failures.append(f"routes.html: no stop sits in the group {gid}")
# the two files the routes share: each build is named as its entry on AI Work names itself, and the words are the site's own.
# In the groups "marketing" stands only as that route's id and in its own entries, which must be its functions.
gp, bl = (json.loads(pathlib.Path(f"scripts/routes/{n}.json").read_text(encoding="utf-8")) for n in ("function-groups", "built-links"))
ai = read("aiwork.html")
for sid, b in bl["links"].items():
    own = re.search(rf'<section id="{re.escape(b["url"].split("#")[-1])}">.*?<span class="sys-id">([^<]+)</span>', ai, re.S)
    if not b["url"].startswith("aiwork.html#") or not own or html.unescape(own.group(1)) != f"{b['code']} / {b['name']}":
        failures.append(f"built-links.json #{sid}: {b['code']} / {b['name']} at {b['url']}, where AI Work says {own.group(1) if own else 'nothing'}")
mk = json.loads(pathlib.Path("scripts/routes/marketing.json").read_text(encoding="utf-8"))["functions"]
said = [("built-links.json", bl["label"])] + [("built-links.json", b["name"]) for b in bl["links"].values()] + [("function-groups.json", w) for g in gp["groups"] for w in [g["name"], g["id"]] + [f for r, fs in g["functions"].items() for f in fs if not (r == "marketing" and f in mk)]]
for name, w in said:
    for bad in [x for x in BANNED_WORDS if re.search(x, w, re.I)] + [n for ch, n in BANNED_CHARS.items() if ch in w] + re.findall(r"\b(?:war|things?)\b", w, re.I): failures.append(f"scripts/routes/{name}: '{bad}' in \"{w}\"")
rt_n = "zero one two three four five six seven eight nine ten".split()[len(rt_routes)] if len(rt_routes) < 11 else str(len(rt_routes))
if not re.search(rf"\b{rt_n} routes?\b", desc_of(rt), re.I): failures.append(f"routes.html: its description does not count its routes ({rt_n})")
for _, rname, _ in rt_routes:   # it counts the routes and names none, so a new route changes one word
    if re.search(rf"\b{re.escape(rname)}\b", desc_of(rt), re.I): failures.append(f"routes.html: its description names {rname}; it counts the routes and names none")
if not 100 <= len(desc_of(rt)) <= 160: failures.append(f"routes.html: its description is {len(desc_of(rt))} characters, outside 100 to 160")
for m in re.finditer(r'<a href="https?://[^"]*"([^>]*)>', "".join(b for _, _, b in rt_routes)):
    if m.group(1) != ' target="_blank" rel="noopener"': failures.append(f"routes.html: a source that does not open in a new tab: {m.group(0)[:90]}")
if re.search("takaful", words_of(rt), re.I): failures.append("routes.html: 'takaful' in the page's words; it may stand only inside an address")
if 'content="https://mjazzly.github.io/preview-routes.png"' not in rt or not pathlib.Path("preview-routes.png").is_file(): failures.append("routes.html: its og:image should be preview-routes.png, on disk (python3 scripts/preview.py routes)")
if re.findall(r'<link rel="stylesheet" href="([\w.-]+\.css)', rt) != ["style.css", "motion.css", "night.css", "routes.css"] or re.findall(r'<script src="([\w.-]+\.js)', rt)[-3:] != ["site.js", "night.js", "routes.js"]:
    failures.append("routes.html: its files should be routes.css after night.css, and routes.js after site.js and night.js")

# What a browser's own bar shows: each night page's theme colour is its sky's ground, so the bar round
# the page is the page's colour (home and Craft the night, Compass early morning, Bookshelf morning light).
GROUND = {None: "#0F2436", "craft": "#0F2436", "compass": "#DCE8F1", "bookshelf": "#F4F7FA", "dusk": "#0F2436"}
for page in PAGES:
    src = read(page)
    if "night.css" not in src: continue
    sky = (re.search(r'<html[^>]*\sdata-sky="([^"]*)"', src) or [None, None])[1]
    theme = (re.search(r'<meta name="theme-color" content="([^"]*)"', src) or [None, None])[1]
    if theme != GROUND.get(sky): failures.append(f"{page}: its theme colour is {theme}, its sky's ground is {GROUND.get(sky)}")

# Every link inside the site that carries a # lands on an id that exists (the pages, and the strings of home.js)
IDS = {f: set(re.findall(r'\sid="([^"]+)"', read(f))) for f in PAGES}
for f in PAGES + ["home.js"]:
    src = read(f)
    for m in re.finditer(r'href=\\?"([\w-]+\.html)?#([\w-]+)\\?"', src):
        tgt = m.group(1) or (f if f.endswith(".html") else None)
        if tgt in IDS and m.group(2) not in IDS[tgt]: failures.append(f"{f}: a link to {tgt}#{m.group(2)} lands on no id")

# Tayori Terminal: the one place of its own. Every page's nav ends on it, after the three shelves, and
# only its own page marks it current. Its page has no arrival band, no knots and no ending; it meets this block instead.
for page in PAGES:
    src = read(page)
    navm = re.search(r'<nav class="top.*?</nav>', src, re.S)
    navs = navm.group(0) if navm else ""
    places = re.findall(r'<a class="place( active)?"( aria-current="page")? href="([^"]+)">', navs)
    after = navs.rsplit("</details>", 1)[-1]
    if [p[2] for p in places] != PLACE_PAGES or len(re.findall(r'class="place', after)) != len(PLACE_PAGES):
        failures.append(f"{page}: the nav should end on {', '.join(PLACE_PAGES)} after the last shelf: run scripts/nav.py")
    for active, cur, href in places:
        if bool(active) != (href == page) or bool(cur) != (href == page):
            failures.append(f"{page}: the entry for {href} is marked current {'on the wrong page' if href != page else 'nowhere'}: run scripts/nav.py")
for page in PLACE_PAGES:
    src = read(page)
    if not src: failures.append(f"{page}: missing"); continue
    def no(what, cond):
        if cond: failures.append(f"{page}: {what}")
    no("its sky should be dusk", not re.search(r'<html[^>]*\sdata-sky="dusk"', src))
    no("it should open on div.tt holding the nav and main#main", not re.search(r'<div class="tt">\s*<nav class="top', src) or '<main class="tt-main" id="main"' not in src)
    no("a place carries no arrival band, knots or ending", bool(re.search(r'<header class="arrival"|class="thread-knots"|<!--NEXT-->', src)))
    no("its stylesheets should be style.css, motion.css, night.css, then tayori.css", re.findall(r'<link rel="stylesheet" href="([\w.-]+\.css)', src) != ["style.css", "motion.css", "night.css", "tayori.css"])
    no("its scripts should end site.js, night.js, tayori.js", re.findall(r'<script src="([\w.-]+\.js)', src)[-3:] != ["site.js", "night.js", "tayori.js"])
    h1 = re.findall(r"<h1>(.*?)</h1>", src, re.S)
    no("one h1 with one gold key phrase", len(h1) != 1 or h1[0].count("<em>") != 1)
    no("its kicker should read Tayori Terminal", plain((re.search(r'<p class="kicker">(.*?)</p>', src, re.S) or [None, ""])[1]) != "Tayori Terminal")
    title = (re.search(r"<title>(.*?)</title>", src) or [None, ""])[1]
    d = desc_of(src)
    no(f"its title is \"{title}\"", title != "Tayori Terminal | Megat Jazly")
    no(f"its description and og:description differ, or it is {len(d)} characters, outside 100 to 160 (LinkedIn warns under 100)", d != htmlmod.unescape((re.search(r'<meta property="og:description" content="([^"]*)"', src) or [None, ""])[1]) or not 100 <= len(d) <= 160)
    tw = re.search(r'<meta name="twitter:description" content="([^"]*)"', src)
    no("its twitter:description differs from its description", bool(tw) and htmlmod.unescape(tw.group(1)) != d)
    go = re.search(r'<a class="tt-go" href="([^"]+)" target="_blank" rel="noopener">', src)
    no(f"the call should open {TT_URL} in a new tab (target _blank, rel noopener)", not go or go.group(1) != TT_URL)
    note = plain((re.search(r'<p class="tt-note">(.*?)</p>', src, re.S) or [None, ""])[1])
    no(f"the line under the call (\"{note}\") should name the call's host", not go or go.group(1).split("//")[-1].rstrip("/") not in note)
    ask = re.search(r'<button type="button" class="tt-ask" aria-expanded="(true|false)" aria-controls="([\w-]+)">', src)
    card = re.search(r'<div class="tt-card" id="([\w-]+)"([^>]*)>(.*?)\n      </div>', src, re.S)
    no("\"What it teaches\" should be a button with aria-expanded and aria-controls naming the card", not ask or not card or ask.group(2) != card.group(1))
    no("the card should be open in the page (the script closes it), so a reader without the script can read it", not card or "hidden" in card.group(2) or (ask and ask.group(1) != "true"))
    if card:
        gates = [g for li in re.findall(r"<li>(.*?)</li>", card.group(3), re.S) for g in plain(re.sub(r'<span class="fl[^"]*"[^>]*>.*?</span>', "", li)).split("·") if g.strip()]
        for where, text in (("the card's heading", (re.search(r"<h2>(.*?)</h2>", card.group(3)) or [None, ""])[1]), ("the description", d)):
            n = nums_in(text)
            no(f"{where} counts {NUMS[n[0]] if n else 'no'} gates; the card names {len(gates)}", not n or n[0] != len(gates))
    for img in re.findall(r"<img [^>]*>", src):
        f = (re.search(r'src="([^"]+)"', img) or [None, ""])[1]
        no(f"the still {f} is not on disk, or lacks its width, height or alt", not pathlib.Path(f).exists() or not re.search(r'\swidth="\d+"', img) or not re.search(r'\sheight="\d+"', img) or not re.search(r'\salt="[^"]+"', img))
    for w in (r"How it was built", r"\bmusic\b"):
        no(f"\"{w}\" is kept off this page", bool(re.search(w, words_of(src), re.I)))
    # its link preview is its own first screen (scripts/preview.py, place mode, round 3), on disk at the site's root
    og = (re.search(r'<meta property="og:image" content="https://mjazzly\.github\.io/([\w.-]+)">', src) or [None, ""])[1]
    no(f"its og:image ({og or 'none'}) should be its own preview, written by scripts/preview.py and on disk", og != "preview-" + page.split("-")[0] + ".png" or not pathlib.Path(og).is_file())

# The band and the shelf menus. The band never clips the open menu (each layer clips itself); the
# breakpoint between its two layouts lives once, in night.css, and night.js and home.js read it from there, so no
# script carries a width that decides the layout; the open menu sits above the tray and the tour card. When any of
# the files that draw the band or run the menus differs from the last commit, the browser check runs in its quick
# form (scripts/bands.py --quick: every page at 390x844, 744x1133, 820x1180 and 1280x800, Chromium and WebKit);
# run python3 scripts/bands.py for all sixteen sizes before a round is called done.
ncss = re.sub(r"/\*.*?\*/", "", read("night.css"), flags=re.S)
for sel in ("header.arrival", ".field"):
    rule = re.search(r"(?:^|\})\s*" + re.escape(sel) + r"\{([^}]*)\}", ncss)
    if not rule or "overflow:hidden" in rule.group(1): failures.append(f"night.css: {sel} must not clip (overflow:hidden cuts the open menu)")
# the Tayori Terminal band (tayori.css): it clips nothing and makes no stacking context, since the menu's dim sits on body
tcss = re.sub(r"/\*.*?\*/", "", read("tayori.css"), flags=re.S)
for rule in re.findall(r"(?:^|\})\s*\.tt\{([^}]*)\}", tcss):
    if re.search(r"overflow[\w-]*:(?:hidden|clip)|isolation:isolate|z-index", rule): failures.append("tayori.css: .tt must not clip, isolate or take a z-index (the open menu and its dim)")
# larger text: the band's is-big rules are its stacked block below 1100px, word for word
stack = re.search(r"@media\(max-width:1100px\)\{(.*?)\n\}", tcss, flags=re.S)
big = dict(re.findall(r"\.tt\.is-big ?([^{]*)\{([^}]*)\}", tcss))
for sel, body in (re.findall(r"\s*([^{}]+?)\{([^}]*)\}", stack.group(1)) if stack else []):
    if " ".join((big.get(re.sub(r"^\.tt(?=$|\s)", "", sel.strip()).strip()) or "-").split()) != " ".join(body.split()): failures.append(f"tayori.css: '{sel.strip()}' in the stacked block below 1100px has no rule under .tt.is-big with the same words (larger text)")
if not stack: failures.append("tayori.css: the stacked block below 1100px is missing")
if len(re.findall(r"--band-side:0", ncss)) != 1: failures.append("night.css: the band's stacked layout must be set in exactly one media block (--band-side:0)")
for f, bad in (("night.js", r"phone\s*=\s*W\s*<"), ("home.js", r"phone\s*=\s*W\s*<")):
    if re.search(bad, read(f)): failures.append(f"{f}: the layout's breakpoint is read from night.css (--band-side), never a width in the script")
    if "--band-side" not in read(f): failures.append(f"{f}: it no longer reads --band-side from night.css")
BAND_FILES = ["night.css", "night.js", "home.js", "site.js", "motion.css", "style.css", "scripts/nav.py", "scripts/bands.py", "tayori.css", "tayori.js", "routes.css", "routes.js", "scripts/routes/routes.json"]
if subprocess.run(["git", "diff", "--quiet", "HEAD", "--"] + BAND_FILES).returncode:
    r = subprocess.run([sys.executable, "scripts/bands.py", "--quick"], capture_output=True, text=True)
    if r.returncode: failures += [line for line in (r.stdout + r.stderr).strip().splitlines() if line.startswith("FAIL")] or ["scripts/bands.py --quick did not run: " + (r.stdout + r.stderr).strip()[-200:]]
    else: print(r.stdout.strip().splitlines()[-1])
for n in notes: print("note, read for 'X, not Y':", n)

if failures:
    print("CHECK FAILED"); [print(" -", f) for f in failures]; sys.exit(1)
print("CHECK PASSED: no dashes, no banned words, tags balanced, nav shelves correct, every stop of the walk in place, scorecard numbers match its records, WORK-10 current with its records, Deconstruct current with its record, Dashboards current with its record")
