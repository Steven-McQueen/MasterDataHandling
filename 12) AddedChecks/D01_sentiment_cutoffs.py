"""
D01. Sentiment cut-offs of +-0.3 and +-0.7 for Parts 1 and 2 (Check 18 in the thesis)
======================================================================================
DESIGN (added check, 2026-12-17; decided by the authors on 17 Dec, after the main results)
- What changes: the cut-off that makes a direct mention Praised (sentiment >= c) or Roasted
  (sentiment <= -c), with c = 0.3 and c = 0.7 beside the main c = 0.5. Nothing else changes:
  same 500 worlds, window trading days 1-10, market-adjusted returns, midpoint amounts, the
  first direct post in the window decides the Part 2 label, groups formed again in every world.
- Part 1: the counts at +-0.3 and +-0.7 and with all reference types (direct, brand and
  executive mentions) were already computed by 8) Part1_Timing (outcomes direct_pos30,
  direct_pos70, direct_neg30, direct_neg70, alltypes_pos50, alltypes_neg50); they are read
  from 8) Part1_Timing/2) Inference/inference.csv, not recomputed.
- Part 2: return per dollar of Praised and Roasted, the equally weighted mean of Praised, Praised
  without the Amazon purchase of 2026-04-17, and the gaps Praised - Roasted, Praised - No post
  and Praised - All, at each cut-off, real against the shifted worlds; p_upper, p_lower and the
  two-sided p (the repo's rule for Part 2). Part 2 had been run at +-0.5 only.
- Also reported: the distribution of the sentiment scores of the direct mentions (the scale is
  coarse, so +-0.3 and +-0.5 select almost the same mentions) and the score of the post that
  makes the Amazon purchase of 2026-04-17 Praised.
- First, the script recomputes Part 2 at +-0.5 and checks that it reproduces
  9) Part2_Returns/2) Inference/inference.csv and out/A8_leave_out_amazon.csv.
- The Part 2 numbers were first computed the same day with an uncommitted driver that called the
  same settings functions; this script reproduces them.
OUTPUT: out/D01_sentiment_cutoffs.csv, out/D01_sentiment_cutoffs.txt
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import loop_common as C

CUTOFFS = [0.3, 0.5, 0.7]
AMZN_DATE = pd.Timestamp("2026-04-17")
PART1_ROWS = {  # cut-off or variation -> (Praised outcome, Roasted outcome) in Part 1's inference.csv
    "+-0.3": ("direct_pos30", "direct_neg30"),
    "+-0.5 (main)": ("direct_pos50", "direct_neg50"),
    "+-0.7": ("direct_pos70", "direct_neg70"),
    "all reference types, +-0.5": ("alltypes_pos50", "alltypes_neg50"),
}


def part2_at(d, cut, amzn):
    C.S.PRAISED_AT, C.S.ROASTED_AT = cut, -cut
    ws = C.part2_world_table(d)
    ws_loo = C.part2_world_table(d, subset=~amzn)
    ws["praised_no_amzn|r"] = ws_loo["praised|r"]
    ws["praised_no_amzn|n"] = ws_loo["praised|n"]
    ws["gap_praised_roasted|r"] = ws["praised|r"] - ws["roasted|r"]
    ws["gap_praised_nopost|r"] = ws["praised|r"] - ws["no_post|r"]
    ws["gap_praised_all|r"] = ws["praised|r"] - ws["all|r"]
    real, sh = ws[ws.world == 0].iloc[0], ws[ws.world != 0]
    stats = [("Praised", "praised|r", "praised|n"), ("Praised, equal weights", "praised|ew", "praised|n"),
             ("Praised, without AMZN 2026-04-17", "praised_no_amzn|r", "praised_no_amzn|n"),
             ("Roasted", "roasted|r", "roasted|n"), ("Praised - Roasted", "gap_praised_roasted|r", None),
             ("Praised - No post", "gap_praised_nopost|r", None), ("Praised - All", "gap_praised_all|r", None)]
    out = []
    for name, c, n in stats:
        pu, pl, p2 = C.pvals(ws[c], real[c])
        out.append({"part": 2, "cutoff": cut, "statistic": name,
                    "n_real": real[n] if n else np.nan, "n_mean_shifted": sh[n].mean() if n else np.nan,
                    "real": real[c], "mean_shifted": sh[c].mean(), "delta": real[c] - sh[c].mean(),
                    "p_upper": pu, "p_lower": pl, "p_two": p2, "n_worlds": len(ws)})
    return pd.DataFrame(out)


def main():
    d = C.load_part2()
    p = d["p"]
    amzn = ((p["ticker"] == "AMZN") & (p["trade_date"] == AMZN_DATE)).to_numpy()
    assert amzn.sum() == 1, "the Amazon purchase of 2026-04-17 must be exactly one row"
    main_cut = (C.S.PRAISED_AT, C.S.ROASTED_AT)
    try:
        p2 = pd.concat([part2_at(d, c, amzn) for c in CUTOFFS], ignore_index=True)
    finally:
        C.S.PRAISED_AT, C.S.ROASTED_AT = main_cut

    # reproduction checks at +-0.5
    chk = []
    inf = pd.read_csv(C.REPO / "9) Part2_Returns" / "2) Inference" / "inference.csv")
    for g, name in (("praised", "Praised"), ("roasted", "Roasted")):
        a = p2.query("cutoff == 0.5 and statistic == @name").iloc[0]
        b = inf.query("group == @g").iloc[0]
        ok = np.isclose(a["real"], b["r_real"]) and np.isclose(a["mean_shifted"], b["r_mean_shifted"]) and np.isclose(a["p_two"], b["p_two"])
        chk.append(f"+-0.5 reproduces 9) Part2_Returns inference.csv for {g}: {'OK' if ok else 'MISMATCH'}")
    a8 = C.OUT / "A8_leave_out_amazon.csv"
    if a8.exists():
        b = pd.read_csv(a8).query("sample == 'without AMZN 2026-04-17' and group == 'praised'").iloc[0]
        a = p2.query("cutoff == 0.5 and statistic == 'Praised, without AMZN 2026-04-17'").iloc[0]
        ok = np.isclose(a["real"], b["r_real"]) and np.isclose(a["p_two"], b["p_two"])
        chk.append(f"+-0.5 without Amazon reproduces out/A8_leave_out_amazon.csv: {'OK' if ok else 'MISMATCH'}")

    # Part 1 rows, read from the stored Part 1 output
    p1inf = pd.read_csv(C.REPO / "8) Part1_Timing" / "2) Inference" / "inference.csv").query("count == 'purchase_hits'")
    p1 = []
    for label, (pos, neg) in PART1_ROWS.items():
        for tone, o in (("Praised", pos), ("Roasted", neg)):
            r = p1inf.query("outcome == @o").iloc[0]
            p1.append({"part": 1, "cutoff": label, "statistic": f"{tone} hits ({o})", "n_real": np.nan,
                       "n_mean_shifted": np.nan, "real": r["real"], "mean_shifted": r["mean_shifted"],
                       "delta": r["real"] - r["mean_shifted"], "p_upper": r["p_upper"], "p_lower": r["p_lower"],
                       "p_two": min(1.0, 2 * min(r["p_upper"], r["p_lower"])), "n_worlds": int(r["n_worlds"])})
    p1 = pd.DataFrame(p1)

    # score distribution of the direct mentions, and the Amazon post
    direct = C.P1.outcome_rows(d["posts"], "direct_any")
    dist = direct["sentiment"].value_counts().sort_index()
    am = d["pidx"]["rows"]
    am = am[(am["ticker"] == "AMZN") & (am["date"] > AMZN_DATE) & (am["date"] <= AMZN_DATE + pd.Timedelta(days=18))]
    first_am = am.sort_values("ts").iloc[0]

    res = pd.concat([p1, p2], ignore_index=True)
    res.to_csv(C.OUT / "D01_sentiment_cutoffs.csv", index=False, float_format="%.6g")

    lines = ["D01. Sentiment cut-offs of +-0.3 and +-0.7 for Parts 1 and 2 (Check 18)", "", "Checks:"]
    lines += ["  " + c for c in chk] + ["",
              f"Sentiment scores of the {len(direct):,} direct mentions (all accounts):"]
    lines += [f"  {s:+.1f}: {n:5d}" for s, n in dist.items()]
    lines += [f"  between 0.3 and 0.5 (exclusive): {int(((direct['sentiment'] > 0.3) & (direct['sentiment'] < 0.5)).sum())}; "
              f"at 0.5 or above: {int((direct['sentiment'] >= 0.5).sum())}, of which exactly 0.5: {int((direct['sentiment'] == 0.5).sum())}", "",
              f"First direct post about AMZN after the purchase of {AMZN_DATE:%Y-%m-%d}: {first_am['date']:%Y-%m-%d}, "
              f"@{first_am['User']}, sentiment {first_am['sentiment']:+.1f}", "",
              "Part 1, purchase hits (read from 8) Part1_Timing/2) Inference/inference.csv):",
              f"  {'variation':28s} {'statistic':30s} {'real':>6s} {'shifted':>8s} {'p_upper':>8s} {'p_lower':>8s}"]
    for r in p1.itertuples():
        lines.append(f"  {r.cutoff:28s} {r.statistic:30s} {r.real:6.0f} {r.mean_shifted:8.1f} {r.p_upper:8.3f} {r.p_lower:8.3f}")
    lines += ["", "Part 2, return per dollar over trading days 1-10 (%):",
              f"  {'cut-off':7s} {'statistic':34s} {'n':>5s} {'n luck':>7s} {'real':>7s} {'shifted':>8s} {'delta':>7s} {'p_upper':>8s} {'p_lower':>8s} {'p_two':>6s}"]
    for r in p2.itertuples():
        n = "" if np.isnan(r.n_real) else f"{int(r.n_real):5d}"
        nl = "" if np.isnan(r.n_mean_shifted) else f"{r.n_mean_shifted:7.1f}"
        lines.append(f"  +-{r.cutoff:<5.1f} {r.statistic:34s} {n:>5s} {nl:>7s} {100 * r.real:7.2f} {100 * r.mean_shifted:8.2f} "
                     f"{100 * r.delta:+7.2f} {r.p_upper:8.3f} {r.p_lower:8.3f} {r.p_two:6.3f}")
    (C.OUT / "D01_sentiment_cutoffs.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
