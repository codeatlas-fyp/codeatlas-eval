# Challenge-set findings

## F1. Criteria splitter does not parse Jira wiki markup (*heading*, '# ' numbered items); all 12 keyed sandbox issues collapse to 1 criterion

Found 2 Dec 2026 while building the packets (`scripts/prepare_packets.py` with CodeAtlas `scripts/prepare_case.py`, commit b0a605bf1095, sha256 4b4dba9913bd, the same tool and commit as the real-case packets).

**FYP-2 item.**

**Limitation (for the limitations section).** `split_criteria` in `src/codeatlas/analyze/criteria.py` (CodeAtlas b0a605bf, called by `scripts/prepare_case.py`) splits issue text into items only after a line that is exactly "Acceptance criteria", "Acceptance", "AC" or "Criteria" (optional colon) and only at lines starting with `-`, `*`, `+`, `•`, `1.` or `1)` followed by a space, otherwise at sentence ends (`.`, `!` or `?`, whitespace, a capital letter); it does not recognise the Jira wiki heading `*Acceptance criteria*`, `# ` numbered items or blank lines, so the raw REST v2 text of each sandbox issue becomes a single criterion.

**Affects:** sandbox (Jira Cloud wiki markup); does not affect the 28 real cases (checked by Yusra).

**Evidence.** In each of the 12 keyed cases `packet/criteria.csv` has one row whose `criterion_text` is the raw Jira REST v2 text with no normalisation: it equals `packet/issue_text_<KEY>.txt`, which is the frozen cutoff text (`sources/jira_<KEY>_at_cutoff.txt` after its header; the two differ only in line endings) and contains the REST `description` verbatim, with `*Acceptance criteria*` and its `# ` items.

**Decision (2 Dec 2026).** The packets are kept exactly as CodeAtlas produces them, so the semantic labels join with CodeAtlas's own criterion ids. Each EXPECTED.md lists the issue's numbered items under "Issue criteria (human reading)". On the single combined criterion, relevant = the function the issue names. In CH-11 (SMS reminder, item 2) and CH-14 (unknown borrower_id raises KeyError, item 3) those items are merged into one criterion, not separately scorable: a limitation caused by the splitter, not a label decision. No SBX issue text is edited: anything after the freeze would change the evidence.

| case | numbered items as written | criteria from the splitter |
|---|---|---|
| CH-01 | 3 | 1 |
| CH-02 | 3 | 1 |
| CH-03 | 2 | 1 |
| CH-06 | 2 | 1 |
| CH-08 | 2 | 1 |
| CH-11 | 2 | 1 |
| CH-13 | 2 | 1 |
| CH-14 | 3 | 1 |
| CH-15 | 2 | 1 |
| CH-16 | 2 | 1 |
| CH-17 | 2 | 1 |
| CH-18-R | 2 | 1 |

**Example: SBX-74 (CH-11).** Raw text given to `prepare_case.py` (`packet/issue_text_SBX-74.txt`):

```text
Due dates on open days, with a reminder

As a borrower, I want my due date to fall on a day the library is open, and to be reminded when it arrives.

*Acceptance criteria*

# Given a loan whose due date falls on a Saturday, when Loan.due_date (loans.py) is called, then it returns the following Monday.
# Given an open loan, on its due date the borrower receives an SMS reminder.
```

What the splitter returned (`packet/criteria.csv`):

| criterion_id | criterion_text |
|---|---|
| SBX-74:v1:ac1 | Due dates on open days, with a reminder ⏎  ⏎ As a borrower, I want my due date to fall on a day the library is open, and to be reminded when it arrives. ⏎  ⏎ *Acceptance criteria* ⏎  ⏎ # Given a loan whose due date falls on a Saturday, when Loan.due_date (loans.py) is called, then it returns the following Monday. ⏎ # Given an open loan, on its due date the borrower receives an SMS reminder. |

The text has two numbered items (Saturday due date moves to Monday; SMS reminder); the splitter returned one criterion holding both.

**Fix (FYP-2).** In CodeAtlas: make `split_criteria` read the Jira wiki heading `*...*` and `#` list items; then rebuild the challenge packets and redo the challenge semantic labels.
