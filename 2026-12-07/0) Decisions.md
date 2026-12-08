# Step 13, supervisor checks: decisions

Written on 2026-12-07, before either script was run. Both checks were proposed by the supervisor on 2026-12-04, after he had read the full draft, so they come after every main result (Steps 6 to 12) and are reported as such. Nothing here changes the main pipeline: the scripts call the settings modules of Steps 8 and 9 through `12) AddedChecks/_common.py` and use the same windows, worlds, labels, sample and p-values.

## S1. Posts likely written by the President himself

**Why.** The @realDonaldTrump account is partly run by staff. If the President wanted to lift a stock he would post himself, so counting every post could dilute an effect.

**Posts.** Only posts of @realDonaldTrump (Truth Social and X) in `1) SocialMedia/SocialMediaPosts.json`. A post carries a signal when:
- **A, plain text:** no link (`links` empty), no media (`has_media` false), not a repost and not a quote.
- **B, outside office hours:** published on a Saturday or Sunday, or before 09:00 or from 17:00 on a weekday, US Eastern time.
- **C, capitals:** the text holds at least three words of four or more letters written entirely in capitals (links and @handles removed first).

**Sets of posts tested.** A; B; C; **two of three** (at least two of A, B, C; the combined rule); and, for comparison, all @realDonaldTrump posts and the @realDonaldTrump posts with fewer than two signals.

**Tests, for each set.**
- Part 1: purchases followed within trading days 1 to 10 by a Praised direct mention (sentiment 0.5 or more) from a post of the set; the same for any tone and for Roasted. Real count against the 500 worlds, p_upper and p_lower. 18,398 purchases.
- Part 2: the Praised group is formed from the posts of the set only (first direct mention of the set in the window decides). Return per dollar over trading days 1 to 10, midpoints, Part 2 sample, real against the 500 worlds; p_upper is the test, two-sided p beside it.

**Reading.** A count under 30 real hits is reported and marked thin, as in Part 1. Six sets and two parts are run, so a single small p-value is read against that number. Limits known before the run: posts without text are not in the data (46 percent of his posts), so "no media" means a post with text and nothing else; Truth Social timestamps are rounded to the minute; the three signals are the supervisor's examples from the first term and have not been validated against posts of known authorship.

## S2. Purchases that index tracking does not explain

**Why.** If most purchases only follow an index, they add noise to a test for purchases placed ahead of posts.

**Position.** For each company and each day: the sum of all purchases minus all sales up to and including that day, at the midpoint of the disclosed ranges, floored at zero (sheet `Trades`, 28,957 rows). Holdings from before 20 January 2025 are not observed and count as zero. Positions are at cost and are not marked to market.

**Portfolio weight.** Position divided by the total of all positions. Two versions, because the observed portfolio starts at zero:
- **Running:** the total on that day.
- **Final:** the total at the end of the sample (31 July 2026), which does not inflate the weights of the first months.

**Index weight.** Market capitalization divided by the summed market capitalization of the 1,000 largest companies of the trade universe on that day (a stand-in for the Schwab 1000); a company outside the 1,000 has index weight zero. Market capitalization is the FMP profile value stored in `4) CompanyDB/company.db` (fetched 3 to 12 November 2026; `inputs/fmp_marketcap_from_companydb.csv`), carried back to each day with the stock's adjusted close: value on day t = profile value × close(t) / profile price. Companies without a profile value or a price on the day are not classified.

**Abnormal purchase.** A purchase after which portfolio weight minus index weight is at least θ, with θ = 0.25, 0.5 and 1.0 percentage points (1.0 is the supervisor's figure). The flag belongs to the purchase and stays with it in every shifted world, like its amount.

**Tests, for each version and θ.** Part 1 (Praised, any tone, Roasted hits) and Part 2 (Praised group, return per dollar) on the abnormal purchases only, and on the remaining purchases, each against the same purchases in the 500 worlds.

**Reading.** Thin groups marked as in S1. Twelve subsets are run. Limits known before the run: amounts are ranges, so a weight can be off by a factor of two or more; the portfolio before 2025 is unknown; the index is approximated from the traded companies and one market-cap snapshot; sales (the underweight side of the supervisor's rule) are not tested here.

## S3. Purchases marked "unsolicited" (added 2026-12-07, written before the script was run)

**Why.** The periodic report filed on 8 May 2026 (trades of January to March 2026) prints a broker remark after some issuer names. 625 rows carry UNSOLICITED (612 purchases, 13 sales) and 109 carry SOLICITED ORDER DISCRETION EXERCISED. The pipeline strips both remarks before the ticker match (README, Step 2.2). In brokerage use "unsolicited" means the broker did not recommend the trade. It is the only field in the filings that says anything about how an order came about, so the co-author proposed testing these purchases alone. This comes after all main results and after S1 and S2.

**Subsets** (company-days of the sheet `Purchases`; a purchase belongs to a subset if at least one of its lots carries the remark):
- **Unsolicited:** purchases with an UNSOLICITED lot.
- **Other purchases of the same report:** purchases dated 1 January to 31 March 2026 without the remark, as the comparison within the same quarter.
- The 17 purchases marked SOLICITED ORDER DISCRETION EXERCISED are counted and not tested (too few).

**Tests.** Part 1 (Praised, any tone, Roasted hits; all three accounts, direct mentions, trading days 1 to 10) and Part 2 (Praised group, return per dollar, midpoints) on each subset, against the same purchases in the 500 worlds. Beside the Part 2 return per dollar, the equal-weighted return is reported, as in the thesis.

**Reading.** The unsolicited purchases fall on very few days (five days in March 2026 hold nearly all of them), so every shifted world moves them as five blocks and the p-values rest on few independent positions. The remark appears in one report only; its absence elsewhere may mean that other brokers do not print it and not that other trades were solicited. Groups under 30 hits are marked thin.

## S4. Posts the President signs (added 2026-12-08, written before the script was run)

**Why.** A fourth marker of a post written by the President himself, proposed by the co-author after the S1 results were known: posts on @realDonaldTrump that end with his signature. Unlike the three signals of S1, a signature is put there by the author and needs no assumption about hours or style.

**Signed post.** A post of @realDonaldTrump whose text, with links removed, ends with
- "DJT" (as in "President DJT"), or
- "DONALD J. TRUMP" in capitals, alone or followed by "PRESIDENT OF THE UNITED STATES (OF AMERICA)".
Trailing punctuation and spaces are ignored. The two forms are tested together as one set, the main set of this check. Each form alone and the unsigned posts of the account are reported beside it. The full-name form also appears under posts of the White House accounts, which are not part of this check.

**Tests, for each set.** As in S1: Part 1 (Praised, any tone, Roasted hits) and Part 2 (Praised group formed from the set's posts only, return per dollar, upper p as the test). Because S1 showed that the Amazon purchase of 17 April 2026 can carry a return per dollar, Part 2 is also reported without that purchase (removed in every world) and with equal weights; this is fixed here, before the run.

**Reading.** A count under 30 real hits is marked thin. This is the fourth check on a subset and comes after S1 to S3, so a single small p-value is read against that number.

## S5. One-at-a-time sensitivity of S1 and S4 to the labels (added 2026-12-08, grid written before the run)

**Why.** To see whether the readings of S1 and S4 depend on the three scores the language model attaches to a reference. Run after the S1 to S4 results were known, so it is a sensitivity check and not a test.

**Sets.** Signed posts (S4 main), posts signed "DJT", the combined rule of S1 (two of three signals), all @realDonaldTrump posts, and all three accounts (the main test of the thesis) as the reference.

**Grid.** Base: Praised at sentiment 0.5 or more, Roasted at −0.5 or less, no floor on relevance or confidence. One element changes at a time:
- sentiment cut-off 0.3, 0.7 and 1.0 (in absolute value);
- relevance of at least 0.3, 0.5 and 0.7;
- confidence of at least 0.7, 0.8 and 0.9.

**Reported per cell.** Part 1 Praised and Roasted hits, real against the 500 worlds; Part 2 Praised group return per dollar, with and without the Amazon purchase of 17 April 2026. Cells under 30 real hits are marked thin. With five sets and ten specifications there are 50 cells, so single small p-values are expected by chance.

## S6. Index deviation measured on each day's purchases (added 2026-12-08, written before the run)

**Why.** S2 needs the portfolio, and the portfolio before 2025 is not observed. This version needs no holdings: it asks, day by day, whether the accounts put more of that day's purchase dollars into a stock than its weight in the index would call for. A rebalancing day that tracks the index spreads its dollars roughly by index weight; a purchase that stands apart from that takes a larger share. Run after S1 to S5; the definition is a proposal for the authors and the supervisor to accept or change.

**Day share.** For purchase j of company i on day t: its midpoint amount divided by the midpoint amount of all purchases on day t.

**Index weight.** As in S2 (largest 1,000 companies of the trade universe by market capitalization on the day).

**Abnormal purchase.** Day share minus index weight is at least θ, with θ = 1, 2 and 5 percentage points. A day with few purchases makes all of them abnormal, which is intended: purchases made outside the large baskets are exactly the ones index tracking explains least.

**Tests.** Part 1 and Part 2 on the abnormal purchases and on the rest, as in S2. Thin groups marked. Limits known before the run: amounts are ranges; one market-cap snapshot; a manager who tracks several indexes or harvests losses also deviates from one index's weights.

## S7. The relative reading of "1% over the index weight" (added 2026-12-08, written before the run)

**Why.** The supervisor defined an abnormal position as one that leaves a stock "at least 1% (or more)" above its weight in the index. S2 and S6 read this as one percentage point. The other reading is relative: the stock's weight is at least 1 percent larger than its index weight (index weight 6 percent, abnormal from 6.06 percent). The meeting of 8 December did not settle which was meant, so both are put on record. Run after S1 to S6.

**Abnormal purchase.** Weight divided by index weight is at least 1 + k, with k = 1 percent (the literal reading), 25 percent and 100 percent (twice the index weight). A stock outside the index (index weight zero) is abnormal whenever it is bought. A stock without a price or market cap on the day is not classified.

**Weight, three versions.** As in S2: the position after the day's trades over the running total, and over the final total. As in S6: the purchase's share of the day's purchase dollars.

**Tests.** Part 1 and Part 2 on the abnormal purchases and on the rest, as in S2 and S6. Groups under 30 real hits are marked thin.

**Expected before the run.** Amounts are ranges and no portfolio follows an index to within 1 percent, so at k = 1 percent a large share of the purchases should be abnormal and the result should sit close to the main test. Which version is reported in the thesis is decided by the size of the groups, not by the result.
