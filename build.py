#!/usr/bin/env python3
"""Merge research/*.json and maps.json into data.js for index.html.

  python3 build.py            write data.js
  python3 build.py --queries  print the Google Maps queries still missing from maps.json
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).parent
META = json.loads((ROOT / "guide.json").read_text())           # title, dates, days, order, extra flags
MAPS_FILE = ROOT / "maps.json"                                 # {maps_query: {stars, reviews, lat, lng, hours}}
MAPS = json.loads(MAPS_FILE.read_text().replace("\u202f", " ")) if MAPS_FILE.exists() else {}   # Google uses narrow spaces

flags, sections = list(META.get("flags", [])), {}
for f in sorted((ROOT / "research").glob("*.json")):
    part = json.loads(f.read_text())
    for i, s in enumerate(part["sections"]):
        s["notes"] = part.get("flags", []) if i == 0 else []   # shown under the section, keeps the top box short
        s["title"] = META.get("titles", {}).get(s["id"], s["title"])
        sections[s["id"]] = s

# Sections named in guide.json come first, in that order; the rest keep file order.
order = [i for i in META.get("order", []) if i in sections] + [i for i in sections if i not in META.get("order", [])]

NOT_A_PLACE = re.compile(r"(?i)^(online|various|multiple|citywide|n/?a\b)|\bapp\b|box offices|website")
VAGUE = re.compile(r"(?i)unconfirmed|uncertain|not confirmed|check|listing|about|~|varies|per sources")


def norm(s):
    """'10:00 AM - 5:00 PM' and '10 AM–5 PM' both become '10:00am-5:00pm', so only real differences show."""
    s = s.lower().replace("–", "-").replace(" to ", "-")
    if "closed" in s or "24 hours" in s:
        return "closed" if "closed" in s else "24h"
    times = re.findall(r"(\d{1,2})(?::(\d\d))?\s*(am|pm)?", s)
    out = []
    for i, (h, mi, ap) in enumerate(times[:2]):
        ap = ap or next((a for _, _, a in times[i + 1:] if a), "")   # "12–5 PM": the 12 is PM too
        out.append(f"{int(h) % 12}:{int(mi or 0):02d}{ap}")
    return "-".join(out)


DAYS = {"sat": "Saturday", "sun": "Sunday", "mon": "Monday", "tue": "Tuesday", "wed": "Wednesday", "thu": "Thursday", "fri": "Friday"}
missing = []
for sid in order:
    for it in sections[sid]["items"]:
        assert it.get("name"), f"item without a name in {sid}"
        if it.get("url") and not re.match(r"https?://", it["url"]):
            it["url"] = ""
        it.pop("sources", None)                                # kept in research/, not shipped to the page
        it.update(META.get("overrides", {}).get(it["name"], {}))
        q = it.get("maps_query")
        if q and (NOT_A_PLACE.search(q) or q in META.get("skipMaps", [])):                        # "Online", an app, "various": nothing to look up
            q = it["maps_query"] = ""
        if not q:
            continue
        m = MAPS.get(q)
        if m is None:
            missing.append(q)
            continue
        for k in ("stars", "reviews", "lat", "lng"):
            if m.get(k):
                it[k] = m[k]
        if not it.get("address") and m.get("addr"):
            it["address"] = m["addr"]
        # Researched hours are trip-specific, so they stay. Google Maps hours replace a blank or vague
        # value, and are shown next to a researched value they disagree with.
        hours = it.get("hours") or {}
        for key in META["dayKeys"]:
            g, r = m.get("hours", {}).get(DAYS[key]), hours.get(key)
            if not g or sid in META.get("showTimes", []):      # show times are not opening hours
                continue
            if not r or VAGUE.search(r):
                hours[key] = g
            elif norm(r) != norm(g):
                hours[key] = f"{r} (Google Maps: {g})"
        if hours:
            it["hours"] = hours

# A far-away entry (an outlet mall upstate) would zoom the map out to nothing: keep it off the map.
FAR = 0.35   # degrees from the middle place, about 35 km: covers a big city, drops day trips
items = [it for sid in order for it in sections[sid]["items"]]
pts = sorted((float(it["lat"]), float(it["lng"])) for it in items if it.get("lat"))
if pts:
    mid_lat, mid_lng = pts[len(pts) // 2][0], sorted(p[1] for p in pts)[len(pts) // 2]
    for it in items:
        if it.get("lat") and (abs(float(it["lat"]) - mid_lat) > FAR or abs(float(it["lng"]) - mid_lng) > FAR):
            del it["lat"], it["lng"]

if "--queries" in sys.argv:
    print(json.dumps(sorted(set(missing)), ensure_ascii=False))
    sys.exit()

guide = {k: META[k] for k in ("title", "dates", "days", "dayKeys", "updated")}
guide["flags"] = flags
guide["board"] = META.get("board", {})
guide["sections"] = [sections[i] for i in order]
(ROOT / "data.js").write_text("window.GUIDE = " + json.dumps(guide, ensure_ascii=False, indent=1) + ";\n")
n = sum(len(s["items"]) for s in guide["sections"])
print(f"data.js: {len(guide['sections'])} sections, {n} items, {len(flags)} flags, {len(set(missing))} places without Google Maps data")
