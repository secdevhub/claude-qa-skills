---
name: qa-retention-autopsy
description: Quality-check content decisions with evidence. For one or more short-form video channels, find where and why viewers leave and turn it into hook rules that are each graded supported / weak / unsupported, with counter-examples and a safe-now vs test-first list. Read-only on every platform. Use for "why do people swipe away", "what is working across my channels", "audit my retention", or before adopting any "rule" drawn from analytics.
---

# Retention autopsy: rules graded by evidence

Goal: a quality check on content decisions, not a list of opinions. Output per channel: a comparison table, a rulebook where every rule has a verdict and counter-examples, a hunches list, five changes; plus one cross-channel page that ends with two lists.

**Read-only.** Never upload, schedule, retitle, edit descriptions/tags/thumbnails, reply to or remove comments, or spend paid generation credits. No rendering or transcription: this is analysis only. Write only the report, raw data and helper scripts. Commit nothing unless asked.

If a `LOCAL.md` sits next to this file, read it first: it names your channels, API quirks, cohort thresholds and where cause tags live.

## 0. Define before looking (write these down first)

1. **Cause list.** A fixed list of loss causes (e.g. slow hook, generic topic, title/first-frame mismatch, visual stall, jargon, payoff late, too long, templated, weak ending) plus **no-code-fits**. Tags come from this list only. A video that fits nothing stays visible as a counter-example; call it noise only if its interval covers the median.
2. **Evidence letters.** One letter per kind of evidence: curve number, stayed-%/views only, script file, frame review, title only, project file. **The build must fail if a letter is attached to a video that lacks that evidence** (e.g. a curve letter on a video with no fetched curve).
3. **Verdict scale.** *Supported* (survives the same-window retest, is not a length/format proxy, ≥3 named videos) · *descriptive only* · *weak* · *unsupported* (moved to hunches, not offered as a rule). A rule with fewer than 3 videos is a hunch by definition.
4. **Cohort and thresholds.** Publish-date window, minimum views for ranking, a lower minimum for rule statistics, a separate cut for curve statistics. State them in the report.

## 1. Pull (by script, resumable cache)

- Per video: views, engaged views, average view duration, average view percentage, subscribers gained, shares, traffic-source split, and the audience-retention curve (100 points over elapsed-time ratio).
- **Say plainly what the API did not return and for how many videos.** Typical gaps: impressions and click-through rate, a direct "swiped away" number, curves for low-view videos, anything older than a window limit, per-video traffic needing one query each. Never infer a curve that was not fetched.
- Keep raw responses on disk beside the report. Respect row caps by pulling in time windows and batching ids.
- Keep credentials and token files outside the report folder; never write them into raw data.

## 2. One CSV; everything else is built from it

One row per video: id, title, publish date, duration, format, views, engaged, **stayed**, averages, traffic mix, curve features. The helper expects the columns `id` and `dur_s` (seconds). Every table number in the report is looked up from this CSV by the build script; nothing is typed by hand.

- **Stayed-to-watch stand-in = engaged views ÷ views** (swiped away = 100 − stayed). Calibrate it once against the platform's own number on one channel and state the gap. It supports ranking and same-window comparisons, not absolute claims.
- **Average view percentage is averaged over all views, swipes and replays included.** Never write "those who stay watch X%". It can exceed 100%.
- **Curve features in absolute seconds.** Interpolate the curve at `ratio × duration`. Percent-of-runtime measures ("steepest 5% window", "first fifth", left-at-50%) are length-biased: do not use them as evidence.
- Pair each video with its script or beats file via an index of video ids found in the project's text files and upload plans; mark unpaired videos *title only*.

## 3. Checks that run BEFORE any rule is written

Give each its own numbered section in the report so rules can cite it.

1. **Publish-date trend.** Spearman of stayed % vs publish date per channel, month medians, and before/after a late cutoff. Note data age: the newest videos have only days of data. If stayed % falls with date, every group comparison must be retested.
2. **Same-window retest of every topic/place/format rule.** Permutation test with labels shuffled only inside publish windows, with the plain test beside it. Run the plain test as `strat_perm` with a single stratum, so both tests use the same statistic (difference of means); `perm` compares medians and is not comparable. A gap that is big plain and small same-window was date. Also retest inside one explicit window where the groups overlap in time.
3. **Length × production format × hook type are collinear.** Cross-tab length bands × hook type (claim-led / ambient / other). If a hook type is nearly absent from a length band, say the two cannot be separated and grade accordingly. Raw footage vs scripted is a third variable.
4. **Minimum views and the ±.** 95% interval for stayed % at the cohort's view counts. Any video cited under about 150 views carries its own ± in text and tables.
5. **Selection bias.** Top/bottom lists are ranked by the outcome, and tags assigned afterwards describe the extremes; they are not a test. Keyword groups written after reading the bottom titles are biased: say so and treat their gap as an upper bound.
6. **Per-second loss table.** Median points of the first value lost in each absolute second, pooled and by length band and channel. **If the steep part starts at the same clock second regardless of length, channel or content, treat it as a possible measurement artefact** (how the curve is built or who is counted into it), not a script defect. Do not write a "second-N cliff" rule; at most write an A/B test.
7. **Does the curve measure separate good from bad?** Spearman of the curve measure (e.g. loss between two absolute seconds) with stayed %. Near zero means curve location is not what differs between videos.

## 4. Tables (by script)

Top 10 vs bottom 10 per channel by stayed %, from the CSV: link, date, duration, views, stayed (± when small), average view % labelled "all views", cumulative loss by 3 s and by 6 s, steepest 2-second window after second 3, end loss, subs per 1k, causes · evidence letters. Thin channels: top/bottom 6, and say the data are thin.

## 5. Rules

For each candidate rule, in order: group definition (mechanical if possible); n, median and mean on both sides; plain p and same-window p; ≥3 named winners; **named counter-examples with numbers beside the rule**; the verdict. Unsupported rules move to hunches. Rules built on length-biased measures, or on n≈3, do not survive. Name the three biggest causes of loss per channel from the tags, flagging any that is tangled with date or length.

## 6. Independent review

Give the report, CSV and raw data to a reviewer who has not seen your reasoning. They recompute every cited number and every check from the raw data and may overturn verdicts. Fix each error where it lives (the build script, not the markdown), re-grade, and list in the report what changed and what you declined, with reasons. If a reviewer point is wrong, keep your text and say why.

## 7. End the report with two lists

- **Safe to act on now**: cheap, reversible, consistent with every check.
- **Test before acting**: each written as a design (paired cuts, same topic, same week, ≥6 pairs, compare stayed %), not as a rule.

List decisions that belong to the owner (for example a standing style guideline that the data contradicts) instead of deciding them.

## Helper

`confound.py` (beside this file; pure Python, no dependencies, no ids or paths): `spear`, `perm` (difference of medians), `strat_perm` (difference of means, labels shuffled inside windows), `pm` (95% half-width), `interp` / `lost_between` / `steepest` (absolute-second curve measures), `second_matrix` (per-second loss table). The pull, CSV, report build and evidence-letter assertion are written per project from the steps above.
