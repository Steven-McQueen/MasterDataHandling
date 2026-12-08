"""
S7. The relative reading of "1% over the index weight"
=======================================================
DESIGN: 0) Decisions.md, section S7 (written 2026-12-08 before this script was run).

Outputs: out/S7_relative_reading.csv, out/S7_relative_reading.txt, out/S7_purchase_flags.csv
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _sc_common import P1, OUT, THIN, load_part2, part1, part2, p1_row, p2_row  # noqa: E402
from S2_abnormal_positions import positions, index_weights  # noqa: E402

KS = [0.01, 0.25, 1.00]


def main():
    pos, _ = positions()
    total_run = pos.sum(axis=1)
    total_final = float(total_run.iloc[-1])
    p, _, _ = P1.read_purchases()
    days = pd.DatetimeIndex(sorted(p["trade_date"].unique()))
    iw, _ = index_weights(days, list(pos.columns))
    pos_d = pos.reindex(days)
    wr = pos_d.div(total_run.reindex(days), axis=0)
    wf = pos_d / total_final
    look = lambda df: np.array([df.at[d, t] if t in df.columns else np.nan for d, t in zip(p["trade_date"], p["ticker"])])
    p["w_index"] = look(iw)
    p["w_run"], p["w_final"] = look(wr), look(wf)
    p["w_day"] = p["amount_mid"] / p.groupby("trade_date")["amount_mid"].transform("sum")
    p.to_csv(OUT / "S7_purchase_flags.csv", index=False, float_format="%.8g")

    posts, _ = P1.read_mentions()
    d = load_part2()
    key = p.set_index(["ticker", "trade_date"])
    samp = d["p"].set_index(["ticker", "trade_date"]).index
    known = p["w_index"].notna().to_numpy()
    rows = []
    for ver in ["run", "final", "day"]:
        w = p[f"w_{ver}"].to_numpy()
        for k in KS:
            ab = known & (w >= (1 + k) * p["w_index"].to_numpy()) & (w > 0)
            for part, m1 in [("abnormal", ab), ("rest", known & ~ab)]:
                w1, _ = part1(posts, m1)
                m2 = pd.Series(m1, index=key.index).reindex(samp).to_numpy(bool)
                w2 = part2(d, posts, m2)
                rec = {"version": ver, "k": k, "part": part, "purchases": int(m1.sum()),
                       "companies": int(p.loc[m1, "ticker"].nunique()), "usd_m": float(p.loc[m1, "amount_mid"].sum() / 1e6),
                       "in_sample": int(m2.sum())}
                for g in ["praised", "any", "roasted"]:
                    real, mean, pu, pl = p1_row(w1, g)
                    rec.update({f"p1_{g}_real": real, f"p1_{g}_shifted": mean, f"p1_{g}_p_upper": pu, f"p1_{g}_p_lower": pl})
                real, sh, pu, pl, p2, nw = p2_row(w2)
                rec.update({"p2_n": int(real["n"]), "p2_usd_m": real["A"] / 1e6, "p2_r_real": real["r"] * 100,
                            "p2_r_shifted": sh["r"].mean() * 100, "p2_p_upper": pu, "p2_worlds_with_group": nw})
                rows.append(rec)
                print(ver, k, part, flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "S7_relative_reading.csv", index=False, float_format="%.6g")

    L = ["S7. The relative reading of 1% over the index weight | 13) SupervisorChecks/S7_relative_reading.py",
         f"Purchases: {len(p):,}; not classified (no index weight on the day): {int((~known).sum())}; outside the index (weight zero): {int((p['w_index'] == 0).sum())}", "",
         "Part 1: purchases followed by a direct mention, trading days 1-10, 500 worlds",
         f"{'version':<8}{'k':>6} {'part':<9}{'purch':>7}{'cos':>6}{'USD m':>8} | {'Praised':>8}{'shifted':>8}{'p_up':>7}{'p_lo':>7} | {'Roasted':>8}{'shifted':>8}{'p_up':>7}"]
    for _, r in out.iterrows():
        thin = " thin" if r.p1_praised_real < THIN else ""
        L.append(f"{r.version:<8}{r.k:>6.2f} {r.part:<9}{r.purchases:>7}{r.companies:>6}{r.usd_m:>8.1f} | {r.p1_praised_real:>8.0f}{r.p1_praised_shifted:>8.1f}{r.p1_praised_p_upper:>7.3f}{r.p1_praised_p_lower:>7.3f} | "
                 f"{r.p1_roasted_real:>8.0f}{r.p1_roasted_shifted:>8.1f}{r.p1_roasted_p_upper:>7.3f}{thin}")
    L += ["", "Part 2: Praised group within the subset, return per dollar %, midpoints, Part 2 sample",
          f"{'version':<8}{'k':>6} {'part':<9}{'sample':>7}{'n':>5}{'USD m':>8}{'r real':>8}{'r shift':>8}{'p_up':>7}{'worlds':>7}"]
    for _, r in out.iterrows():
        thin = " thin" if r.p2_n < THIN else ""
        L.append(f"{r.version:<8}{r.k:>6.2f} {r.part:<9}{r.in_sample:>7}{r.p2_n:>5}{r.p2_usd_m:>8.2f}{r.p2_r_real:>8.2f}{r.p2_r_shifted:>8.2f}{r.p2_p_upper:>7.3f}{r.p2_worlds_with_group:>7}{thin}")
    (OUT / "S7_relative_reading.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
