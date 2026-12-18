#!/usr/bin/env python3
"""
Fetch the Clean Horizon Storage Index (monthly data, all zones) from the public
page, validate it strictly and write
  data/<zone>-storage-index.csv   (same format as the page's own CSV export)
  docs/data.js                    (loaded by the web page)

The script FAILS LOUDLY (exit code 1) if the page structure or data looks
different from what is expected, so the GitHub Action turns red and you get an
e-mail instead of silently publishing broken data.
"""
import csv, datetime, json, os, re, sys, time
import requests

URL = "https://www.cleanhorizon.com/battery-index/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (code, slug used in the page title / CSV name, display name, group) – same order as on the web page
ZONES = [
 ("BE","belgian","Belgium","West"),("BG","bulgarian","Bulgaria","East & Iberia"),("DE","german","Germany","West"),
 ("DK1","danish-dk1","Denmark DK1","Nordics"),("DK2","danish-dk2","Denmark DK2","Nordics"),
 ("EE","estonian","Estonia","Baltics & Poland"),("ES","spanish","Spain","East & Iberia"),("FI","finnish","Finland","Nordics"),
 ("FR","french","France","West"),
 ("IT CALA","it-cala","Italy CALA","Italy"),("IT CNOR","it-cnor","Italy CNOR","Italy"),("IT CSUD","it-csud","Italy CSUD","Italy"),
 ("IT NORD","it-nord","Italy NORD","Italy"),("IT SARD","it-sard","Italy SARD","Italy"),("IT SICI","it-sici","Italy SICI","Italy"),
 ("IT SUD","it-sud","Italy SUD","Italy"),
 ("LT","lithuanian","Lithuania","Baltics & Poland"),("LV","latvian","Latvia","Baltics & Poland"),("NL","dutch","Netherlands","West"),
 ("PL","polish","Poland","Baltics & Poland"),("PT","portuguese","Portugal","East & Iberia"),("RO","romanian","Romania","East & Iberia"),
 ("SE1","se-1","Sweden SE1","Nordics"),("SE2","se-2","Sweden SE2","Nordics"),("SE3","se-3","Sweden SE3","Nordics"),("SE4","se-4","Sweden SE4","Nordics"),
]
SERIES = ["1h index", "2h index", "4h index"]
MIN_MONTHS = 40

def fail(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(1)

def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")

def extract_charts(html):
    out = {}
    for m in re.finditer(r"wpDataCharts\[(\d+)\]\s*=\s*\{\s*render_data:\s*", html):
        k = m.end(); depth = 0; e = k
        while e < len(html):
            c = html[e]
            if c == "{": depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0: e += 1; break
            e += 1
        try:
            o = json.loads(html[k:e])["options"]
            out[slug(o["title"]["text"])] = (o["xAxis"]["categories"], [(s["name"], s["data"]) for s in o["series"]])
        except Exception as ex:
            fail(f"could not parse chart block {m.group(1)}: {ex}")
    return out

def download():
    last = None
    for attempt in range(3):
        try:
            r = requests.get(URL, timeout=60, headers={"User-Agent": "Mozilla/5.0 (Bouncy Energy Development market-insights prototype)"})
            r.raise_for_status()
            return r.text
        except Exception as ex:
            last = ex; time.sleep(5 * (attempt + 1))
    fail(f"could not download {URL}: {last}")

def main():
    html = download()
    charts = extract_charts(html)
    if not charts:
        fail("no chart data found on the page - the page layout has probably changed")
    months = None; zones_out = []
    for code, sl, name, group in ZONES:
        key = sl + "-storage-index"
        if key not in charts:
            fail(f"zone {code} ('{key}') not found on the page; found: {sorted(charts)}")
        cats, series = charts[key]
        names = [s[0] for s in series]
        if names != SERIES:
            fail(f"{code}: unexpected series {names}, expected {SERIES}")
        if len(cats) < MIN_MONTHS:
            fail(f"{code}: only {len(cats)} months of data")
        if not all(re.fullmatch(r"\d{4}-\d{2}", c) for c in cats):
            fail(f"{code}: unexpected month labels {cats[:3]}")
        for n, vals in series:
            if len(vals) != len(cats):
                fail(f"{code}/{n}: {len(vals)} values for {len(cats)} months")
            if not all(isinstance(v, (int, float)) for v in vals):
                fail(f"{code}/{n}: non-numeric values")
        if months is None: months = cats
        elif cats != months: fail(f"{code}: months differ from other zones")
        zones_out.append({"code": code, "name": name, "group": group,
                          "h1": series[0][1], "h2": series[1][1], "h4": series[2][1]})
        # CSV in the same format as the page's own export
        with open(os.path.join(ROOT, "data", key + ".csv"), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";", quoting=csv.QUOTE_NONNUMERIC, lineterminator="\n")
            w.writerow(["Category"] + SERIES)
            for i, c in enumerate(cats): w.writerow([c] + [s[1][i] for s in series])
    extra = sorted(set(charts) - {z[1] + "-storage-index" for z in ZONES})
    if extra: print("NOTE: new zones on the page that are not included yet:", extra)
    # keep 'updated' stable if data did not change, so the Action makes no empty commits
    p = os.path.join(ROOT, "docs", "data.js")
    payload = {"source": URL, "months": months, "zones": zones_out}
    old = None
    if os.path.exists(p):
        try: old = json.loads(open(p, encoding="utf-8").read().split("=", 1)[1].rstrip().rstrip(";"))
        except Exception: old = None
    if old and {k: old.get(k) for k in payload} == payload:
        payload["updated"] = old.get("updated")
        print("No change in data.")
    else:
        payload["updated"] = datetime.date.today().isoformat()
        print(f"Data updated: {len(zones_out)} zones, latest month {months[-1]}.")
    with open(p, "w", encoding="utf-8") as f:
        f.write("window.STORAGE_INDEX = " + json.dumps(payload, separators=(",", ":")) + ";\n")

if __name__ == "__main__":
    main()
