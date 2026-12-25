---
name: qa-defect-casefiles
description: >
  Mine a repository's own already-fixed defects — the "compiled, passed, deployed,
  and was silently wrong" kind — into sanitised, public-safe teaching case files,
  each with a private appendix, then rank them by where they teach best (written
  lesson, video, portfolio). Works on any repository. Use when asked to turn bug
  history, audits or post-mortems into teaching material, a war-stories dossier, or
  case studies.
---

# /qa-defect-casefiles — real fixed bugs → safe, accurate teaching cases

Every case has a **public** part (what a reader may see) and a **private appendix**
(commit ids, paths, dates). Anything above the private appendix — the title and
the status line included — is public. Read-only on code; write only under the
dossier folder. Never publish or commit on your own.

## Step 0 — Set up
1. Pick the dossier folder (e.g. `<docs>/casefiles/cases/NN-slug.md` + `INDEX.md`).
2. Run `git fetch`, then find the default branch with `git symbolic-ref refs/remotes/origin/HEAD` (fallback when that is unset: `git ls-remote --symref origin HEAD`), and use that remote ref for every check; a local copy may be stale.
3. Read any project-local notes for this skill (`LOCAL.md`, if present). They hold names and paths; never copy them into public text.

## Step 1 — Find candidates (best evidence first)
1. Rule / standards documents where each clause came from a failure.
2. Audit reports and post-mortems (headings first, then only the findings).
3. History, always filtered (`| head`, `| grep`), never dumped:
   - `git log <remote-default> --no-merges --format='%h %ad %s' --date=short -i -E --grep='silently|never|dead|no-op|leak|stale|double|unbound'`
   - `git log -S'<fixed symbol>' --format=...` to find who introduced a guard.
   - `git show -s --format=%B <sha> | head -30` for the story; `--stat` for the files.
4. Keep a case only if it has: a symptom someone saw (or a labelled near miss), a reason every normal check passed, a root cause, and a fix you can verify.

## Step 2 — Confirm the fix is on the main branch
For each case: `git merge-base --is-ancestor <fix-sha> <remote-default>` **and** grep the fixed code on the tip (a revert makes the ancestor test lie). Record both in the appendix. Not confirmed → put `INTERNAL ONLY` at the top, no exploit detail, exclude from the public count.

## Step 3 — Write the case file
```
# NN — <title: a symptom, not a product>
**Status:** PUBLIC-SAFE | INTERNAL ONLY · fix confirmed on main? · evidence type (incident | latent | near miss)
**Class:** … · **Measurable:** <number with evidence, or "none recorded">
## PUBLIC
Symptom · Why compile, tests and deploy all passed · Root cause · Fix in principle ·
Rule it produced (own words) · Minimal repro (≤30 lines, invented names) · Lesson (one sentence)
## INTERNAL appendix (never publish)
fix ids + dates · files · how confirmed · source documents · caveats
```
Publish only the text above `## INTERNAL appendix`. Make the public copy with a script that cuts at that heading and fails if the heading is missing; never hand-copy a case file.

Security cases state the class and the fix only — no working attack on the real system.

## Step 4 — Gates (all must pass before a case counts)
1. **Repro really fails.** Run it mentally, then in a scratch environment if possible, never against a shared, staging or production database or service. Failure types already met — check each:
   - row-level security (PostgreSQL): the table owner is exempt unless the table is forced, and superusers and BYPASSRLS roles are always exempt; a policy that compares a session setting must also cover the admin or "all tenants" case the repro uses;
   - PostgreSQL text columns reject a NUL character (other databases may accept it), so a NUL "sentinel" fails there — use a printable impossible value;
   - in PostgreSQL, after a failed statement the rest of the transaction fails too, so a "check afterwards" inside the same transaction proves nothing; code meant to record the failure must not run inside the same try block or transaction that failed, or it is skipped or rolled back with it;
   - equality between mismatched numeric types is always false (`BigDecimal.equals(90)`), and `new BigDecimal("90.0").equals(new BigDecimal("90"))` is false because the scale differs — compare with `x.compareTo(BigDecimal.valueOf(90)) == 0`;
   - address-range guards must cover unspecified (`0.0.0.0`, `::`), loopback (`127.0.0.0/8`, `::1`), link-local (`169.254.0.0/16`, `fe80::/10`), private, shared address space (`100.64.0.0/10`), IPv6 unique-local (`fc00::/7`) and IPv4-mapped IPv6 (`::ffff:127.0.0.1`), checked after DNS resolution and on every redirect — or the claim must be narrowed;
   - shell: say which shell options the runner really sets before blaming them; a `continue` needs a loop; template output: don't quote exact rendered text you did not see.
2. **Incident vs latent.** Label honestly: observed in use, found in review/test (latent), or near miss. Never write an incident voice for a latent bug.
3. **Numbers need evidence.** Every before/after figure is in the source with its units; otherwise write "not recorded". Do not compute a "from X to Y" the sources do not state.
4. **Identifying values replaced.** Offsets, time zones, tax or interest rates, currencies, row counts, dates of incidents and table or product names that can point to a deployment, customer or country become invented but arithmetically consistent values (e.g. +2:00, 7%, "about 1 in 500 of 20,000").
5. **No shared wording.** After drafting, run the overlap check below against every source document and every cited commit message; no run of ~6 words may remain in prose (code blocks excluded).
6. **Sanitised scan.** Grep the public part for: product, company, customer, tenant, person and host names; internal paths and package names; commit ids; ticket numbers; email addresses; model or tool names; internal rule numbers.
7. **Independent read.** A reader who did not write the cases (a fresh reviewer, not the author) reads every public section in full before anything is published. A keyword scan is not a read.

### Overlap check (about 15 lines, run with an isolated interpreter)
```python
import re,glob,subprocess
REPO="."
CASES_DIR="cases"
SOURCE_DOCS=[]; CITED_SHAS=[]  # fill in
assert SOURCE_DOCS or CITED_SHAS, "fill in SOURCE_DOCS / CITED_SHAS"
N=6
norm=lambda t: re.findall(r"[a-z0-9]+", t.lower())
src=[open(f).read() for f in SOURCE_DOCS]                       # rule docs, audits
src+=[subprocess.run(["git","-C",REPO,"show","-s","--format=%B",s],capture_output=True,text=True).stdout for s in CITED_SHAS]
idx=set()
for t in map(norm,src):
    idx.update(tuple(t[i:i+N]) for i in range(len(t)-N+1))
for f in glob.glob(CASES_DIR+"/*.md"):
    t=open(f).read().split("## INTERNAL appendix")[0]
    t=norm(re.sub(r"```.*?```","",t,flags=re.S))
    for i in range(len(t)-N+1):
        if tuple(t[i:i+N]) in idx: print(f, " ".join(t[i:i+N+4]))
```
The split relies on the exact `## INTERNAL appendix` heading: a renamed heading makes the script check the private appendix too. Only ASCII letters and digits are compared, so overlap in other scripts is not caught.

Rewrite each hit in fresh words (not a synonym swap of one word), then re-run until empty.

## Step 5 — Rank (INDEX.md)
Table of all cases: number, title, class, one-line lesson, fix on main (yes / yes-with-caveat). Then three top-12 lists (or all cases, if fewer), each with a one-line hook and why:
- **Written lesson:** transferable class, tiny repro, clean rule.
- **Video:** one striking, evidenced number; a twist; visual before/after.
- **Portfolio:** judgment, a measured outcome, process change. Cases without an after-number go last, flagged "measure first".
Prefer cases with measurable before/after. Drop the weakest (decoy-bug stories, thin lessons) rather than padding to a count; merge near-duplicates as sidebars. List source gaps and unmined candidates at the end. State that `INDEX.md` is private. Keep the dossier outside any public repository, or ignore `INDEX.md` there.

## Step 6 — Report
Counts (found / public-safe / internal-only / caveats), which sources were thin, which gates changed text, and what you declined and why.
