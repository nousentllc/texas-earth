#!/usr/bin/env python3
"""Build data/ercot_queue.json from ERCOT's monthly GIS Report (interconnection queue).

Source: ERCOT MIS report type 15933 ("GIS Report"), sheet "Project Details - Large Gen".
The report gives each project's county and a free-text point of interconnection (POI)
but no coordinates. Each project is placed by, in order of preference:
  poi    the POI substation name matched to a HIFLD or OpenStreetMap substation near the county
  tap    a tapped line: midpoint of its two matched end substations (or the one matched)
  county the county's internal point (US Census Gazetteer)
The placement method is stored per project so the map can show how precise it is.

Usage:  python3 tools/build_ercot_queue.py            # latest report
        python3 tools/build_ercot_queue.py --xlsx F   # a report you already downloaded
Needs:  openpyxl
"""
import argparse, io, json, math, re, sys, urllib.request, zipfile, datetime as dt

UA = {"User-Agent": "Mozilla/5.0 (texas-earth queue builder)"}
LIST = "https://www.ercot.com/misapp/servlets/IceDocListJsonWS?reportTypeId=15933"
DL = "https://www.ercot.com/misdownload/servlets/mirDownload?doclookupId={}"
SUBS = ("https://services5.arcgis.com/HDRa0B57OVrv2E1q/ArcGIS/rest/services/Electric_Substations/FeatureServer/0/query"
        "?where=STATE%3D%27TX%27&outFields=NAME,COUNTY,MAX_VOLT&returnGeometry=true&outSR=4326&resultOffset={}&resultRecordCount=2000&f=json")
OVERPASS = ["https://overpass.kumi.systems/api/interpreter", "https://overpass-api.de/api/interpreter"]
OSM_Q = '[out:json][timeout:150];area["ISO3166-2"="US-TX"]->.tx;nwr["power"="substation"]["name"](area.tx);out center tags;'
GAZ = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_counties_national.zip"
FUEL = {"SOL": "Solar", "WIN": "Wind", "GAS": "Gas", "NUC": "Nuclear", "OIL": "Oil", "HYD": "Hydro", "WAT": "Hydro", "OTH": "Other"}
TECH = {"BA": "Battery", "PV": "Solar PV", "WT": "Wind", "CC": "Combined cycle", "GT": "Gas turbine", "IC": "Internal combustion",
        "ST": "Steam", "CE": "Compressed air", "FC": "Fuel cell", "HY": "Hydro", "NU": "Nuclear", "OT": "Other"}


def get(url, timeout=120, data=None):
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=UA), timeout=timeout) as r:
        return r.read()


def latest_report():
    docs = json.loads(get(LIST))["ListDocsByRptTypeRes"]["DocumentList"]
    docs = [d["Document"] for d in docs if d["Document"]["FriendlyName"].startswith("GIS_Report")]
    d = max(docs, key=lambda d: d["PublishDate"])
    return get(DL.format(d["DocID"])), d["FriendlyName"], d["PublishDate"]


def norm(s):
    s = s.upper()
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"\b\d+(\.\d+)?\s*KV\b", " ", s)
    s = re.sub(r"\b(SUBSTATION|SUB|SWITCHING STATION|SWITCH STATION|SWITCHYARD|SWITCH|SW|STATION|POI|BUS|CKT|CIRCUIT|NEW|THE)\b", " ", s)
    s = re.sub(r"[^A-Z ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def poi_names(poi):
    """Candidate substation names in a POI string; second value says whether it is a tap."""
    p = " ".join(str(poi).split())
    m = re.search(r"station name\s*[:\-]?\s*([A-Za-z][A-Za-z .'#&]+?)(?:\s+(?:station|tsp|oncor|long|short|ercot|bus|load)\b|$)", p, re.I)
    if m:
        return [m.group(1)], False
    tap = bool(re.match(r"\s*(tap|new switching|new station|cut ?in|loop)", p, re.I))
    core = re.split(r"\.\s|approx", p, flags=re.I)[0]
    core = re.sub(r"^\s*(tap|new switching station|new station|cut ?in(to)?|loop(ed)? in(to)?)\s*:?\s*", "", core, flags=re.I)
    core = re.sub(r"^\s*\d+(\.\d+)?\s*k[vV]\s*", "", core)
    parts = re.split(r"\s+(?:-|–|to)\s+|\s*[-–]\s+|\s+[-–]\s*", core)
    out = []
    for part in parts[:2]:
        part = re.sub(r"^\s*(bus\s*#?\s*)?\d{2,6}\s*", "", part, flags=re.I)  # leading bus number
        part = re.sub(r"\(#?\d+\)", " ", part)
        out.append(part)
    return [o for o in out if norm(o)], tap or len(out) > 1


def hav(a, b):
    r = math.radians
    dlat, dlon = r(b[1] - a[1]), r(b[0] - a[0])
    h = math.sin(dlat / 2) ** 2 + math.cos(r(a[1])) * math.cos(r(b[1])) * math.sin(dlon / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx")
    ap.add_argument("--out", default="data/ercot_queue.json")
    ap.add_argument("--osm", help="saved Overpass JSON of Texas substations (skips the live query)")
    a = ap.parse_args()
    import openpyxl

    if a.xlsx:
        raw, fname, pub = open(a.xlsx, "rb").read(), a.xlsx.split("/")[-1], None
    else:
        raw, fname, pub = latest_report()

    gz = zipfile.ZipFile(io.BytesIO(get(GAZ)))
    county = {}
    for line in gz.read(gz.namelist()[0]).decode("utf-8").splitlines()[1:]:
        f = [x.strip() for x in line.split("\t")]
        if f[0] == "TX":
            county[f[3].replace(" County", "").upper()] = (float(f[9]), float(f[8]))

    subs, off = [], 0
    while True:
        j = json.loads(get(SUBS.format(off)))
        feats = j.get("features", [])
        for ft in feats:
            g, at = ft.get("geometry") or {}, ft["attributes"]
            if "x" in g and at.get("NAME") and not str(at["NAME"]).upper().startswith("UNKNOWN"):
                subs.append((norm(at["NAME"]), (g["x"], g["y"]), at.get("COUNTY") or "", at["NAME"]))
        if not j.get("exceededTransferLimit") and len(feats) < 2000:
            break
        off += 2000
    import urllib.parse
    import time
    osm = json.load(open(a.osm))["elements"] if a.osm else []
    for attempt in range(6 if not a.osm else 0):   # OpenStreetMap substations fill gaps in HIFLD
        url = OVERPASS[attempt % len(OVERPASS)]
        try:
            osm = json.loads(get(url, timeout=240, data=urllib.parse.urlencode({"data": OSM_Q}).encode()))["elements"]
            break
        except Exception as e:
            print("overpass retry:", url, str(e)[:80], file=sys.stderr); time.sleep(20 * (attempt + 1))
    print("OSM substations:", len(osm), file=sys.stderr)
    for el in osm:
        c = el.get("center") or el
        if "lon" in c:
            subs.append((norm(el["tags"]["name"]), (c["lon"], c["lat"]), "", el["tags"]["name"]))
    byname = {}
    for n, xy, c, orig in subs:
        byname.setdefault(n, []).append((xy, orig))

    def find(name, near):
        n = norm(name)
        if not n:
            return None
        cands = byname.get(n, [])
        if not cands and len(n) >= 5:          # tolerate suffixes like "SOLAR" or "WIND"
            cands = [c for k, v in byname.items() if (k.startswith(n) or n.startswith(k)) and len(k) >= 5 for c in v]
        cands = [c for c in cands if near is None or hav(c[0], near) < 90]
        return min(cands, key=lambda c: hav(c[0], near) if near else 0) if cands else None

    wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    ws = wb["Project Details - Large Gen"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = next(i for i, r in enumerate(rows) if r and r[0] == "INR")
    d = lambda v: v.strftime("%Y-%m-%d") if isinstance(v, dt.datetime) and v.year > 1900 else None
    out, how = [], {"poi": 0, "tap": 0, "county": 0, "none": 0}
    for r in rows[hdr + 1:]:
        if not r[0] or not re.match(r"\d{2}INR", str(r[0])):
            continue
        cty = str(r[5] or "").strip().upper()
        near = county.get(cty)
        names, tap = poi_names(r[4] or "")
        hits = [h for h in (find(n, near) for n in names) if h]
        if hits and (not tap or len(hits) == 2 or len(names) == 1):
            xy = (sum(h[0][0] for h in hits) / len(hits), sum(h[0][1] for h in hits) / len(hits))
            loc, match = ("tap" if len(hits) == 2 else "poi"), " / ".join(h[1] for h in hits)
        elif hits:
            xy, loc, match = hits[0][0], "tap", hits[0][1]
        elif near:
            xy, loc, match = near, "county", None
        else:
            how["none"] += 1
            continue
        how[loc] += 1
        out.append({
            "inr": r[0], "name": str(r[1] or "").strip(), "phase": r[2], "entity": str(r[3] or "").strip(),
            "poi": " ".join(str(r[4] or "").split())[:300], "county": str(r[5] or "").strip(), "zone": r[6],
            "cod": d(r[7]), "fuel": FUEL.get(r[8], r[8]), "tech": TECH.get(r[9], r[9]), "mw": r[10],
            "ss_done": d(r[14]), "fis_req": d(r[15]), "fis_done": d(r[16]), "ia": d(r[18]),
            "constr_start": d(r[26]), "energized": d(r[28]), "synced": d(r[29]),
            "lon": round(xy[0], 5), "lat": round(xy[1], 5), "loc": loc, "match": match,
        })
    meta = {"source": "ERCOT GIS Report (MIS report type 15933), Project Details - Large Gen", "report": fname,
            "published": pub, "built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"), "placement": how,
            "count": len(out), "substation_sources": "HIFLD Electric Substations; © OpenStreetMap contributors (ODbL)", "mw": round(sum((p["mw"] or 0) for p in out), 1)}
    import os
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w") as f:
        json.dump({"meta": meta, "projects": out}, f, separators=(",", ":"))
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    sys.exit(main())
