"""Build the hourly modelling panel from GD-Spot v1.1 -> data/work/panel.csv.gz and features.json.

Gate rule (D-1 12:30 Beijing time), following the dataset's 'gate' protocol:
  - settlement prices (DA, RT, spread) only from D-7 onward (same hour, and 7-day means of D-7..D-13);
  - day-ahead nodal price of D-1, D-2, D-3 (published before the gate under the dataset's assumption);
  - day-ahead boundary forecasts and intra-hour structure of D (stated dataset assumption);
  - ICON d2 weather forecasts of D (all rows pass the gate);
  - calendar of D.
Excluded: actuals, real-time congestion and nodal prices (ex post); day-ahead congestion aggregates and
West-to-East forecasts (end 2025-06-28). Typhoon best tracks are retrospective and kept only in the
'typhoon' group for a labelled sensitivity run.
"""
import json, pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
DS = ROOT / "data" / "raw" / "gdspot_v1.1" / "unz" / "gd_spot_dataset" / "data"
OUT = ROOT / "data" / "work"; OUT.mkdir(parents=True, exist_ok=True)


def hourly(df, hcol="hour_hhmm"):
    h = df[hcol].str.slice(0, 2).astype(int) if hcol == "hour_hhmm" else df[hcol].astype(int)
    df = df.assign(ts=pd.to_datetime(df["date"]) + pd.to_timedelta(h, unit="h")).drop(columns=[c for c in ("date", hcol) if c in df])
    assert not df["ts"].duplicated().any()
    return df.set_index("ts").sort_index()


def main():
    st = hourly(pd.read_csv(DS / "market/legacy_settlement.csv")).rename(columns={"day_ahead_price": "DA", "real_time_price": "RT"})
    st["S"] = st["DA"] - st["RT"]
    idx = pd.date_range("2025-01-01", "2026-04-30 23:00", freq="h")
    P = pd.DataFrame(index=idx); P.index.name = "ts"
    P[["DA", "RT", "S"]] = st[["DA", "RT", "S"]].reindex(idx)
    G = {}

    # calendar
    cal = pd.read_csv(DS / "external/calendar.csv", parse_dates=["date"]).set_index("date")
    d = P.index.normalize()
    for c in cal.columns: P[f"cal_{c}"] = cal[c].reindex(d).values
    P["cal_hour"] = P.index.hour; P["cal_dow"] = P.index.dayofweek
    doy = 2 * np.pi * P.index.dayofyear / 365.25; P["cal_doy_sin"] = np.sin(doy); P["cal_doy_cos"] = np.cos(doy)
    G["calendar"] = [c for c in P if c.startswith("cal_")]

    # day-ahead boundary forecasts and intra-hour structure of D
    bf = hourly(pd.read_csv(DS / "market/boundary_forecast_d1.csv")).reindex(idx)
    for c in bf: P[f"bf_{c}"] = bf[c]
    G["boundary_fc"] = [f"bf_{c}" for c in bf]
    ih = hourly(pd.read_csv(DS / "market/intrahour_structure_96pt.csv")).reindex(idx)
    for c in ih: P[f"ih_{c}"] = ih[c]
    G["intrahour"] = [f"ih_{c}" for c in ih]

    # weather d2: 21-city mean and spread of each variable, plus four reference cities
    w = pd.read_csv(DS / "weather/weather_21city_d2_forecast.csv")
    vars_ = ["temperature_c", "shortwave_radiation_wm2", "wind_speed_100m_ms", "wind_speed_10m_ms", "cloud_cover_pct", "relative_humidity_pct"]
    w["ts"] = pd.to_datetime(w["date"]) + pd.to_timedelta(w["hour_hhmm"].str.slice(0, 2).astype(int), unit="h")
    gw = w.groupby("ts")
    for v in vars_:
        P[f"wx_mean_{v}"] = gw[v].mean().reindex(idx); P[f"wx_std_{v}"] = gw[v].std().reindex(idx)
    for city in ("guangzhou", "shenzhen", "shantou", "zhanjiang"):
        wc = w[w["city"].str.lower() == city].set_index("ts")
        for v in ("temperature_c", "shortwave_radiation_wm2"): P[f"wx_{city}_{v}"] = wc[v].reindex(idx)
    G["weather"] = [c for c in P if c.startswith("wx_")]

    # prices at the gate
    npx = hourly(pd.read_csv(DS / "market/nodal_price.csv"))["day_ahead_nodal_price"]
    full = pd.date_range("2023-06-01", "2026-04-30 23:00", freq="h"); npx = npx.reindex(full)
    for k in (1, 2, 3): P[f"px_danodal_d{k}"] = npx.shift(24 * k).reindex(idx).values
    P["px_danodal_d1_daymean"] = npx.resample("D").mean().shift(1).reindex(d).values
    stf = st.reindex(pd.date_range("2025-01-01", "2026-04-30 23:00", freq="h"))
    for c in ("DA", "RT", "S"):
        P[f"px_{c}_d7"] = stf[c].shift(24 * 7).reindex(idx).values
        P[f"px_{c}_d7to13_mean"] = sum(stf[c].shift(24 * k) for k in range(7, 14)).reindex(idx).values / 7      # same hour, mean of D-7..D-13
        dm = stf[c].resample("D").mean()
        P[f"px_{c}_d7to13_daymean"] = dm.rolling(7).mean().shift(7).reindex(d).values
    G["prices"] = [c for c in P if c.startswith("px_")]

    # typhoon (retrospective; sensitivity only)
    ty = hourly(pd.read_csv(DS / "external/typhoon.csv"))
    P["ty_within_500km"] = ty["within_500km"].reindex(idx).fillna(0).values
    P["ty_inv_dist"] = (1000.0 / ty["min_distance_km"].clip(lower=100)).reindex(idx).fillna(0).values
    G["typhoon_retrospective"] = ["ty_within_500km", "ty_inv_dist"]

    P.to_csv(OUT / "panel.csv.gz", float_format="%.4f")
    json.dump(dict(groups=G, targets=["DA", "RT", "S"], gate="D-1 12:30 BJT", note=__doc__), open(OUT / "features.json", "w"), indent=1)
    cov = P.notna().mean().round(3)
    print(P.shape, "\nfeature groups:", {k: len(v) for k, v in G.items()})
    print("columns with <95% coverage:\n", cov[cov < 0.95].to_string())


if __name__ == "__main__":
    main()
