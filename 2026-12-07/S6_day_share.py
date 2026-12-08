"""
S6. Index deviation measured on each day's purchases
====================================================
DESIGN: 0) Decisions.md, section S6 (written 2026-12-08 before this script was run).

Outputs: out/S6_day_share.csv, out/S6_day_share.txt, out/S6_purchase_flags.csv
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _sc_common import P1, OUT, THIN, load_part2, part1, part2, p1_row, p2_row  # noqa: E402
from S2_abnormal_positions import index_weights  # noqa: E402

THETAS = [1.0, 2.0, 5.0]


def main():
    p, _, _ = P1.read_purchases()
    days = pd.DatetimeIndex(sorted(p["trade_date"].unique()))
    iw, common = index_weights(days, sorted(set(p["ticker"])))
    p["day_total"] = p.groupby("trade_date")["amount_mid"].transform("sum")
    p["day_n"] = p.groupby("trade_date")["ticker"].transform("size")
    p["day_share"] = p["amount_mid"] / p["day_total"]
    p["w_index"] = [iw.at[d, t] if t in iw.columns else np.nan for d, t in zip(p["trade_date"], p["ticker"])]
    p["active"] = (p["day_share"] - p["w_index"]) * 100
    p.to_csv(OUT / "S6_purchase_flags.csv", index=False, float_format="%.8g")
    posts, _ = P1.read_mentions()
    d = load_part2()
    key = pd.MultiIndex.from_frame(p[["ticker", "trade_date"]])
    samp = pd.MultiIndex.from_frame(d["p"][["ticker", "trade_date"]])
    rows = []
    for th in THETAS:
        for part, m1 in [("abnormal", (p["active"] >= th).to_numpy()), ("rest", (p["active"] < th).to_numpy())]:
            w1, _ = part1(posts, m1)
            m2 = pd.Series(m1, index=key).reindex(samp).to_numpy(bool)
            w2 = part2(d, posts, m2)
            rec = {"theta": th, "part": part, "purchases": int(m1.sum()), "companies": int(p.loc[m1, "ticker"].nunique()),
                   "days": int(p.loc[m1, "trade_date"].nunique()), "usd_m": float(p.loc[m1, "amount_mid"].sum() / 1e6),
                   "median_day_n": float(p.loc[m1, "day_n"].median()), "in_sample": int(m2.sum())}
            for k in ["praised", "any", "roasted"]:
                real, mean, pu, pl = p1_row(w1, k)
                rec.update({f"p1_{k}_real": real, f"p1_{k}_shifted": mean, f"p1_{k}_p_upper": pu, f"p1_{k}_p_lower": pl})
            real, sh, pu, pl, p2, nw = p2_row(w2)
            rec.update({"p2_n": int(real["n"]), "p2_n_shifted": sh["n"].mean(), "p2_usd_m": real["A"] / 1e6,
                        "p2_r_real": real["r"] * 100, "p2_r_shifted": sh["r"].mean() * 100, "p2_p_upper": pu, "p2_p_two": p2, "p2_worlds": nw})
            rows.append(rec)
            print(th, part, flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "S6_day_share.csv", index=False, float_format="%.6g")
    L = ["S6. Index deviation measured on each day's purchases | 13) SupervisorChecks/S6_day_share.py",
         f"Purchases: {len(p):,} on {len(days)} days; not classified (no index weight): {int(p['active'].isna().sum())}", "",
         "Part 1: purchases followed by a direct mention, all accounts, trading days 1-10, 500 worlds",
         f"{'theta':>6} {'part':<9}{'purch':>7}{'cos':>5}{'days':>5}{'USD m':>8}{'med/day':>8} | {'Praised':>8}{'shifted':>8}{'p_up':>7}{'p_lo':>7} | {'any':>5}{'shifted':>8}{'p_up':>7} | {'Roasted':>8}{'shifted':>8}{'p_up':>7}"]
    for _, r in out.iterrows():
        thin = " thin" if r.p1_praised_real < THIN else ""
        L.append(f"{r.theta:>6.1f} {r.part:<9}{r.purchases:>7}{r.companies:>5}{r.days:>5}{r.usd_m:>8.1f}{r.median_day_n:>8.0f} | {r.p1_praised_real:>8.0f}{r.p1_praised_shifted:>8.1f}{r.p1_praised_p_upper:>7.3f}{r.p1_praised_p_lower:>7.3f} | "
                 f"{r.p1_any_real:>5.0f}{r.p1_any_shifted:>8.1f}{r.p1_any_p_upper:>7.3f} | {r.p1_roasted_real:>8.0f}{r.p1_roasted_shifted:>8.1f}{r.p1_roasted_p_upper:>7.3f}{thin}")
    L += ["", "Part 2: Praised group within the subset, return per dollar %, midpoints, Part 2 sample",
          f"{'theta':>6} {'part':<9}{'sample':>7}{'n':>5}{'n shift':>8}{'USD m':>8}{'r real':>8}{'r shift':>8}{'p_up':>7}{'p_two':>7}{'worlds':>7}"]
    for _, r in out.iterrows():
        thin = " thin" if r.p2_n < THIN else ""
        L.append(f"{r.theta:>6.1f} {r.part:<9}{r.in_sample:>7}{r.p2_n:>5}{r.p2_n_shifted:>8.1f}{r.p2_usd_m:>8.2f}{r.p2_r_real:>8.2f}{r.p2_r_shifted:>8.2f}{r.p2_p_upper:>7.3f}{r.p2_p_two:>7.3f}{r.p2_worlds:>7}{thin}")
    (OUT / "S6_day_share.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
