"""
Shared helpers for the supervisor checks (13) SupervisorChecks/). No new rule is defined here:
the functions run the Part 1 count and the Part 2 return test of Steps 8 and 9 on a subset of
the posts or of the purchases, in all worlds, through 12) AddedChecks/_common.py.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(REPO / "12) AddedChecks"))
from _common import R, P1, load_part2, part1_count_cums, shifted, pvals  # noqa: E402

P1_OUTCOMES = {"praised": "direct_pos50", "any": "direct_any", "roasted": "direct_neg50"}
THIN = 30


def part1(posts, purchase_mask=None):
    """Part 1 purchase hits per world for Praised / any / Roasted direct mentions in `posts`.
    purchase_mask: boolean array over P1.read_purchases() rows (None = all purchases)."""
    p, _, _ = P1.read_purchases()
    if purchase_mask is not None:
        p = p[purchase_mask].reset_index(drop=True)
    tdays, worlds = P1.trading_days(), P1.read_worlds()
    tickers = sorted(set(p["ticker"]))
    tid = pd.Index(tickers).get_indexer(p["ticker"])
    cums, cdays = part1_count_cums(posts, tickers, list(P1_OUTCOMES.values()))
    recs = []
    for _, w in worlds.iterrows():
        day0, end = P1.windows(shifted(p["trade_date"], w), tdays)
        rec = {"world": int(w["world"])}
        for k, name in P1_OUTCOMES.items():
            rec[k] = int((P1.window_counts(cums[name], tid, day0, end, cdays) > 0).sum())
        recs.append(rec)
    return pd.DataFrame(recs), len(p)


def part2(d, posts, purchase_mask=None):
    """Part 2 Praised group (first direct mention of `posts` in the window) per world.
    d = load_part2(); purchase_mask over d['p'] rows (None = all sample purchases)."""
    p, tdays = d["p"], d["tdays"]
    A = p["amount_mid"].to_numpy(float)
    keep = np.ones(len(p), bool) if purchase_mask is None else np.asarray(purchase_mask, bool)
    pidx = R.post_index(posts, d["lab_tickers"])
    recs = []
    for _, w in d["worlds"].iterrows():
        dates = shifted(p["trade_date"], w)
        i0 = R.day0_index(dates, tdays)
        day0, end = P1.windows(dates, tdays)
        if len(pidx["key"]):
            lab = R.labels(pidx, R.first_post(pidx, d["tid"], day0, end))["praised"] & keep
        else:
            lab = np.zeros(len(p), bool)
        mar = R.window_sum(d["cum"], d["trow"], i0)
        a = A[lab].sum()
        recs.append({"world": int(w["world"]), "n": int(lab.sum()), "A": float(a),
                     "r": float((A[lab] * mar[lab]).sum() / a) if a > 0 else np.nan})
    return pd.DataFrame(recs)


def p1_row(ws, k):
    real = ws.loc[ws.world == 0, k].iloc[0]
    sh = ws.loc[ws.world != 0, k]
    pu, pl, _ = pvals(ws[k], real)
    return real, sh.mean(), pu, pl


def p2_row(ws):
    real = ws[ws.world == 0].iloc[0]
    sh = ws[ws.world != 0]
    ok = ws["r"].notna()
    if np.isnan(real["r"]):
        return real, sh, np.nan, np.nan, np.nan, int(ok.sum())
    s = ws.loc[ok, "r"]
    pu, pl = float((s >= real["r"]).mean()), float((s <= real["r"]).mean())
    return real, sh, pu, pl, min(1.0, 2 * min(pu, pl)), int(ok.sum())
