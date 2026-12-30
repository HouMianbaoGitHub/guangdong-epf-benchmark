"""Fetch Liaoning spot prices (unified settlement point, day-ahead and real-time, 96 x 15 min per day) from the
public page of the Liaoning Development and Reform Commission (https://fgw.ln.gov.cn/indexview/), for local
research use only. The site does not allow reposting its content without permission, so the data stay in
data/raw/ (git-ignored) and are not redistributed; cite the page URL instead.

python src/fetch_liaoning.py [--start 2025-02-01] [--end YYYY-MM-DD]
Writes data/raw/provinces/liaoning/json/<date>.json (raw responses) and liaoning_15min.csv
(ts, da_price, rt_price as published; blank = not published).
"""
import argparse, datetime as dt, json, pathlib, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1] / "data" / "raw" / "provinces" / "liaoning"
URL = "https://fgw.ln.gov.cn/indexview/api/getListData"


def get(day):
    req = urllib.request.Request(URL, data=json.dumps({"date": day}).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0 (research data fetch)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--start", default="2025-02-01")
    ap.add_argument("--end", default=(dt.date.today() - dt.timedelta(days=1)).isoformat()); a = ap.parse_args()
    (ROOT / "json").mkdir(parents=True, exist_ok=True)
    d, end = dt.date.fromisoformat(a.start), dt.date.fromisoformat(a.end)
    while d <= end:
        f = ROOT / "json" / f"{d}.json"
        if not f.exists():
            for k in range(3):
                try:
                    f.write_text(json.dumps(get(d.isoformat()), ensure_ascii=False), encoding="utf-8"); break
                except Exception as e:
                    print(d, "retry", k, e, flush=True); time.sleep(10)
            time.sleep(1.5)
        d += dt.timedelta(days=1)
    rows = []
    for f in sorted((ROOT / "json").glob("*.json")):
        day = f.stem
        for rec in json.loads(f.read_text(encoding="utf-8")).get("data", []):
            for k in "1234":                                   # the page lays out 4 columns of 6-hour blocks
                t = rec.get(f"name{k}")
                if not t: continue
                rows.append((f"{day} {t}", rec.get(f"beforeTime{k}", ""), rec.get(f"realTime{k}", "")))
    rows.sort()
    with open(ROOT / "liaoning_15min.csv", "w", encoding="utf-8") as o:
        o.write("ts_end,da_price,rt_price\n")
        for r in rows: o.write(",".join(r) + "\n")
    n = sum(1 for r in rows if r[1] not in ("", None))
    print("days", len(list((ROOT / "json").glob("*.json"))), "rows", len(rows), "with DA", n)


if __name__ == "__main__":
    main()
