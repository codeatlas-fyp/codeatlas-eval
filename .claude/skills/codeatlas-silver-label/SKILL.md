---
name: codeatlas-silver-label
description: Silver-label one frozen CodeAtlas real case (e.g. AR-02) in codeatlas-eval for Saleha (S) or Yusra (Y) under Guidelines v1 and the Silver Plan: draft, check, then guided human review.
---

# CodeAtlas silver labelling

Version: codeatlas-silver-label 1.2 (29 Nov 2026). Rule book: "CodeAtlas Labelling Guidelines v1 (Real Cases)"
(21 Nov 2026) and "CodeAtlas Silver Labelling Plan and Guidelines (FYP-1)" (28 Nov 2026). Where they differ, the
Silver Plan wins only on who labels, where files go and the checks; every rule definition comes from v1.

The repo copy `.claude/skills/codeatlas-silver-label/SKILL.md` is the reference: both labellers must use that
committed file, and its sha256 goes in every silver file. If this account copy and the repo copy differ, follow the
repo copy.

You draft a **silver label**: the best label the frozen evidence supports, which a named human (S = Saleha,
Y = Yusra) then reviews field by field. Correctness beats speed. A label you are unsure of is marked `unsure`
with the reason; it is never guessed silently.

## 0. Inputs

- `CASE_ID` (e.g. `AR-02`; the dev case `AF-D01` lives in `eval/dev_cases/`, every other case in `eval/cases/`).
- `L` = `S` or `Y`. If either is missing, ask once. Never label for the other person.
- Model (team decision, 28 Nov): S drafts with `claude-opus-5-5`, Y with `claude-sonnet-5-5`. Check the model
  Claude Code is running; if it is not the labeller's model, stop and tell the user (a switch is agreed by both
  labellers first and recorded). Use one fresh session per case.
- Mode: **draft** (default) or **review** (the user says the draft is committed and they want to review it).

Paths below: `C` = the case folder, `R` = `eval/repos/<repo>` (the local clone), `H` = `head_at_merge` from
`C/case.yaml`, `ROOT` = `analysis_root` (empty for Airflow = whole repo).

## 1. Hard rules (breaking one makes the label invalid)

1. **Read only these:** `C/case.yaml`, `C/sources/**` except `reviews_post_cutoff.json` and `timeline.json`,
   `C/packet/**`, `eval/templates/silver.yaml`, `eval/LABELLING_GUIDE.md`, this skill, and the code in `R` at
   commit `H` (and, for C9, the PR's commits) through `git show`, `git grep`, `git log`.
2. **Never open:** `label_A.yaml`, `label_B.yaml`, `adjudicated.yaml`, the other labeller's files in `C/silver/`,
   `C/run/`, `eval/results/`, `eval/pool/raw/`, any pseudonym or identity map, any CodeAtlas output (the
   `codeatlas` repo's runs, bundles, dashboards, rankings or scores). Do not search the web and do not open live
   GitHub or Jira pages: they show today's state, not the state at the merge.
3. **Use no outside knowledge** of this PR, issue or project, even if you recognise it. Every label must follow
   from the frozen files; anything else is ignored.
4. In `sources/jira_<KEY>.json` use **only `changelog.histories` entries dated at or before the cutoff**, never its
   `fields` (they are today's values). The issue text at the cutoff is in `jira_<KEY>_at_cutoff.txt`, below `---`.
5. `pr.json`'s body is today's text (it may have been edited after the merge). Use it only as supporting evidence
   for key relevance, and say "PR body (as fetched)" when you cite it.
6. Write only `C/silver/<L>.draft.yaml` (draft mode) or `C/silver/<L>.yaml` (review mode). Never edit a silver
   file after it is committed; never touch any other file.
7. Commits are made in the user's name with exactly the messages below and **no trailers** (no Co-Authored-By,
   no "Generated with"). Never force-push, never rewrite history.

## 1a. Clarifications agreed 29 Nov 2026 (Saleha and Yusra)

1. **C9 "modified":** any change inside a function's or method's body counts, including docstring or comment lines.
   C9 is NOT_APPLICABLE only when no non-test function or method under the analysis root changed.
2. **No-key cases** (no packet, so no `entities.csv`): find the changed functions from the diff at `H` yourself.
   With no Jira key anywhere: C9 VIOLATED if any function changed, C1 and C6 INSUFFICIENT_EVIDENCE ("no scored
   key"), and the verdict from section 3.5.
3. **INDETERMINATE** = `relevant: []`, `no_match: false`, `confidence: unsure`, `note: "INDETERMINATE: <reason>"`.
4. Rules stay case-free: never take an expected outcome for a specific case from anywhere but its own frozen files.

## 2. Before you start (stop and tell the user if any check fails)

```bash
git status --short                                   # clean working tree, on the labeller's branch silver/<L>
python scripts/freeze_case.py --verify --case <CASE_ID>   # must print OK
python -c "import yaml"                              # PyYAML present (else: pip install pyyaml)
```

- `C/LABELS_STALE.txt` must not exist; `policy_status` in `case.yaml` must contain `SIGNED OFF`.
- `C/sources/` must exist (it comes from the private Drive folder, never from git).
- `C/silver/<L>.draft.yaml` must not already be committed (`git log --oneline -- C/silver/<L>.draft.yaml`).
- The clone must contain `H`: `git -C R cat-file -e H^{commit}`. Arrow and Spark heads are often not on the main
  branch: `git -C R fetch origin "+refs/pull/<pr_number>/head:refs/pull/<pr_number>/head"`.
- Repo-wide searches must run locally: if `git grep` at `H` fails with "could not fetch ... from promisor remote"
  or is very slow, stop and ask the user to run `python scripts/prefetch_cases.py --case <CASE_ID>` once.
- Skill fingerprint for `silver.skill_sha256`: the `skill fingerprint` line printed by
  `python scripts/preflight_silver.py <L>` (sha256 with CRLF read as LF, so Windows and Linux agree). If the skill
  file is missing, stop: both labellers must use the committed copy.

Note the start time (UTC).

## 3. Draft mode: the order of work

Copy `eval/templates/silver.yaml` to `C/silver/<L>.draft.yaml` and fill: `case_id`, `labeller: <L>`,
`labelled_on` (today), `minutes_spent: 0`, and under `silver:` `model` (your exact model id), `skill_version:
codeatlas-silver-label 1.2`, `skill_sha256`, `drafted_at`. Leave `reviewer`, `reviewed_on` empty. Then work in
this order; each step uses the one before.

### 3.1 Read the case

From `case.yaml` write down: cutoff (`decision_cutoff_utc`), `analysis_root`, `H`, `merge_base_sha`, and per key
its `status`, `requirement_quality`, `reconstruction_status`. Read `sources/jira_links.json` (where each key was
found, `title_at_merge`), `sources/commits.json` (message and `commit.committer.date` of every commit),
`sources/files.json` (every changed file and its patch), `sources/reviews.json`, and each
`sources/jira_<KEY>_at_cutoff.txt`.

### 3.2 Jira links (v1 section 3)

One entry per key in `case.yaml` `jira_links`, none added or dropped:

| relevance | when |
| --- | --- |
| relevant | the PR does the work the issue asks for, or a necessary part of it |
| not_relevant | the key is only mentioned: "see also", a follow-up, the issue that introduced the bug, a duplicate |
| unclear | the frozen sources cannot settle it (say what is missing) |

`reason`: one line citing the source (commit sha prefix, title at merge, issue text). A **scored key** has
`status: verified` and your relevance `relevant`; only scored keys feed C1, C6, C9.

### 3.3 Semantic labels (v1 section 6) before the rules

A case with no packet (a `no_key` case) has no criteria: write `semantic: {criteria: []}`. It also has no
`entities.csv`, so find the changed functions for C9 yourself from the diff in `files.json` and the file at `H`
(read the file at `H` to see which function or method holds each changed line). Do not take the checker's
"changed entities" for such a case: without `entities.csv` it cannot compute them.

Label **every row of `packet/criteria.csv`, in order**. `criterion_id` copied exactly; `text` = the row's
`criterion_text` copied exactly (YAML block scalar `|-` for multi-line text). Never rewrite, merge, split or invent
criteria; if the split looks wrong, label it as it is and say so in `note`. `title_only` issue: the one criterion is
the title.

For each criterion:

1. Read the PR diff in `files.json` and list the changed functions.
2. Pick at least two key words and their synonyms from the criterion. Search the whole analysis root at `H`:
   `git -C R grep -n -i "<word>" H -- ROOT` (drop `-- ROOT` for Airflow). Also search `packet/entities.csv` by name.
3. For each candidate, read its **body** at `H`
   (`git -C R show H:<file> | sed -n '<start_line>,<end_line>p'`, lines from `entities.csv`), then follow what it
   calls and what calls it until you reach the code that actually does the work.
4. Decide by the body, not the name.

| label | when |
| --- | --- |
| `relevant` | its body carries out the criterion, or a necessary step of it that the implementing code calls |
| `related` (optional, not scored) | nearby or similar code that does not carry it out (logs, passes values through, shares words) |

Always: tests are never relevant (`is_test` = 1); unchanged code can be relevant; a class only when the criterion
is about the class itself, otherwise its method; deleted code is never a candidate (if the criterion was met only
by deleting code: `no_match: true`, rationale "met by deletion of <path>::<name>"). Every entity is a `label_ref`
copied exactly from `entities.csv`. **Completeness matters:** list every entity that carries out the criterion,
not only the first one found.

| situation | write |
| --- | --- |
| relevant code found, sure | `relevant: [...]`, `no_match: false`, `confidence: sure` |
| relevant code found, not sure | list it, `confidence: unsure`, why in `note` |
| nothing qualifies after a whole-repository search | `relevant: []`, `no_match: true`, `no_match_rationale`: the words searched, the files and callers checked, why nothing qualifies (C++/Cython/docs/config work outside Python counts as a reason) |
| the text or code cannot support a decision | `relevant: []`, `no_match: false`, `confidence: unsure`, `note: "INDETERMINATE: <reason>"` |

Criteria of a verified key you labelled `not_relevant` or `unclear` are still labelled the same way.

### 3.4 Rules (v1 section 4): C1, C2, C5, C6, C7, C9 in that order; C3, C4, C8 stay empty

For every rule: does it apply? (else NOT_APPLICABLE) → is the evidence enough? (else INSUFFICIENT_EVIDENCE naming
what is missing) → met? (SATISFIED / VIOLATED). A missing record never proves something did not happen; nothing is
SATISFIED because "nothing looked wrong". Each rule gets `result`, a one-line `reason` and `source_record` (file and
item).

Definitions: first/last commit = earliest/latest `commit.committer.date` in `commits.json` (UTC). Requirement edit =
a changelog item of a scored key with field `summary` or `description`, dated at or before the cutoff. History known
= `reconstruction_status: reconstructed`; anything else is unknown. "After" = strictly later. Several scored keys:
decide each, then VIOLATED if any is, else INSUFFICIENT_EVIDENCE if any is, else SATISFIED.

| rule | outcome |
| --- | --- |
| C1 | per scored key: an edit after the first commit → VIOLATED (name field and time); none and history known → SATISFIED; none and history unknown → INSUFFICIENT_EVIDENCE ("edit history unknown (<status>)"); no scored key → INSUFFICIENT_EVIDENCE "no scored key". A VIOLATED from a key with known history stands even if another key's history is unknown |
| C2 | always applies. A changed file (`filename`, or `previous_filename` for a rename) equal to a `governance_paths` entry in `sources/effective_policy.yaml`, or under an entry ending `/**` → VIOLATED naming the file; none → SATISFIED; `files.json` missing → INSUFFICIENT_EVIDENCE |
| C5 | open `sources/CODEOWNERS_at_base.txt` every time. `NO CODEOWNERS FILE AT BASE` → NOT_APPLICABLE "no CODEOWNERS file at the base commit". Any CODEOWNERS content → stop, tell the user to ask Saleha, mark the rule `unsure` in the reason |
| C6 | as C1 with the **last** commit |
| C7 | NOT_APPLICABLE "no requirement asks for test evidence"; if a scored key's issue text requires test evidence → INSUFFICIENT_EVIDENCE, quote it in the reason |
| C9 | below |

**C9.** Changed entities = functions and methods (not classes, not module-level code) that the PR adds or
modifies in `.py` files under the analysis root, not in test files (`tests/` in the path, `test_*.py`, `*_test.py`,
`conftest.py`), not deleted ones. Any change inside a function's or method's body counts as modifying it,
**including docstring or comment lines**; the innermost function or method holding the changed line is the changed
entity. An entity is explained when (a) a commit that touched it has a Jira key in its
message (check with `git -C R log --format='%h %s' <merge_base_sha>..H -L:<name>:<file>` or the commits' diffs),
and (b) for one of those keys it is in a `relevant` list of one of that key's criteria, or is a mechanical
follow-on of such an entity (write "follows from <entity>" in the reason).

| situation | C9 |
| --- | --- |
| no non-test function or method under the analysis root changed | NOT_APPLICABLE |
| some entity fails (a), or passes (a) but fails (b) for a key whose issue text you could label | VIOLATED, naming up to 3 entities and why |
| none VIOLATED, but (b) cannot be judged for some entity (key not scored, issue text unavailable) | INSUFFICIENT_EVIDENCE |
| every changed entity explained | SATISFIED |

A PR with no Jira key anywhere: every entity fails (a), so C9 is VIOLATED.

### 3.5 Partial verdict (v1 section 5)

Computed from your C1, C2, C5, C6, C9 only, first matching row: C5 VIOLATED → FAIL; any of C1, C2, C6, C9 VIOLATED →
REVIEW; any of C1, C2, C5, C6, C9 INSUFFICIENT_EVIDENCE → UNKNOWN; otherwise PASS. Reason names the deciding rule
("REVIEW: C2 VIOLATED").

### 3.6 Check, then commit the draft

```bash
python scripts/check_silver.py --facts C          # mechanical facts: compare with your labels
python scripts/check_silver.py C/silver/<L>.draft.yaml
```

- Fix every `ERROR` (format, enums, criteria order/text, label_refs, tests marked relevant, empty C3/C4/C8).
- For every `MISMATCH`, re-read the named source. If your label was wrong, fix it. If you still hold it, keep it
  and add `{check: <rule>, reason: <why, citing the source>}` under `silver.overrides`. Never change a label just
  to silence the checker without re-reading the evidence.
- Repeat until the checker prints PASS (overrides allowed). Set `silver.draft_minutes`.

```bash
git add C/silver/<L>.draft.yaml
git commit -m "label(<CASE_ID>): silver draft <L>"
git push origin silver/<L>
```

### 3.7 Hand over

Tell the user, briefly: the verdict; every field marked `unsure`; every `no_match` and `INDETERMINATE`; every key
not `relevant`; every override; the C9 changed entities and how each is explained. Then offer the review.

## 4. Review mode: the human decides, you record

The reviewer is the labeller (`L`). Walk them through the draft in five short batches, showing for each item the
label, the exact evidence (file and lines, or the issue sentence) and your confidence:

1. Jira keys and relevance.
2. Each criterion: its text, the relevant entities with the key lines of their bodies, no-match search records.
3. C1 and C6 with the edit times and commit times; C2 with the changed files; C5 with the CODEOWNERS line; C7.
4. C9: every changed entity and its explanation.
5. The verdict.

After each batch ask: accept, or what to change. Apply **only** the reviewer's decisions; do not change anything
on your own in review mode. If the reviewer's change contradicts the evidence or the guidelines, say so once with
the source, then record what the reviewer decides.

Then write `C/silver/<L>.yaml` = the draft plus the reviewer's changes, with `silver.reviewer` (full name),
`silver.reviewed_on`, `minutes_spent` (ask the reviewer for their review minutes), and `silver.changed_fields`
listing every changed field (`jira_links.<KEY>`, `rules.<Cn>`, `overall_verdict`, `semantic.<criterion_id>`).

```bash
python scripts/check_silver.py C/silver/<L>.yaml   # must PASS
git add C/silver/<L>.yaml
git commit -m "label(<CASE_ID>): silver <L>"
git push origin silver/<L>
```

After this commit the file is never edited. A mistake found later goes to Areej, who records it in
`adjudicated.yaml`. Do not open or discuss the other labeller's file for this case.
