"""
S2. Purchases that index tracking does not explain
==================================================
DESIGN: 0) Decisions.md, section S2 (written 2026-12-07 before this script was run; a check
proposed by the supervisor on 2026-12-04, after all main results).

Outputs: out/S2_abnormal_positions.csv, out/S2_abnormal_positions.txt, out/S2_purchase_flags.csv
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _sc_common import R, P1, REPO, OUT, HERE, THIN, load_part2, part1, part2, p1_row, p2_row  # noqa: E402

TRADES_XLSX = REPO / "2) Trades" / "Trump_trades_2025_2026.xlsx"
PRICES_CSV = REPO / "3) Prices" / "1) FetchPrices" / "prices.csv"
MCAP_CSV = HERE / "inputs" / "fmp_marketcap_from_companydb.csv"
THETAS = [0.25, 0.5, 1.0]                 # percentage points of active weight
INDEX_SIZE = 1000


def positions():
    """Net position at cost per ticker and trade day (after that day's trades), floored at zero."""
    t = pd.read_excel(TRADES_XLSX, sheet_name="Trades")
    t["ticker"] = t["Ticker"].astype(str).str.strip()
    t["date"] = pd.to_datetime(t["Traded"])
    t["mid"] = (t["amount_low"] + t["amount_high"]) / 2
    sign = np.where(t["Transaction"].astype(str).str.lower().str.startswith("p"), 1.0, -1.0)
    flow = (t.assign(f=t["mid"] * sign).groupby(["ticker", "date"])["f"].sum().unstack("ticker").fillna(0.0).sort_index())
    pos = np.zeros(flow.shape[1])
    rows = []
    for row in flow.to_numpy():            # day by day, so that the floor at zero applies on every day
        pos = np.maximum(pos + row, 0.0)
        rows.append(pos.copy())
    return pd.DataFrame(rows, index=flow.index, columns=flow.columns), len(t)


def index_weights(days, tickers):
    mc = pd.read_csv(MCAP_CSV)
    mc = mc[(mc["marketCap"] > 0) & (mc["price"] > 0)].drop_duplicates("key").set_index("key")
    px = pd.read_csv(PRICES_CSV, parse_dates=["date"])
    px = px.pivot(index="date", columns="ticker", values="adj_close").sort_index().ffill()
    px = px.reindex(px.index.union(days)).ffill().loc[days]
    common = [t for t in tickers if t in mc.index and t in px.columns]
    cap = px[common] * (mc.loc[common, "marketCap"] / mc.loc[common, "price"]).to_numpy()
    rank = cap.rank(axis=1, ascending=False)
    cap_in = cap.where(rank <= INDEX_SIZE, 0.0)
    w = cap_in.div(cap_in.sum(axis=1), axis=0)
    w = w.where(cap.notna())               # no price on the day: not classified
    return w, common


def main():
    pos, n_trades = positions()
    total_run = pos.sum(axis=1)
    total_final = float(total_run.iloc[-1])
    p, _, _ = P1.read_purchases()
    days = pd.DatetimeIndex(sorted(p["trade_date"].unique()))
    iw, common = index_weights(days, list(pos.columns))
    pos_d = pos.reindex(days)
    wr = pos_d.div(total_run.reindex(days), axis=0)
    wf = pos_d / total_final
    look = lambda df: np.array([df.at[d, t] if t in df.columns else np.nan for d, t in zip(p["trade_date"], p["ticker"])])
    p["pos"], p["w_run"], p["w_final"], p["w_index"] = look(pos_d), look(wr), look(wf), look(iw)
    p["active_run"] = (p["w_run"] - p["w_index"]) * 100
    p["active_final"] = (p["w_final"] - p["w_index"]) * 100
    p.to_csv(OUT / "S2_purchase_flags.csv", index=False, float_format="%.8g")

    posts, _ = P1.read_mentions()
    d = load_part2()
    key = p.set_index(["ticker", "trade_date"])
    samp = d["p"].set_index(["ticker", "trade_date"]).index
    rows = []
    for ver in ["run", "final"]:
        a = p[f"active_{ver}"]
        for th in THETAS:
            for part, m1 in [("abnormal", (a >= th).to_numpy()), ("rest", (a < th).to_numpy())]:
                w1, n1 = part1(posts, m1)
                flag = pd.Series(m1, index=key.index)
                m2 = flag.reindex(samp).to_numpy(bool)
                w2 = part2(d, posts, m2)
                rec = {"version": ver, "theta": th, "part": part, "purchases": int(m1.sum()),
                       "companies": int(p.loc[m1, "ticker"].nunique()), "usd_m": float(p.loc[m1, "amount_mid"].sum() / 1e6),
                       "in_sample": int(m2.sum())}
                for k in ["praised", "any", "roasted"]:
                    real, mean, pu, pl = p1_row(w1, k)
                    rec.update({f"p1_{k}_real": real, f"p1_{k}_shifted": mean, f"p1_{k}_p_upper": pu, f"p1_{k}_p_lower": pl})
                real, sh, pu, pl, p2, nw = p2_row(w2)
                rec.update({"p2_n": int(real["n"]), "p2_n_shifted": sh["n"].mean(), "p2_usd_m": real["A"] / 1e6,
                            "p2_r_real": real["r"] * 100, "p2_r_shifted": sh["r"].mean() * 100,
                            "p2_p_upper": pu, "p2_p_two": p2, "p2_worlds_with_group": nw})
                rows.append(rec)
                print(ver, th, part, flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "S2_abnormal_positions.csv", index=False, float_format="%.6g")

    nc = int(p["active_run"].isna().sum())
    L = ["S2. Purchases that index tracking does not explain | 13) SupervisorChecks/S2_abnormal_positions.py",
         f"Trades read: {n_trades:,}; companies with a market cap and prices: {len(common):,} of {pos.shape[1]:,}; purchases not classified: {nc} of {len(p):,}",
         f"Net position at cost, all companies: USD {total_final / 1e6:,.1f} million on {pos.index[-1]:%Y-%m-%d} "
         f"(running total on {days[0]:%Y-%m-%d}: {total_run.reindex(days).iloc[0] / 1e6:,.1f} million)",
         "Largest index weights on the last purchase day: " + ", ".join(f"{t} {v * 100:.1f}%" for t, v in iw.iloc[-1].nlargest(5).items()), "",
         "Part 1: purchases followed by a direct mention, trading days 1-10, 500 worlds",
         f"{'version':<8}{'theta':>6} {'part':<9}{'purch':>7}{'cos':>5}{'USD m':>8} | {'Praised':>8}{'shifted':>8}{'p_up':>7}{'p_lo':>7} | {'any':>5}{'shifted':>8}{'p_up':>7} | {'Roasted':>8}{'shifted':>8}{'p_up':>7}"]
    for _, r in out.iterrows():
        thin = " thin" if r.p1_praised_real < THIN else ""
        L.append(f"{r.version:<8}{r.theta:>6.2f} {r.part:<9}{r.purchases:>7}{r.companies:>5}{r.usd_m:>8.1f} | {r.p1_praised_real:>8.0f}{r.p1_praised_shifted:>8.1f}{r.p1_praised_p_upper:>7.3f}{r.p1_praised_p_lower:>7.3f} | "
                 f"{r.p1_any_real:>5.0f}{r.p1_any_shifted:>8.1f}{r.p1_any_p_upper:>7.3f} | {r.p1_roasted_real:>8.0f}{r.p1_roasted_shifted:>8.1f}{r.p1_roasted_p_upper:>7.3f}{thin}")
    L += ["", "Part 2: Praised group within the subset, return per dollar %, midpoints, Part 2 sample",
          f"{'version':<8}{'theta':>6} {'part':<9}{'sample':>7}{'n':>5}{'n shift':>8}{'USD m':>8}{'r real':>8}{'r shift':>8}{'p_up':>7}{'p_two':>7}{'worlds':>7}"]
    for _, r in out.iterrows():
        thin = " thin" if r.p2_n < THIN else ""
        L.append(f"{r.version:<8}{r.theta:>6.2f} {r.part:<9}{r.in_sample:>7}{r.p2_n:>5}{r.p2_n_shifted:>8.1f}{r.p2_usd_m:>8.2f}{r.p2_r_real:>8.2f}{r.p2_r_shifted:>8.2f}{r.p2_p_upper:>7.3f}{r.p2_p_two:>7.3f}{r.p2_worlds_with_group:>7}{thin}")
    (OUT / "S2_abnormal_positions.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
