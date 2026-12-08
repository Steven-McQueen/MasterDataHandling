"""
S4. Posts the President signs
=============================
DESIGN: 0) Decisions.md, section S4 (written 2026-12-08 before this script was run; proposed
by the co-author after the S1 results).

Outputs: out/S4_signed_posts.csv, out/S4_signed_posts.txt, out/S4_post_signatures.csv
"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _sc_common import R, P1, REPO, OUT, THIN, load_part2, part1, shifted, p1_row  # noqa: E402

POSTS_JSON = REPO / "1) SocialMedia" / "SocialMediaPosts.json"
ACCOUNT = "realDonaldTrump"
SIG_DJT = r"\bDJT\W*$"
SIG_FULL = r"DONALD\s+J\.?\s+TRUMP(?:,?\s+PRESIDENT\s+OF\s+THE\s+UNITED\s+STATES(?:\s+OF\s+AMERICA)?)?\W*$"


def signatures():
    posts = pd.DataFrame(json.load(open(POSTS_JSON, encoding="utf-8"))["posts"])
    t = posts[posts["User"] == ACCOUNT].copy()
    t["ID"] = t["ID"].astype(str)
    tx = t["text"].astype(str).str.replace(r"https?://\S+", " ", regex=True).str.strip()
    t["sig_djt"] = tx.str.contains(SIG_DJT, regex=True)
    t["sig_full"] = tx.str.contains(SIG_FULL, regex=True) & ~t["sig_djt"]
    t["signed"] = t["sig_djt"] | t["sig_full"]
    return t[["ID", "platform", "created_at", "sig_djt", "sig_full", "signed"]]


def part2_all(d, posts):
    p, tdays = d["p"], d["tdays"]
    A = p["amount_mid"].to_numpy(float)
    amzn = ((p["ticker"] == "AMZN") & (p["trade_date"] == pd.Timestamp("2026-04-17"))).to_numpy()
    assert amzn.sum() == 1
    pidx = R.post_index(posts, d["lab_tickers"])
    recs = []
    for _, w in d["worlds"].iterrows():
        dates = shifted(p["trade_date"], w)
        i0 = R.day0_index(dates, tdays)
        day0, end = P1.windows(dates, tdays)
        lab = (R.labels(pidx, R.first_post(pidx, d["tid"], day0, end))["praised"] if len(pidx["key"]) else np.zeros(len(p), bool))
        mar = R.window_sum(d["cum"], d["trow"], i0)
        m = lab & ~amzn
        recs.append({"world": int(w["world"]), "n": int(lab.sum()), "A": float(A[lab].sum()), "amzn_in": bool(lab[amzn][0]),
                     "r": (A[lab] * mar[lab]).sum() / A[lab].sum() if lab.any() else np.nan,
                     "r_no": (A[m] * mar[m]).sum() / A[m].sum() if m.any() else np.nan,
                     "ew": mar[lab].mean() if lab.any() else np.nan})
    return pd.DataFrame(recs)


def pv(ws, c):
    real = ws.loc[ws.world == 0, c].iloc[0]
    s = ws[c].dropna()
    mean = ws.loc[ws.world != 0, c].mean()
    if np.isnan(real):
        return real, mean, np.nan, np.nan, len(s)
    pu, pl = float((s >= real).mean()), float((s <= real).mean())
    return real, mean, pu, min(1.0, 2 * min(pu, pl)), len(s)


def main():
    sig = signatures()
    sig.to_csv(OUT / "S4_post_signatures.csv", index=False)
    mentions, _ = P1.read_mentions()
    mentions["ID"] = mentions["ID"].astype(str)
    mt = mentions[mentions["User"] == ACCOUNT]
    sets = {"signed (either form), main": sig.loc[sig["signed"], "ID"], "signed 'DJT'": sig.loc[sig["sig_djt"], "ID"],
            "signed 'DONALD J. TRUMP'": sig.loc[sig["sig_full"], "ID"], "not signed": sig.loc[~sig["signed"], "ID"],
            "all @realDonaldTrump": sig["ID"]}
    d = load_part2()
    rows = []
    for name, ids in sets.items():
        sub = mt[mt["ID"].isin(set(ids))]
        direct = sub[sub["reference_type"] == "direct"].drop_duplicates(["ID", "ticker"])
        w1, _ = part1(sub)
        w2 = part2_all(d, sub)
        real2 = w2[w2.world == 0].iloc[0]
        rec = {"set": name, "posts": len(ids), "direct_refs": len(direct), "praised_refs": int((direct["sentiment"] >= 0.5).sum()),
               "roasted_refs": int((direct["sentiment"] <= -0.5).sum()), "companies": int(direct["ticker"].nunique()),
               "p2_n": int(real2["n"]), "p2_n_shifted": w2.loc[w2.world != 0, "n"].mean(), "p2_usd_m": real2["A"] / 1e6,
               "amazon_in_real_group": bool(real2["amzn_in"])}
        for k in ["praised", "any", "roasted"]:
            real, mean, pu, pl = p1_row(w1, k)
            rec.update({f"p1_{k}_real": real, f"p1_{k}_shifted": mean, f"p1_{k}_p_upper": pu, f"p1_{k}_p_lower": pl})
        for c in ["r", "r_no", "ew"]:
            real, mean, pu, p2, nw = pv(w2, c)
            rec.update({f"{c}_real": real * 100, f"{c}_shifted": mean * 100, f"{c}_p_upper": pu, f"{c}_p_two": p2, f"{c}_worlds": nw})
        rows.append(rec)
        print(name, flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "S4_signed_posts.csv", index=False, float_format="%.6g")
    L = ["S4. Posts the President signs | 13) SupervisorChecks/S4_signed_posts.py",
         f"Posts of @{ACCOUNT}: {len(sig):,}; ending with DJT {int(sig.sig_djt.sum()):,}; ending with DONALD J. TRUMP {int(sig.sig_full.sum()):,}; signed {int(sig.signed.sum()):,}", "",
         "Part 1: purchases followed by a direct mention from the set, trading days 1-10, 18,398 purchases, 500 worlds",
         f"{'set':<28}{'posts':>6}{'refs':>5}{'cos':>5}{'prsd':>5}{'rstd':>5} | {'Praised':>8}{'shifted':>8}{'p_up':>7}{'p_lo':>7} | {'any':>5}{'shifted':>8}{'p_up':>7} | {'Roasted':>8}{'shifted':>8}{'p_up':>7}"]
    for _, r in out.iterrows():
        thin = " thin" if r.p1_praised_real < THIN else ""
        L.append(f"{r['set']:<28}{r.posts:>6}{r.direct_refs:>5}{r.companies:>5}{r.praised_refs:>5}{r.roasted_refs:>5} | {r.p1_praised_real:>8.0f}{r.p1_praised_shifted:>8.1f}{r.p1_praised_p_upper:>7.3f}{r.p1_praised_p_lower:>7.3f} | "
                 f"{r.p1_any_real:>5.0f}{r.p1_any_shifted:>8.1f}{r.p1_any_p_upper:>7.3f} | {r.p1_roasted_real:>8.0f}{r.p1_roasted_shifted:>8.1f}{r.p1_roasted_p_upper:>7.3f}{thin}")
    L += ["", "Part 2: Praised group formed from the set's posts only, market-adjusted return over trading days 1-10, %, Part 2 sample",
          f"{'set':<28}{'n':>4}{'n shift':>8}{'USD m':>7}{'AMZN':>6} | {'per $':>7}{'shift':>7}{'p_up':>7} | {'no AMZN':>8}{'shift':>7}{'p_up':>7} | {'eq. w.':>7}{'shift':>7}{'p_up':>7}{'worlds':>7}"]
    for _, r in out.iterrows():
        thin = " thin" if r.p2_n < THIN else ""
        L.append(f"{r['set']:<28}{r.p2_n:>4}{r.p2_n_shifted:>8.1f}{r.p2_usd_m:>7.2f}{str(r.amazon_in_real_group):>6} | {r.r_real:>7.2f}{r.r_shifted:>7.2f}{r.r_p_upper:>7.3f} | "
                 f"{r.r_no_real:>8.2f}{r.r_no_shifted:>7.2f}{r.r_no_p_upper:>7.3f} | {r.ew_real:>7.2f}{r.ew_shifted:>7.2f}{r.ew_p_upper:>7.3f}{r.r_worlds:>7.0f}{thin}")
    (OUT / "S4_signed_posts.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
