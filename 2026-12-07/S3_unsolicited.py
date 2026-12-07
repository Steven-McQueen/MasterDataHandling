"""
S3. Purchases marked "unsolicited"
==================================
DESIGN: 0) Decisions.md, section S3 (written 2026-12-07 before this script was run; proposed
by the co-author after all main results and after S1 and S2).

Outputs: out/S3_unsolicited.csv, out/S3_unsolicited.txt, out/S3_purchase_flags.csv
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _sc_common import R, P1, REPO, OUT, THIN, load_part2, part1, shifted, p1_row  # noqa: E402

TRADES_XLSX = REPO / "2) Trades" / "Trump_trades_2025_2026.xlsx"
Q1 = ("2026-01-01", "2026-03-31")


def flags():
    x = pd.read_excel(TRADES_XLSX, sheet_name="Purchases")
    name = x["Company"].astype(str).str.upper()
    x["u"] = name.str.contains("UNSOLICITED")
    x["s"] = name.str.contains("SOLICITED ORDER") & ~x["u"]
    x["ticker"] = x["ticker"].astype(str).str.strip()
    x["trade_date"] = pd.to_datetime(x["trade_date"])
    g = x.groupby(["ticker", "trade_date"]).agg(lots=("u", "size"), u_lots=("u", "sum"), s_lots=("s", "sum")).reset_index()
    return g, int(x["u"].sum()), int(x["s"].sum())


def part2_both(d, mask):
    p, tdays = d["p"], d["tdays"]
    A = p["amount_mid"].to_numpy(float)
    recs = []
    for _, w in d["worlds"].iterrows():
        dates = shifted(p["trade_date"], w)
        i0 = R.day0_index(dates, tdays)
        day0, end = P1.windows(dates, tdays)
        lab = R.labels(d["pidx"], R.first_post(d["pidx"], d["tid"], day0, end))["praised"] & mask
        mar = R.window_sum(d["cum"], d["trow"], i0)
        a = A[lab].sum()
        recs.append({"world": int(w["world"]), "n": int(lab.sum()), "A": float(a),
                     "r": (A[lab] * mar[lab]).sum() / a if a > 0 else np.nan,
                     "ew": mar[lab].mean() if lab.any() else np.nan,
                     "r_all": (A[mask] * mar[mask]).sum() / A[mask].sum(), "ew_all": mar[mask].mean()})
    return pd.DataFrame(recs)


def pv(ws, c):
    real = ws.loc[ws.world == 0, c].iloc[0]
    s = ws[c].dropna()
    if np.isnan(real):
        return real, ws.loc[ws.world != 0, c].mean(), np.nan, np.nan, len(s)
    pu, pl = float((s >= real).mean()), float((s <= real).mean())
    return real, ws.loc[ws.world != 0, c].mean(), pu, min(1.0, 2 * min(pu, pl)), len(s)


def main():
    g, n_u_lots, n_s_lots = flags()
    g.to_csv(OUT / "S3_purchase_flags.csv", index=False)
    key = g.set_index(["ticker", "trade_date"])
    p, _, _ = P1.read_purchases()
    idx = pd.MultiIndex.from_frame(p[["ticker", "trade_date"]])
    u = key["u_lots"].reindex(idx).fillna(0).to_numpy() > 0
    inq = ((p["trade_date"] >= Q1[0]) & (p["trade_date"] <= Q1[1])).to_numpy()
    subsets = {"unsolicited": u, "other purchases, Jan-Mar 2026": inq & ~u}
    posts, _ = P1.read_mentions()
    d = load_part2()
    idx2 = pd.MultiIndex.from_frame(d["p"][["ticker", "trade_date"]])
    rows = []
    for name, m1 in subsets.items():
        w1, _ = part1(posts, m1)
        m2 = pd.Series(m1, index=idx).reindex(idx2).to_numpy(bool)
        w2 = part2_both(d, m2)
        rec = {"subset": name, "purchases": int(m1.sum()), "companies": int(p.loc[m1, "ticker"].nunique()),
               "days": int(p.loc[m1, "trade_date"].nunique()), "usd_m": float(p.loc[m1, "amount_mid"].sum() / 1e6), "in_sample": int(m2.sum())}
        for k in ["praised", "any", "roasted"]:
            real, mean, pu, pl = p1_row(w1, k)
            rec.update({f"p1_{k}_real": real, f"p1_{k}_shifted": mean, f"p1_{k}_p_upper": pu, f"p1_{k}_p_lower": pl})
        for c in ["r", "ew", "r_all", "ew_all"]:
            real, mean, pu, p2, nw = pv(w2, c)
            rec.update({f"{c}_real": real * 100, f"{c}_shifted": mean * 100, f"{c}_p_upper": pu, f"{c}_p_two": p2, f"{c}_worlds": nw})
        real = w2[w2.world == 0].iloc[0]
        rec.update({"p2_n": int(real["n"]), "p2_n_shifted": w2.loc[w2.world != 0, "n"].mean(), "p2_usd_m": real["A"] / 1e6})
        rows.append(rec)
        print(name, flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "S3_unsolicited.csv", index=False, float_format="%.6g")
    um = p[u]
    L = ["S3. Purchases marked 'unsolicited' | 13) SupervisorChecks/S3_unsolicited.py",
         f"Purchase lots with UNSOLICITED: {n_u_lots}; with SOLICITED ORDER DISCRETION EXERCISED: {n_s_lots} (sheet Purchases, 19,505 lots)",
         f"Unsolicited purchases (company-days): {int(u.sum())}, of which {int(((key['u_lots'] > 0) & (key['u_lots'] < key['lots'])).sum())} also hold an unmarked lot",
         "By day: " + ", ".join(f"{k:%Y-%m-%d} {v}" for k, v in um["trade_date"].value_counts().sort_index().items()), "",
         "Part 1: purchases followed by a direct mention, all accounts, trading days 1-10, 500 worlds",
         f"{'subset':<32}{'purch':>6}{'cos':>5}{'days':>5}{'USD m':>7} | {'Praised':>8}{'shifted':>8}{'p_up':>7}{'p_lo':>7} | {'any':>5}{'shifted':>8}{'p_up':>7} | {'Roasted':>8}{'shifted':>8}{'p_up':>7}"]
    for _, r in out.iterrows():
        thin = " thin" if r.p1_praised_real < THIN else ""
        L.append(f"{r.subset:<32}{r.purchases:>6}{r.companies:>5}{r.days:>5}{r.usd_m:>7.1f} | {r.p1_praised_real:>8.0f}{r.p1_praised_shifted:>8.1f}{r.p1_praised_p_upper:>7.3f}{r.p1_praised_p_lower:>7.3f} | "
                 f"{r.p1_any_real:>5.0f}{r.p1_any_shifted:>8.1f}{r.p1_any_p_upper:>7.3f} | {r.p1_roasted_real:>8.0f}{r.p1_roasted_shifted:>8.1f}{r.p1_roasted_p_upper:>7.3f}{thin}")
    L += ["", "Part 2, market-adjusted return over trading days 1-10, %, Part 2 sample (p_up = share of worlds at least as large)",
          f"{'subset':<32}{'statistic':<34}{'n':>6}{'real':>8}{'shifted':>9}{'p_up':>7}{'p_two':>7}{'worlds':>7}"]
    for _, r in out.iterrows():
        for c, lab, n in [("r", "Praised group, per dollar", r.p2_n), ("ew", "Praised group, equal weights", r.p2_n),
                          ("r_all", "all of the subset, per dollar", r.in_sample), ("ew_all", "all of the subset, equal weights", r.in_sample)]:
            thin = " thin" if c in ("r", "ew") and r.p2_n < THIN else ""
            L.append(f"{r.subset:<32}{lab:<34}{n:>6.0f}{r[c + '_real']:>8.2f}{r[c + '_shifted']:>9.2f}{r[c + '_p_upper']:>7.3f}{r[c + '_p_two']:>7.3f}{r[c + '_worlds']:>7.0f}{thin}")
    (OUT / "S3_unsolicited.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
