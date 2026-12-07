"""NEXUS Round 2: calibrate a baseline on real meter data and test the NEXUS levers.

Data (download separately, see analysis/README.md):
  I-BLEND (IIIT-Delhi): energy_dataset/acad_build_mains.csv, all_buildings_power.csv,
  all_transformer_power.csv; IIITD_occupancy_dataset/ACB.csv; iiitd_calender_schedule/calender_year_2016_.csv, _2017_.csv
  Open-Meteo hourly weather for 28.5459 N, 77.2732 E, 2014-2017 (temperature_2m, relative_humidity_2m)

Usage:  python nexus_calibration.py --data /path/to/Nexus_Data --out results
"""
import argparse, json, os
import numpy as np
import pandas as pd

TZ = "Asia/Kolkata"
E_RATE, D_RATE = 8.50, 250.0          # Delhi non-domestic: Rs/kVAh, Rs/kVA/month
AHU_SHARE = 8.4 / 27.0                # COMBED Academic block, June 2014
SHIFT_H = 5.0                         # meter clock fault correction, 10 Jul - 28 Nov 2017
W0, W1 = pd.Timestamp("2017-07-08"), pd.Timestamp("2017-11-29")
KNOTS = [15, 22, 27, 32, 37]


def ts(col):
    return pd.to_datetime(col, unit="s", utc=True).dt.tz_convert(TZ).dt.tz_localize(None)


def load(data):
    U = data.rstrip("/") + "/"
    a = pd.read_csv(U + "energy_dataset/energy_dataset/acad_build_mains.csv")
    a["ts"] = ts(a.timestamp)
    a = a[(a.ts >= "2016-01-01") & (a.ts < "2018-01-01") & (a.power > 0)].copy()
    a["pf"] = a.power_factor.abs().clip(0.5, 1.0)
    a["kva"] = a.power / 1000 / a.pf
    occ = pd.read_csv(U + "IIITD_occupancy_dataset/IIITD_occupancy_dataset/ACB.csv")
    occ["ts"] = ts(occ.timestamp)
    cal = pd.concat([pd.read_csv(U + f"iiitd_calender_schedule/iiitd_calender_schedule/calender_year_{y}_.csv") for y in (2016, 2017)])
    cal["Date"] = pd.to_datetime(cal.Date, format="%Y-%m-%d")
    wfile = [f for f in os.listdir(U) if f.startswith("open-meteo")][0]
    w = pd.read_csv(U + wfile, skiprows=3)
    w.columns = ["ts", "T", "RH"]
    w["ts"] = pd.to_datetime(w.ts)
    return a, occ, cal, w


def hourly(a, shift_h):
    s = a.set_index("ts")[["power", "kva"]].copy()
    idx = s.index.to_series()
    m = (idx >= W0) & (idx < W1)
    s.index = pd.DatetimeIndex(idx.where(~m, idx + pd.Timedelta(hours=shift_h)).values)
    s = s.sort_index()
    g = s.resample("h").agg({"power": ["mean", "size"], "kva": "mean"})
    g.columns = ["P", "n", "kVA"]
    g["kW"] = g.P / 1000
    g.loc[g.n < 45, ["kW", "kVA"]] = np.nan
    return g[["kW", "kVA"]]


def frame(a, occ, cal, w, shift_h):
    H = hourly(a, shift_h)
    H["occ"] = occ.set_index("ts").occupancy_count.resample("h").mean().reindex(H.index)
    H = H.join(w.set_index("ts"))
    c = cal.set_index("Date")
    d = H.index.normalize()
    H["wk"] = d.map(c.working_day).astype(int)
    H["act"] = d.map(c.activity).map({"H": 1, "L": 0})
    H["hr"] = H.index.hour
    H["occhrs"] = ((H.wk == 1) & H.hr.between(8, 19)).astype(int)
    H["pf"] = (H.kW / H.kVA).clip(0.5, 1)
    return H


def tseg(T):
    cols = [np.minimum(T, KNOTS[0])]
    for i in range(len(KNOTS) - 1):
        cols.append(np.clip(T - KNOTS[i], 0, KNOTS[i + 1] - KNOTS[i]))
    cols.append(np.clip(T - KNOTS[-1], 0, None))
    return np.column_stack(cols)


def design(d):
    X = []
    for dt in (0, 1):
        for hr in range(24):
            X.append(((d.wk == dt) & (d.hr == hr)).astype(float).values)
    S = tseg(d["T"].values)
    for o in (0, 1):
        m = (d.occhrs == o).values.astype(float)
        for j in range(S.shape[1]):
            X.append(S[:, j] * m)
    X.append(d.act.values * d.occhrs.values)
    X.append(d.act.values * (1 - d.occhrs.values))
    X.append(d.RH.values * d.occhrs.values / 100)
    return np.column_stack(X)


def metrics(y, yh, p=0):
    e = y - yh
    n = len(y)
    return dict(n=n, CVRMSE=100 * np.sqrt((e ** 2).sum() / (n - p)) / y.mean(),
                NMBE=100 * e.sum() / ((n - p) * y.mean()), R2=1 - (e ** 2).sum() / ((y - y.mean()) ** 2).sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", default="results")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    a, occ, cal, w = load(args.data)
    H = frame(a, occ, cal, w, SHIFT_H)

    # 1. Baseline: fit on 2016, test on 2017 (ASHRAE Guideline 14)
    tr = H.loc["2016"].dropna(subset=["kW", "T"])
    te = H.loc["2017"].dropna(subset=["kW", "T"])
    b, *_ = np.linalg.lstsq(design(tr), tr.kW.values, rcond=None)
    tr = tr.assign(pred=design(tr) @ b)
    te = te.assign(pred=design(te) @ b)
    rows = {}
    for name, d, p in (("Train 2016", tr, len(b)), ("Test 2017", te, 0)):
        rows[(name, "hourly")] = metrics(d.kW.values, d.pred.values, p)
        dd = d.resample("D")[["kW", "pred"]].mean().dropna()
        rows[(name, "daily")] = metrics(dd.kW.values, dd.pred.values)
        mm = d.resample("MS")[["kW", "pred"]].mean()
        rows[(name, "monthly")] = metrics(mm.kW.values, mm.pred.values)
    val = pd.DataFrame(rows).T
    val.round(2).to_csv(f"{args.out}/baseline_validation.csv")
    print(val.round(2))

    # 2. NEXUS levers on 2017, hour by hour
    A = H.loc["2017"].dropna(subset=["kW"]).copy()
    occ_design = H.loc["2016", "occ"].quantile(0.95)
    floor = A.groupby(A.index.month).kW.transform(lambda s: s.quantile(0.05))
    unocc = ((A.wk == 0) | (~A.hr.between(8, 19))) & (A.occ.isna() | (A.occ < 25))
    excess = (A.kW - 1.10 * floor).clip(lower=0)
    L1 = 0.60 * excess * unocc                                   # after-hours scheduling
    occd = A.occ.notna() & ~unocc
    f = np.clip(A.occ / occ_design, 0.60, 1.0)
    L2 = (AHU_SHARE * (A.kW - L1) * (1 - f ** 2.5) * 0.5).where(occd, 0).fillna(0)  # occupancy-based ventilation
    A["kW_after"] = A.kW - L1 - L2
    A["kVAh_bau"] = A.kW / A.pf
    A["kVAh_after12"] = A.kW_after / A.pf
    A["kVAh_after"] = A.kW_after / np.maximum(A.pf, 0.99)        # power-factor correction to 0.99
    mx = A.groupby(A.index.month).agg(bau=("kVAh_bau", "max"), after=("kVAh_after", "max"))
    mx["flex"] = mx.after * 0.92                                 # peak cap, energy-neutral shift
    bau_bill = A.kVAh_bau.sum() * E_RATE + mx.bau.sum() * D_RATE
    S = pd.DataFrame([
        ("After-hours scheduling", L1.sum(), (L1 / A.pf).sum(), 0),
        ("Occupancy-based ventilation", L2.sum(), (L2 / A.pf).sum(), 0),
        ("Power-factor correction to 0.99", 0, A.kVAh_after12.sum() - A.kVAh_after.sum(), 0),
        ("Peak-demand cap", 0, 0, (mx.bau - mx.flex).sum()),
    ], columns=["lever", "kWh_saved", "kVAh_saved", "kVA_months_reduced"])
    S["rs_per_year"] = S.kVAh_saved * E_RATE + S.kVA_months_reduced * D_RATE
    S.loc[len(S)] = ["Total", S.kWh_saved.sum(), S.kVAh_saved.sum(), S.kVA_months_reduced.sum(), S.rs_per_year.sum()]
    S["pct_of_bill"] = 100 * S.rs_per_year / bau_bill
    S.round(1).to_csv(f"{args.out}/savings_by_lever_2017.csv", index=False)
    print(S.round(1).to_string())
    json.dump({"bau_kWh": float(A.kW.sum()), "bau_kVAh": float(A.kVAh_bau.sum()), "bau_bill_rs": float(bau_bill)},
              open(f"{args.out}/summary.json", "w"), indent=1)


if __name__ == "__main__":
    main()
