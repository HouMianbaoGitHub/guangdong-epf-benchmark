"""Round-2 neural forecasts (PLAN.md amendment 2): day-token Transformer, LSTM, MLP and a patch /
channel-independent Transformer (PatchCI), for DA, RT and S, CPU (PyTorch).

Input for target day D: L day tokens (D-L+1 .. D). Token k = the gate-feasible features of day k
(24 hours x F, see build_panel.py) + the realised DA, RT, S of day k when k <= D-7 (else zero) + that flag.
Target: 24 hourly values of DA, RT or S on an asinh(median/MAD) scale; loss MAE.

Tuning as in our JEPX study, but only on validation data: for each (model, target, window) an Optuna TPE
search of NTRIAL trials on the first refit of the window (train = labels <= R-7 minus the last 28 days,
validation = those 28 days), objective = validation MAE in CNY/MWh, one seed. The chosen setting is then
used for every refit of the window (every 30 days, labels <= R-7, early stopping on the last 28 label days),
averaging 3 seeds.
python src/run_nn.py --models tf lstm mlp patchci --targets DA RT S --windows main second --trials 30 --jobs 24
Writes out/<window>_<model>_<target>.csv.gz, out/<window>_<model>_<target>_hp.json.
"""
import argparse, json, pathlib, time
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORK = ROOT / "data" / "work"; OUT = ROOT / "out"; OUT.mkdir(exist_ok=True)
WINDOWS = {"main": ("2025-12-01", "2026-04-30"), "second": ("2025-07-01", "2025-10-31")}
DEV = "cpu"; DROP = []
TARGETS = ["DA", "RT", "S"]; REFIT = 30; LAG = 7; NVAL = 28; MAXL = 28


def load():
    P = pd.read_csv(WORK / "panel.csv.gz", index_col="ts", parse_dates=True)
    G = json.load(open(WORK / "features.json"))["groups"]
    feats = [c for g, cs in G.items() if g != "typhoon_retrospective" for c in cs if c not in DROP]
    days = P.index.normalize().unique()
    X = P[feats].ffill().fillna(0).values.reshape(len(days), 24, -1).astype(np.float32)
    Y = P[TARGETS].values.reshape(len(days), 24, 3).astype(np.float32)
    return days, X, Y


class Data:
    """Scaling from the training days only; builds (L, tokdim) samples for given target days."""
    def __init__(s, X, Y, tr, ti):
        s.mu = X[tr].reshape(-1, X.shape[-1]).mean(0); s.sd = X[tr].reshape(-1, X.shape[-1]).std(0) + 1e-6
        s.Xs = np.arcsinh((X - s.mu) / s.sd).astype(np.float32)
        yt = Y[tr].reshape(-1, 3); s.ym = np.nanmedian(yt, 0); s.ys = np.nanmedian(np.abs(yt - s.ym), 0) * 1.4826 + 1e-6
        s.Ys = np.nan_to_num(np.arcsinh((Y - s.ym) / s.ys)).astype(np.float32); s.ti = ti
    def batch(s, d, L):
        import torch
        k = d[:, None] + np.arange(-L + 1, 1)[None, :]                     # (n, L) day indices
        av = (k <= d[:, None] - LAG).astype(np.float32)                      # realised prices known at the gate of D
        x = np.concatenate([s.Xs[k].reshape(len(d), L, -1), (s.Ys[k] * av[..., None, None]).reshape(len(d), L, -1), av[..., None]], -1)
        return torch.from_numpy(x).to(DEV), torch.from_numpy(s.Ys[d, :, s.ti]).to(DEV)
    def inv(s, z): return np.sinh(z) * s.ys[s.ti] + s.ym[s.ti]


def make(model, hp, tokdim, F, L):
    import torch, torch.nn as nn
    d, drop = hp["d"], hp["drop"]
    class TF(nn.Module):
        def __init__(m):
            super().__init__(); m.inp = nn.Linear(tokdim, d); m.pos = nn.Parameter(torch.randn(1, L, d) * 0.02)
            m.enc = nn.TransformerEncoder(nn.TransformerEncoderLayer(d, hp["heads"], hp["ff"] * d, drop, batch_first=True, norm_first=True), hp["layers"], enable_nested_tensor=False)
            m.out = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, 24))
        def forward(m, x): return m.out(m.enc(m.inp(x) + m.pos)[:, -1])
    class LSTM(nn.Module):
        def __init__(m):
            super().__init__(); m.inp = nn.Linear(tokdim, d); m.rnn = nn.LSTM(d, d, hp["layers"], batch_first=True, dropout=drop if hp["layers"] > 1 else 0)
            m.out = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, 24))
        def forward(m, x): return m.out(m.rnn(m.inp(x))[0][:, -1])
    class MLP(nn.Module):
        def __init__(m):
            super().__init__(); w = d * 4; ls = [nn.Flatten(), nn.Linear(L * tokdim, w), nn.GELU(), nn.Dropout(drop)]
            for _ in range(hp["layers"] - 1): ls += [nn.Linear(w, w), nn.GELU(), nn.Dropout(drop)]
            m.net = nn.Sequential(*ls, nn.Linear(w, 24))
        def forward(m, x): return m.net(x)
    class PatchCI(nn.Module):
        """Hourly channels: F features + 3 realised prices (masked); each channel cut into patches of 24 h,
        stride 12, shared embedding and encoder (channel independence); flattened linear head."""
        def __init__(m):
            super().__init__(); m.C = F + 3; T = L * 24; m.Pn = (T - 24) // 12 + 1
            m.emb = nn.Linear(24, d); m.pos = nn.Parameter(torch.randn(1, m.Pn, d) * 0.02)
            m.enc = nn.TransformerEncoder(nn.TransformerEncoderLayer(d, hp["heads"], hp["ff"] * d, drop, batch_first=True, norm_first=True), hp["layers"], enable_nested_tensor=False)
            m.norm = nn.LayerNorm(d); m.head = nn.Linear(m.C * m.Pn * d, 24); m.drop = nn.Dropout(drop)
        def forward(m, x):
            n, L_, _ = x.shape
            h = x[..., :24 * m.C].reshape(n, L_, 24, m.C).permute(0, 3, 1, 2).reshape(n, m.C, L_ * 24)   # (n, C, T)
            z = h.unfold(-1, 24, 12).reshape(n * m.C, m.Pn, 24)
            z = m.norm(m.enc(m.emb(z) + m.pos)).reshape(n, -1)
            return m.head(m.drop(z))
    return dict(tf=TF, lstm=LSTM, mlp=MLP, patchci=PatchCI)[model]()


def fit_predict(model, hp, D, trd, vad, ted, seed, F):
    import torch
    torch.manual_seed(seed); np.random.seed(seed); L = hp["L"]
    trd = trd[trd >= MAXL]; xv, yv = D.batch(vad, L)
    tokdim = xv.shape[-1]; net = make(model, hp, tokdim, F, L).to(DEV)
    opt = torch.optim.AdamW(net.parameters(), lr=hp["lr"], weight_decay=hp["wd"])
    best, state, bad = 1e18, None, 0
    for ep in range(300):
        net.train(); perm = np.random.permutation(trd)
        for i in range(0, len(perm), hp["bs"]):
            x, y = D.batch(perm[i:i + hp["bs"]], L); opt.zero_grad()
            l = (net(x) - y).abs().mean(); l.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step()
        net.eval()
        with torch.no_grad(): v = float(np.abs(D.inv(net(xv).cpu().numpy()) - D.inv(yv.cpu().numpy())).mean())
        if v < best - 1e-3: best, bad, state = v, 0, {k: t.clone() for k, t in net.state_dict().items()}
        else:
            bad += 1
            if bad >= 20: break
    net.load_state_dict(state); net.eval()
    with torch.no_grad(): p = D.inv(net(D.batch(ted, L)[0]).cpu().numpy()) if len(ted) else None
    return p, best


def splits(days, R):
    last = R - pd.Timedelta(days=LAG); vstart = last - pd.Timedelta(days=NVAL - 1)
    i = np.arange(len(days)); return i[days < vstart], i[(days >= vstart) & (days <= last)]


def task(model, tgt, w, ntrial, threads, hpfrom=None, tag="", dev="cpu", drop=()):
    import torch, optuna
    global DEV, DROP; DEV, DROP = dev, list(drop)
    torch.set_num_threads(threads); optuna.logging.set_verbosity(optuna.logging.WARNING)
    days, X, Y = load(); ti = TARGETS.index(tgt); F = X.shape[-1]; t0 = time.time()
    a, b = pd.Timestamp(WINDOWS[w][0]), pd.Timestamp(WINDOWS[w][1])
    refits = list(pd.date_range(a, b, freq=f"{REFIT}D"))
    tr, va = splits(days, refits[0]); D = Data(X, Y, tr, ti)
    def obj(t):
        hp = dict(L=t.suggest_categorical("L", [7, 14, 21, 28]), d=t.suggest_categorical("d", [32, 64, 96, 128]),
                  heads=t.suggest_categorical("heads", [2, 4, 8]), layers=t.suggest_int("layers", 1, 3), ff=t.suggest_categorical("ff", [2, 4]),
                  drop=t.suggest_float("drop", 0.0, 0.4), lr=t.suggest_float("lr", 1e-4, 3e-3, log=True),
                  wd=t.suggest_float("wd", 1e-5, 3e-2, log=True), bs=t.suggest_categorical("bs", [16, 32, 64]))
        if hp["d"] % hp["heads"]: raise optuna.TrialPruned()
        return fit_predict(model, hp, D, tr, va, np.array([], int), 0, F)[1]
    if hpfrom:   # reuse already-tuned hyperparameters (no search), e.g. for ablations
        J = json.load(open(OUT / f"{w}_{hpfrom}_{tgt}_hp.json")); hp, bestv, ntr = J["hp"], J["val"], 0
    else:
        st = optuna.create_study(direction="minimize", sampler=optuna.samplers.TPESampler(seed=0, multivariate=True))
        st.optimize(obj, n_trials=ntrial)
        hp, bestv, ntr = {k: v for k, v in st.best_params.items()}, st.best_value, len(st.trials)
    preds, idx = [], []
    for R in refits:
        e = min(R + pd.Timedelta(days=REFIT - 1), b); tr, va = splits(days, R)
        te = np.where((days >= R) & (days <= e))[0]; Dr = Data(X, Y, tr, ti)
        preds.append(np.mean([fit_predict(model, hp, Dr, tr, va, te, s, F)[0] for s in range(3)], 0)); idx.append(te)
    te = np.concatenate(idx); p = np.concatenate(preds).ravel()
    ts = (days[te].values[:, None] + np.arange(24).astype("timedelta64[h]")[None, :]).ravel()
    y = Y[te, :, ti].ravel()
    pd.DataFrame({"y": y, "pred": p}, index=pd.DatetimeIndex(ts, name="ts")).to_csv(OUT / f"{w}_{model}{tag}_{tgt}.csv.gz")
    json.dump(dict(hp=hp, val=bestv, trials=ntr, hpfrom=hpfrom, drop=list(drop), dev=dev, sec=round(time.time() - t0)), open(OUT / f"{w}_{model}{tag}_{tgt}_hp.json", "w"), indent=1)
    return f"{w} {model}{tag} {tgt} MAE {np.nanmean(np.abs(p - y)):.2f} val {bestv:.2f} {time.time() - t0:.0f}s"


def safe_task(*a):
    try: return task(*a)
    except Exception as e:
        import traceback; return f"FAILED {a[:3]}: {e!r}\n{traceback.format_exc()}"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--models", nargs="+", default=["tf", "lstm", "mlp", "patchci"])
    ap.add_argument("--targets", nargs="+", default=TARGETS); ap.add_argument("--windows", nargs="+", default=["main", "second"])
    ap.add_argument("--trials", type=int, default=30); ap.add_argument("--jobs", type=int, default=24); ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--hp-from", default=None, help="model name whose tuned *_hp.json to reuse (skips Optuna)")
    ap.add_argument("--tag", default=""); ap.add_argument("--device", default="cpu"); ap.add_argument("--drop", nargs="*", default=[])
    a = ap.parse_args()
    from joblib import Parallel, delayed
    jobs = [(m, t, w) for w in a.windows for m in a.models for t in a.targets]
    for r in Parallel(n_jobs=a.jobs, return_as="generator_unordered")(delayed(safe_task)(m, t, w, a.trials, a.threads, a.hp_from, a.tag, a.device, a.drop) for m, t, w in jobs):
        print(r, flush=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
