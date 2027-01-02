"""Daily incremental collection of three provincial spot-price sources, for LOCAL research use only
(none has a licence: never commit or redistribute the files; cite the source URLs).

  Shaanxi  github.com/yuanliugit/shaanxi-power-market-site  data/*.json  (upstream: Shaanxi trading centre public pages)
  Sichuan  github.com/Liyanage-yy/spot-price-dashboard      data/*.json  (RT price, cleared MW by source, reserve)
  Liaoning fgw.ln.gov.cn/indexview/api/getListData           (DA and RT, via fetch_liaoning.py logic)

Design: files are downloaded only when the upstream git blob sha changes; nothing local is ever deleted, and the
key 15-min price series are merged by date into our own CSVs, so days stay on disk even if upstream drops them.
Shaanxi also gets a weekly gzip snapshot of all files (Mondays). One status line per source goes to collect.log.

python src/collect_daily.py [--root DIR]      (default: <repo>/data/raw/provinces)
"""
import argparse, csv, datetime as dt, json, pathlib, sys, time, traceback, urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).parent))
UA = {"User-Agent": "Mozilla/5.0 (research data fetch)"}
REPOS = {"shaanxi_yuanliugit": "yuanliugit/shaanxi-power-market-site", "sichuan_liyanage": "Liyanage-yy/spot-price-dashboard"}


def http(url, data=None, headers=None, timeout=60):
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})}, method="POST" if data else "GET")
    for k in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r: return r.read()
        except Exception:
            if k == 2: raise
            time.sleep(10 * (k + 1))


def sync_repo(name, repo, dest):
    """Download changed files of repo/data into dest (flat). Returns list of changed file names."""
    dest.mkdir(parents=True, exist_ok=True); stf = dest / "_shas.json"
    shas = json.loads(stf.read_text()) if stf.exists() else {}
    listing = json.loads(http(f"https://api.github.com/repos/{repo}/contents/data", headers={"Accept": "application/vnd.github+json"}))
    changed = []
    for it in listing:
        if it["type"] != "file" or not it["name"].endswith(".json"): continue
        if shas.get(it["name"]) == it["sha"] and (dest / it["name"]).exists(): continue
        body = http(it["download_url"]); json.loads(body)          # must parse before we overwrite our copy
        tmp = dest / (it["name"] + ".part"); tmp.write_bytes(body); tmp.replace(dest / it["name"])
        shas[it["name"]] = it["sha"]; changed.append(it["name"])
    stf.write_text(json.dumps(shas, indent=0))
    return changed


def merge_csv(path, key_cols, rows, header):
    """Union rows into path by key (new values overwrite old for the same key); never drops old keys."""
    old = {}
    if path.exists():
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f): old[tuple(r[k] for k in key_cols)] = r
    for r in rows: old[tuple(str(r[k]) for k in key_cols)] = {h: r.get(h, "") for h in header}
    tmp = path.with_suffix(".part")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, header); w.writeheader(); [w.writerow(old[k]) for k in sorted(old)]
    tmp.replace(path); return len(old)


def shaanxi(root):
    d = root / "shaanxi_yuanliugit"; ch = sync_repo("shaanxi", REPOS["shaanxi_yuanliugit"], d)
    S = json.loads((d / "spot_intraday_prices.json").read_text(encoding="utf-8")); rows = []
    for r in S["rows"]:
        da = {s["time"]: s["price"] for s in r.get("dayAhead", {}).get("slots", [])}
        rt = {s["time"]: s["price"] for s in r.get("realTime", {}).get("slots", [])}
        for t in sorted(set(da) | set(rt)):
            rows.append(dict(date=r["date"], slot_end=t, da_price=da.get(t, ""), rt_price=rt.get(t, ""),
                             da_status=r.get("dayAhead", {}).get("status", ""), rt_status=r.get("realTime", {}).get("status", "")))
    n = merge_csv(d / "shaanxi_15min_master.csv", ["date", "slot_end"], rows, ["date", "slot_end", "da_price", "rt_price", "da_status", "rt_status"])
    T = json.loads((d / "snpx_spot_types.json").read_text(encoding="utf-8"))
    names = T.get("mapping", {}); trows = [{"date": r["time"], **{names.get(k, k): r.get(k, "") for k in names}} for r in T["rows"]]
    merge_csv(d / "shaanxi_daily_types_master.csv", ["date"], trows, ["date"] + list(names.values()))
    if dt.date.today().weekday() == 0:                           # weekly full snapshot
        snap = d / "snapshots"; snap.mkdir(exist_ok=True); out = snap / f"{dt.date.today()}.tar.gz"
        if not out.exists(): _tar(d, out)
    last = max(r["date"] for r in S["rows"])
    return f"shaanxi ok changed={len(ch)} slots={n} last={last}"


def _tar(d, out):
    import tarfile
    with tarfile.open(out, "w:gz") as tf:
        for f in sorted(d.glob("*.json")): tf.add(f, arcname=f.name)


def sichuan(root):
    d = root / "sichuan_liyanage"; ch = sync_repo("sichuan", REPOS["sichuan_liyanage"], d / "data"); rows, qrows, rrows = [], [], []
    for f in sorted((d / "data").glob("20??-??.json")):
        J = json.loads(f.read_text(encoding="utf-8"))
        for day, v in J.get("PRICE", {}).items():
            q = J.get("QTY", {}).get(day, {})
            for i, p in enumerate(v):
                r = dict(date=day, slot=f"{i + 1:02d}", rt_price=p)
                for k, arr in q.items(): r[k] = arr[i] if i < len(arr) else ""
                rows.append(r)
        for day, blocks in J.get("RES", {}).items():
            for b, x in blocks.items(): rrows.append(dict(date=day, block=b, **x))
    qk = ["储能", "风电", "光伏", "火电", "水电", "总出清电量"]
    n = merge_csv(d / "sichuan_15min_master.csv", ["date", "slot"], rows, ["date", "slot", "rt_price"] + qk)
    merge_csv(d / "sichuan_reserve_master.csv", ["date", "block"], rrows, ["date", "block", "resv", "price", "qty", "both"])
    last = max(r["date"] for r in rows)
    return f"sichuan ok changed={len(ch)} slots={n} last={last}"


def liaoning(root, back=10):
    import fetch_liaoning as FL
    FL.ROOT = root / "liaoning"; (FL.ROOT / "json").mkdir(parents=True, exist_ok=True)
    today = dt.date.today(); got = 0
    for k in range(back, 0, -1):                                 # re-fetch recent days that are missing or incomplete
        day = today - dt.timedelta(days=k); f = FL.ROOT / "json" / f"{day}.json"
        if f.exists():
            recs = json.loads(f.read_text(encoding="utf-8")).get("data", [])
            full = sum(1 for r in recs for j in "1234" if r.get(f"realTime{j}") not in (None, "")) >= 96
            if full: continue
        try:
            body = FL.get(day.isoformat()); f.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8"); got += 1
        except Exception as e:
            print("liaoning", day, e, flush=True)
        time.sleep(1.5)
    sys.argv = ["fetch_liaoning.py", "--start", str(today), "--end", str(today - dt.timedelta(days=1))]   # empty range: rebuild CSV only
    FL.main()
    rows = [l.split(",") for l in (FL.ROOT / "liaoning_15min.csv").read_text(encoding="utf-8").splitlines()[1:]]
    last = max((r[0][:10] for r in rows if len(r) > 2 and r[2].strip()), default="?")
    return f"liaoning ok fetched={got} last_rt={last}"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parents[1] / "data" / "raw" / "provinces"))
    a = ap.parse_args(); root = pathlib.Path(a.root); root.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M"); lines = []
    for fn in (shaanxi, sichuan, liaoning):
        try: lines.append(fn(root))
        except Exception as e: lines.append(f"{fn.__name__} FAILED {e!r}"); traceback.print_exc()
    with open(root / "collect.log", "a", encoding="utf-8") as o:
        for l in lines: o.write(f"{stamp} {l}\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
