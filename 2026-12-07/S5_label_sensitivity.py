"""
S5. One-at-a-time sensitivity of S1 and S4 to sentiment cut-off, relevance and confidence
=========================================================================================
DESIGN: 0) Decisions.md, section S5 (grid written 2026-12-08 before the run; a sensitivity
check made after the S1 to S4 results were known).

Outputs: out/S5_label_sensitivity.csv, out/S5_label_sensitivity.txt
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _sc_common import P1, OUT, THIN, load_part2, part1, p1_row  # noqa: E402
from S1_own_posts import signals  # noqa: E402
from S4_signed_posts import signatures, part2_all, pv, ACCOUNT  # noqa: E402

SPECS = [("base", 0.5, 0.0, 0.0), ("sentiment 0.3", 0.3, 0.0, 0.0), ("sentiment 0.7", 0.7, 0.0, 0.0), ("sentiment 1.0", 1.0, 0.0, 0.0),
         ("relevance >= 0.3", 0.5, 0.3, 0.0), ("relevance >= 0.5", 0.5, 0.5, 0.0), ("relevance >= 0.7", 0.5, 0.7, 0.0),
         ("confidence >= 0.7", 0.5, 0.0, 0.7), ("confidence >= 0.8", 0.5, 0.0, 0.8), ("confidence >= 0.9", 0.5, 0.0, 0.9)]


def respec(posts, cut, rel, conf):
    """Rows below a floor are dropped; the sentiment is recoded to +1 / 0 / -1 at the cut-off,
    so that the standard Praised (>= 0.5) and Roasted (<= -0.5) rules apply the new cut-off."""
    q = posts[(posts["relevance"] >= rel) & (posts["confidence"] >= conf)].copy()
    s = q["sentiment"].to_numpy(float)
    q["sentiment"] = np.where(s >= cut - 1e-9, 1.0, np.where(s <= -cut + 1e-9, -1.0, 0.0))
    return q


def main():
    mentions, _ = P1.read_mentions()
    mentions["ID"] = mentions["ID"].astype(str)
    sg, s1 = signatures(), signals()
    mt = mentions[mentions["User"] == ACCOUNT]
    sets = {"signed (S4 main)": mt[mt["ID"].isin(set(sg.loc[sg["signed"], "ID"]))],
            "signed 'DJT'": mt[mt["ID"].isin(set(sg.loc[sg["sig_djt"], "ID"]))],
            "two of three (S1)": mt[mt["ID"].isin(set(s1.loc[s1["n_signals"] >= 2, "ID"]))],
            "all @realDonaldTrump": mt, "all three accounts": mentions}
    d = load_part2()
    rows = []
    for sname, sub in sets.items():
        for spec, cut, rel, conf in SPECS:
            q = respec(sub, cut, rel, conf)
            w1, _ = part1(q)
            w2 = part2_all(d, q)
            rec = {"set": sname, "spec": spec, "direct_refs": int((q["reference_type"] == "direct").sum())}
            for k in ["praised", "roasted"]:
                real, mean, pu, pl = p1_row(w1, k)
                rec.update({f"{k}_real": real, f"{k}_shifted": mean, f"{k}_p_upper": pu, f"{k}_p_lower": pl})
            for c in ["r", "r_no"]:
                real, mean, pu, p2, nw = pv(w2, c)
                rec.update({f"{c}_real": real * 100, f"{c}_shifted": mean * 100, f"{c}_p_upper": pu})
            rec["p2_n"] = int(w2.loc[w2.world == 0, "n"].iloc[0])
            rows.append(rec)
        print(sname, flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "S5_label_sensitivity.csv", index=False, float_format="%.6g")
    L = ["S5. One-at-a-time sensitivity to sentiment cut-off, relevance and confidence | 13) SupervisorChecks/S5_label_sensitivity.py",
         "Part 1 hits real against shifted mean (500 worlds); Part 2 Praised group return per dollar %, with and without the Amazon purchase of 2026-04-17", "",
         f"{'set':<22}{'spec':<19}{'refs':>5} | {'Praised':>8}{'shift':>7}{'p_up':>7}{'p_lo':>7} | {'Roasted':>8}{'shift':>7}{'p_up':>7} | {'n':>4}{'r':>7}{'shift':>7}{'p_up':>7} | {'no AMZN':>8}{'shift':>7}{'p_up':>7}"]
    for _, r in out.iterrows():
        thin = (" P-thin" if r.praised_real < THIN else "") + (" R-thin" if r.roasted_real < THIN else "")
        L.append(f"{r['set']:<22}{r.spec:<19}{r.direct_refs:>5} | {r.praised_real:>8.0f}{r.praised_shifted:>7.1f}{r.praised_p_upper:>7.3f}{r.praised_p_lower:>7.3f} | "
                 f"{r.roasted_real:>8.0f}{r.roasted_shifted:>7.1f}{r.roasted_p_upper:>7.3f} | {r.p2_n:>4}{r.r_real:>7.2f}{r.r_shifted:>7.2f}{r.r_p_upper:>7.3f} | {r.r_no_real:>8.2f}{r.r_no_shifted:>7.2f}{r.r_no_p_upper:>7.3f}{thin}")
        if r.spec == SPECS[-1][0]:
            L.append("")
    (OUT / "S5_label_sensitivity.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
