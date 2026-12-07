"""
S1. Posts likely written by the President himself
=================================================
DESIGN: 0) Decisions.md, section S1 (written 2026-12-07 before this script was run; a check
proposed by the supervisor on 2026-12-04, after all main results).

Outputs: out/S1_own_posts.csv, out/S1_own_posts.txt, out/S1_post_signals.csv
"""
import json
import re
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _sc_common import R, P1, REPO, OUT, THIN, load_part2, part1, part2, p1_row, p2_row  # noqa: E402

POSTS_JSON = REPO / "1) SocialMedia" / "SocialMediaPosts.json"
ACCOUNT = "realDonaldTrump"
CAPS_WORDS, CAPS_LEN = 3, 4
OFFICE = (9, 17)                                  # weekday office hours, US Eastern: 09:00 to 16:59


def truthy(x):
    return str(x).strip().lower() == "true"


def has_links(x):
    if isinstance(x, (list, tuple)):
        return len(x) > 0
    return str(x).strip() not in ("", "[]", "None", "nan")


def signals():
    posts = pd.DataFrame(json.load(open(POSTS_JSON, encoding="utf-8"))["posts"])
    t = posts[posts["User"] == ACCOUNT].copy()
    t["ID"] = t["ID"].astype(str)
    local = pd.to_datetime(t["created_at"], utc=True).dt.tz_convert(P1.POST_TZ)
    clean = t["text"].astype(str).str.replace(r"https?://\S+|@\w+", " ", regex=True)
    caps = clean.apply(lambda s: sum(1 for w in re.findall(r"[A-Za-z]+", s) if len(w) >= CAPS_LEN and w.isupper()))
    t["A_plain"] = ~t["links"].apply(has_links) & ~t["has_media"].apply(truthy) & ~t["is_retweet"].apply(truthy) & ~t["is_quote"].apply(truthy)
    t["B_offhours"] = (local.dt.dayofweek >= 5) | (local.dt.hour < OFFICE[0]) | (local.dt.hour >= OFFICE[1])
    t["C_capitals"] = caps >= CAPS_WORDS
    t["n_signals"] = t[["A_plain", "B_offhours", "C_capitals"]].sum(axis=1)
    return t[["ID", "platform", "created_at", "A_plain", "B_offhours", "C_capitals", "n_signals"]]


def main():
    sig = signals()
    sig.to_csv(OUT / "S1_post_signals.csv", index=False)
    mentions, _ = P1.read_mentions()
    mentions["ID"] = mentions["ID"].astype(str)
    mt = mentions[mentions["User"] == ACCOUNT]
    unmatched = int((~mt["ID"].isin(sig["ID"])).sum())
    sets = {
        "all @realDonaldTrump": sig["ID"],
        "A plain text": sig.loc[sig["A_plain"], "ID"],
        "B outside office hours": sig.loc[sig["B_offhours"], "ID"],
        "C capitals": sig.loc[sig["C_capitals"], "ID"],
        "two of three (combined)": sig.loc[sig["n_signals"] >= 2, "ID"],
        "fewer than two signals": sig.loc[sig["n_signals"] < 2, "ID"],
    }
    d = load_part2()
    rows, lines = [], []
    for name, ids in sets.items():
        sub = mt[mt["ID"].isin(set(ids))]
        direct = sub[sub["reference_type"] == "direct"].drop_duplicates(["ID", "ticker"])
        w1, n1 = part1(sub)
        w2 = part2(d, sub)
        rec = {"set": name, "posts": len(ids), "direct_refs": len(direct),
               "praised_refs": int((direct["sentiment"] >= 0.5).sum())}
        for k in ["praised", "any", "roasted"]:
            real, mean, pu, pl = p1_row(w1, k)
            rec.update({f"p1_{k}_real": real, f"p1_{k}_shifted": mean, f"p1_{k}_p_upper": pu, f"p1_{k}_p_lower": pl})
        real, sh, pu, pl, p2, nw = p2_row(w2)
        rec.update({"p2_n": int(real["n"]), "p2_n_shifted": sh["n"].mean(), "p2_usd_m": real["A"] / 1e6,
                    "p2_r_real": real["r"] * 100, "p2_r_shifted": sh["r"].mean() * 100,
                    "p2_p_upper": pu, "p2_p_two": p2, "p2_worlds_with_group": nw})
        rows.append(rec)
        print(name, flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "S1_own_posts.csv", index=False, float_format="%.6g")

    ref1 = pd.read_csv(REPO / "8) Part1_Timing" / "2) Inference" / "inference.csv")
    L = ["S1. Posts likely written by the President himself | 13) SupervisorChecks/S1_own_posts.py",
         f"Posts of @{ACCOUNT}: {len(sig):,}; with A {int(sig.A_plain.sum()):,}, B {int(sig.B_offhours.sum()):,}, "
         f"C {int(sig.C_capitals.sum()):,}; two of three {int((sig.n_signals >= 2).sum()):,}; all three {int((sig.n_signals == 3).sum()):,}",
         f"Mention rows of @{ACCOUNT} in the universe not matched to a post by ID: {unmatched}",
         f"Check: 'all @realDonaldTrump' Praised hits {int(out.loc[0, 'p1_praised_real'])} against Part 1 trump_pos50 in inference.csv "
         f"(see 8) Part1_Timing/2) Inference/InferenceReport.txt: 73 against 95.9, p_lower 0.018)", "",
         "Part 1: purchases followed by a direct mention from the set, trading days 1-10, 18,398 purchases, 500 worlds",
         f"{'set':<26}{'posts':>6}{'refs':>6}{'prsd':>6} | {'Praised':>8}{'shifted':>8}{'p_up':>7}{'p_lo':>7} | {'any':>5}{'shifted':>8}{'p_up':>7} | {'Roasted':>8}{'shifted':>8}{'p_up':>7}"]
    for _, r in out.iterrows():
        thin = " thin" if r.p1_praised_real < THIN else ""
        L.append(f"{r['set']:<26}{r.posts:>6}{r.direct_refs:>6}{r.praised_refs:>6} | {r.p1_praised_real:>8.0f}{r.p1_praised_shifted:>8.1f}{r.p1_praised_p_upper:>7.3f}{r.p1_praised_p_lower:>7.3f} | "
                 f"{r.p1_any_real:>5.0f}{r.p1_any_shifted:>8.1f}{r.p1_any_p_upper:>7.3f} | {r.p1_roasted_real:>8.0f}{r.p1_roasted_shifted:>8.1f}{r.p1_roasted_p_upper:>7.3f}{thin}")
    L += ["", "Part 2: Praised group formed from the set's posts only (first direct mention in the window), return per dollar %, midpoints, Part 2 sample",
          f"{'set':<26}{'n':>5}{'n shift':>8}{'USD m':>8}{'r real':>8}{'r shift':>8}{'p_up':>7}{'p_two':>7}{'worlds':>7}"]
    for _, r in out.iterrows():
        thin = " thin" if r.p2_n < THIN else ""
        L.append(f"{r['set']:<26}{r.p2_n:>5}{r.p2_n_shifted:>8.1f}{r.p2_usd_m:>8.2f}{r.p2_r_real:>8.2f}{r.p2_r_shifted:>8.2f}{r.p2_p_upper:>7.3f}{r.p2_p_two:>7.3f}{r.p2_worlds_with_group:>7}{thin}")
    (OUT / "S1_own_posts.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
