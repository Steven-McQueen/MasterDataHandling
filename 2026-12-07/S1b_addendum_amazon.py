"""
S1b. Addendum to S1, added on 2026-12-07 AFTER the S1 result had been seen
==========================================================================
S1 gave small upper p-values in Part 2 for the sets "C capitals" and "two of three". The main
test of the thesis has the same feature and traces it to one purchase (Amazon, 2026-04-17,
12) AddedChecks/A8 and A9). This addendum applies the same two readings to every S1 set:
the Praised group without that purchase (removed in every world), and with equal weights.
Not part of 0) Decisions.md; reported as post hoc.

Outputs: out/S1b_addendum_amazon.csv, out/S1b_addendum_amazon.txt
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _sc_common import R, P1, OUT, load_part2, shifted  # noqa: E402
from S1_own_posts import signals, ACCOUNT  # noqa: E402


def main():
    sig = signals()
    mentions, _ = P1.read_mentions()
    mentions["ID"] = mentions["ID"].astype(str)
    mt = mentions[mentions["User"] == ACCOUNT]
    sets = {"all @realDonaldTrump": sig["ID"], "A plain text": sig.loc[sig["A_plain"], "ID"],
            "B outside office hours": sig.loc[sig["B_offhours"], "ID"], "C capitals": sig.loc[sig["C_capitals"], "ID"],
            "two of three (combined)": sig.loc[sig["n_signals"] >= 2, "ID"], "fewer than two signals": sig.loc[sig["n_signals"] < 2, "ID"]}
    d = load_part2()
    p, tdays = d["p"], d["tdays"]
    A = p["amount_mid"].to_numpy(float)
    amzn = ((p["ticker"] == "AMZN") & (p["trade_date"] == pd.Timestamp("2026-04-17"))).to_numpy()
    assert amzn.sum() == 1
    rows = []
    for name, ids in sets.items():
        pidx = R.post_index(mt[mt["ID"].isin(set(ids))], d["lab_tickers"])
        recs = []
        for _, w in d["worlds"].iterrows():
            dates = shifted(p["trade_date"], w)
            i0 = R.day0_index(dates, tdays)
            day0, end = P1.windows(dates, tdays)
            lab = R.labels(pidx, R.first_post(pidx, d["tid"], day0, end))["praised"]
            mar = R.window_sum(d["cum"], d["trow"], i0)
            m = lab & ~amzn
            recs.append({"world": int(w["world"]), "amzn_in": bool(lab[amzn][0]),
                         "r_no": (A[m] * mar[m]).sum() / A[m].sum() if m.any() else np.nan,
                         "ew": mar[lab].mean() if lab.any() else np.nan})
        ws = pd.DataFrame(recs)
        real = ws[ws.world == 0].iloc[0]
        rec = {"set": name, "amazon_purchase_in_real_group": bool(real["amzn_in"])}
        for c in ["r_no", "ew"]:
            s = ws[c].dropna()
            pu, pl = float((s >= real[c]).mean()), float((s <= real[c]).mean())
            rec.update({f"{c}_real": real[c] * 100, f"{c}_shifted": ws.loc[ws.world != 0, c].mean() * 100,
                        f"{c}_p_upper": pu, f"{c}_p_two": min(1.0, 2 * min(pu, pl))})
        rows.append(rec)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "S1b_addendum_amazon.csv", index=False, float_format="%.6g")
    L = ["S1b. Addendum to S1 (post hoc, after the S1 result): Praised group of each set without the Amazon purchase of 2026-04-17, and with equal weights",
         f"{'set':<26}{'AMZN in':>8} | {'r real':>7}{'r shift':>8}{'p_up':>7}{'p_two':>7} | {'ew real':>8}{'ew shift':>9}{'p_up':>7}{'p_two':>7}",
         f"{'':<26}{'':>8} | {'without the Amazon purchase':<29} | {'equal weights (Amazon kept)':<31}"]
    for _, r in out.iterrows():
        L.append(f"{r['set']:<26}{str(r.amazon_purchase_in_real_group):>8} | {r.r_no_real:>7.2f}{r.r_no_shifted:>8.2f}{r.r_no_p_upper:>7.3f}{r.r_no_p_two:>7.3f} | "
                 f"{r.ew_real:>8.2f}{r.ew_shifted:>9.2f}{r.ew_p_upper:>7.3f}{r.ew_p_two:>7.3f}")
    (OUT / "S1b_addendum_amazon.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
