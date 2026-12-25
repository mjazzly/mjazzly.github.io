#!/usr/bin/env python3
"""Routes (routes.html): writes every route onto the page from its data, so a new route is a new file and a line in
scripts/routes/routes.json, never an edit to the page or to routes.js.

  scripts/routes/routes.json      the routes in order, each with the page's title and line for it, and the words of the view by function
  scripts/routes/<route>.json     the stops, a byte for byte copy of its master
  scripts/routes/built-links.json      the stops that name a build on AI Work, with one label for them all
  scripts/routes/function-groups.json  every route's own functions, gathered into the groups the routes share

The page holds every word: each stop is an article with its own id between the <!--ROUTES--> markers, and routes.js
draws the line and fills the panel from those articles. Without JavaScript the reader gets the whole list.

A stop is written only when its file says it is ready; --draft writes every stop and marks each held one with data-draft.
--check fails while any route file listed in routes.json holds a stop back, on the page or not, and when the page differs
from what this script writes; with --draft it counts the held stops instead.

Run from the repo root:
  python3 scripts/routes.py [--draft]            write the page
  python3 scripts/routes.py --check [--draft]    compare, write nothing
  python3 scripts/routes.py --data DIR --page F  read another folder, write another page (a scratch route, never committed)
"""
import html, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
ARGS = sys.argv[1:]
def opt(name, default): return ARGS[ARGS.index(name) + 1] if name in ARGS else default
DRAFT, CHECK = "--draft" in ARGS, "--check" in ARGS
DATA = pathlib.Path(opt("--data", ROOT / "scripts" / "routes"))
PAGE = pathlib.Path(opt("--page", ROOT / "routes.html"))

esc = lambda t: html.escape(t, quote=False)
att = lambda t: html.escape(t, quote=True)
def bold(t): return re.sub(r"\*(.+?)\*", r"<b>\1</b>", esc(t))
def out(label, url):
    return f'<a href="{att(url)}" target="_blank" rel="noopener">{esc(label)}</a>' if url else f"<span>{esc(label)}</span>"

NUM = "no one two three four five six seven eight nine ten".split()

def addresses():
    """Every address the page shows a route at, in order, for the checks: the first route is the page itself. The view by
    function comes last, at its first group's address."""
    ids = [json.loads(f.read_text(encoding="utf-8"))["industry"] if (f := DATA / f"{r['file']}.json").is_file() else r["file"]
           for r in json.loads((DATA / "routes.json").read_text(encoding="utf-8"))["routes"]]
    return [("routes.html" + (f"#{i}" if k else ""), i) for k, i in enumerate(ids)] + [(f"routes.html#{g['id']}", g["id"]) for g in shared("function-groups").get("groups", [])[:1]]

def shared(name):
    f = DATA / f"{name}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}

def load():
    """Every route with the stops this run may show, and what is wrong with the data."""
    faults, routes, seen = [], [], {}
    built, groups = shared("built-links"), shared("function-groups").get("groups", [])
    for r in json.loads((DATA / "routes.json").read_text(encoding="utf-8"))["routes"]:
        if not (DATA / f"{r['file']}.json").is_file(): faults.append(f"routes.json lists {r['file']}, and scripts/routes/{r['file']}.json is not there"); continue
        d = json.loads((DATA / f"{r['file']}.json").read_text(encoding="utf-8"))
        rid, every = d["industry"], {s["id"] for s in d["stops"]}
        for i in [rid] + [s["id"] for s in d["stops"]]:
            if i in seen: faults.append(f"{rid}: the address #{i} is taken by {seen[i]}")
            seen[i] = rid
        stations = {s["id"] for s in d["stations"]}
        at = [[s["id"] for s in d["stations"]].index(s["station"]) if s["station"] in stations else -1 for s in d["stops"]]
        if -1 in at: faults.append(f"{rid}: a stop names a station that is not on the route")
        if at != sorted(at): faults.append(f"{rid}: the stops are not in the order of the stations")
        for s in d["stops"]:
            if not s["sources"]: faults.append(f"{rid} #{s['id']}: no source")
            faults += [f"{rid} #{s['id']}: function '{f}' is not on the route's list" for f in s["functions"] if f not in d["functions"]]
            faults += [f"{rid} #{s['id']}: related stop '{x}' does not exist" for x in s.get("related", []) if x not in every]
            faults += [f"{rid} #{s['id']}: '{x['id']}' does not name it back as related" for x in d["stops"] if x["id"] in s.get("related", []) and s["id"] not in x.get("related", [])]
        for f in d["functions"]:   # every function sits in one shared group, once
            n = sum(g["functions"].get(rid, []).count(f) for g in groups)
            if groups and n != 1: faults.append(f"function-groups.json: {rid}'s '{f}' is in {n} groups, and belongs in one")
        faults += [f"function-groups.json: '{f}' is no function of {rid}" for g in groups for f in g["functions"].get(rid, []) if f not in d["functions"]]
        for s in d["stops"]: s["built"] = {"label": built["label"], **built["links"][s["id"]]} if s["id"] in built.get("links", {}) else None
        for s in d["stops"]: s["groups"] = [g["id"] for g in groups if set(g["functions"].get(rid, [])) & set(s["functions"])]
        stops = [s for s in d["stops"] if DRAFT or s["approved"] is True]
        # a related stop is named only when its file says the pairs are ready and the stop itself is on the page
        on = {s["id"]: s["label"] for s in stops}
        for s in stops: s["kin"] = [(x, on[x]) for x in s.get("related", []) if x in on] if d.get("relatedApproved") is True else []
        routes.append({**r, "id": rid, "functions": [f for f in d["functions"] if any(f in s["functions"] for s in stops)], "name": d["name"], "stops": stops,
                       "stations": [s for s in d["stations"] if any(x["station"] == s["id"] for x in stops)],
                       "waiting": sum(s["approved"] is not True for s in d["stops"])})
    faults += [f"built-links.json: no route has a stop #{i}" for i in built.get("links", {}) if i not in seen]
    faults += [f"function-groups.json: no route is called {i}" for g in groups for i in g["functions"] if i not in seen]
    faults += [f"function-groups.json: the address #{g['id']} is taken by {seen[g['id']]}" for g in groups if g["id"] in seen]
    return routes, faults

def entry(s):
    src = ('Source: ' if len(s["sources"]) == 1 else 'Sources: ') + ", ".join(out(x["label"], x["url"]) for x in s["sources"])
    kin = f'\n<p class="rt-rel">Related stops: {", ".join(f"""<a href="#{att(i)}">{esc(n)}</a>""" for i, n in s["kin"])}</p>' if s["kin"] else ""
    made = f'\n<p class="rt-built">{esc(s["built"]["label"])}: <a href="{att(s["built"]["url"])}">{esc(s["built"]["name"])}</a></p>' if s["built"] else ""
    basis = f'<p class="rt-basis">Basis: {out(s["basis"], s.get("basisUrl"))}</p>' if s["basis"] else ""
    return (f'<article class="rt-entry" id="{att(s["id"])}" data-label="{att(s["label"])}" data-fn="{att("|".join(s["functions"]))}" data-groups="{att(" ".join(s["groups"]))}"{"" if s["approved"] is True else " data-draft"}>\n'
            f'<h4>{esc(s["name"])}</h4>\n<p class="rt-plain">{esc(s["plain"])}</p>\n<p class="rt-src">{src}</p>\n'
            f'<div class="rt-lane"><i class="rt-m ai"></i><b>AI workflow</b><p>{esc(s["workflow"])}</p></div>\n'
            f'<div class="rt-lane"><i class="rt-m person"></i><b>Stays with a person</b><p>{esc(s["person"])}</p>{basis}</div>{kin}{made}\n</article>')

def head(r):
    def fill(t): return t.replace("{count}", str(len(r["stops"]))).replace("{routes}", r.get("of", "")).replace("{Routes}", r.get("of", "").capitalize())
    a, b, c = map(fill, r["title"])
    return (f'<h1>{esc(a)}<em>{esc(b)}</em>{esc(c)}</h1>\n'
            f'    <p class="arrival-line">{bold(fill(r["line"]))}</p>')

def by_function(routes):   # the view by function: its words and its groups; routes.js gathers the stops from each route's own section
    w = json.loads((DATA / "routes.json").read_text(encoding="utf-8")).get("byFunction"); groups = shared("function-groups").get("groups", [])
    if not w or not groups: return ""
    n = len(routes); words = head({**w, "stops": [s for r in routes for s in r["stops"]], "of": NUM[n] if n < len(NUM) else str(n)})
    return (f'<template class="rt-by-words" data-name="{att(w["button"])}" data-note="{att(w["note"])}">{words}\n<ul>'
            + "".join(f'<li data-group="{att(g["id"])}">{esc(g["name"])}</li>' for g in groups) + "</ul></template>\n")

def route(r):
    out_ = [f'<section class="rt-route" id="{att(r["id"])}" data-name="{att(r["name"])}" data-functions="{att("|".join(r["functions"]))}">', f'<template>{head(r)}</template>', f'<h2>{esc(r["name"])}</h2>']
    for st in r["stations"]:
        out_.append(f'<section class="rt-station" data-lines="{att("|".join(st["lines"]))}">\n<h3>{esc(st["name"])}</h3>')
        out_ += [entry(s) for s in r["stops"] if s["station"] == st["id"]]
        out_.append("</section>")
    return "\n".join(out_ + ["</section>"])

def write(src, routes):
    src = re.sub(r"<!--ROUTE:HEAD-->.*?<!--/ROUTE:HEAD-->", lambda m: "<!--ROUTE:HEAD-->\n    " + head(routes[0]) + "\n    <!--/ROUTE:HEAD-->", src, flags=re.S)
    src = re.sub(r"<!--ROUTES-->.*?<!--/ROUTES-->", lambda m: "<!--ROUTES-->\n" + by_function(routes) + "\n".join(route(r) for r in routes) + "\n<!--/ROUTES-->", src, flags=re.S)
    return src

if __name__ == "__main__":
    routes, faults = load()
    waiting = sum(r["waiting"] for r in routes); held = [r for r in routes if r["waiting"]]
    routes = [r for r in routes if r["stops"]]
    was = PAGE.read_text(encoding="utf-8")
    if CHECK:
        drafts = len(re.findall(r'<article class="rt-entry"[^>]* data-draft', was))
        if drafts and not DRAFT: faults.append(f"routes.html: {drafts} stops on the page are held back")
        if routes and write(was, routes) != was: faults.append("routes.html differs from its data")
        if DRAFT: print(f"note: {waiting} stops held back" + (": " + ", ".join(f"{r['name']} {r['waiting']}" for r in held) if held else ""))
        else: faults += [f"scripts/routes/{r['file']}.json: stops held back: {r['waiting']}" for r in held]
        for r in routes:   # the master, where there is one, sits in a folder beside this one
            for m in ROOT.parent.glob(f"*/{r['file']}.json"):
                if m.read_bytes() != (DATA / m.name).read_bytes(): print(f"note: the master of {m.name} has changed since it was copied")
    elif not routes: faults.append(f"no stop is ready to write ({waiting} held back); --draft writes them all")
    elif not faults:
        PAGE.write_text(write(was, routes), encoding="utf-8")
        print(f"{PAGE.name}: " + ", ".join(f"{r['name']} {len(r['stations'])} stations, {len(r['stops'])} stops" for r in routes) + (f"; {waiting} held back" if waiting else ""))
    if faults: print("\n".join(faults)); sys.exit(1)
