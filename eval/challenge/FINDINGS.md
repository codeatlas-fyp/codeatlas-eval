# Challenge-set findings

## F1. Criteria splitter does not parse Jira wiki markup (*heading*, '# ' numbered items); all 12 keyed sandbox issues collapse to 1 criterion

Found 2 Dec 2026 while building the packets (`scripts/prepare_packets.py` with CodeAtlas `scripts/prepare_case.py`, commit b0a605bf1095, sha256 4b4dba9913bd, the same tool and commit as the real-case packets).

**What happens.** Jira REST v2 returns the description as wiki markup: the heading is `*Acceptance criteria*` and the items are `# Given ...`. `codeatlas.analyze.criteria.split_criteria` only recognises a heading line that is exactly `Acceptance criteria` (optional colon, no asterisks) followed by `-`, `*`, `+`, `•` or `1.`/`1)` items. With no heading found it falls back to a sentence split, which breaks only where `.`/`!`/`?` is followed by whitespace and a capital letter; every sentence here is followed by a newline and `*` or `#`, so nothing splits and the whole issue (title, story and criteria) becomes `SBX-n:v1:ac1`.

**Decision (2 Dec 2026).** The packets are kept exactly as CodeAtlas produces them, so the semantic labels join with CodeAtlas's own criterion ids. Each EXPECTED.md lists the issue's real criteria under "Issue criteria (human reading)". On the single combined criterion, relevant = the function the issue names. The no-match criteria of CH-11 (SMS reminder) and CH-14 (unknown borrower_id raises KeyError) are merged into their combined criterion and cannot be scored separately: a limitation caused by the splitter, not a label decision.

| case | criteria as written | criteria from the splitter |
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

Expected from the text: two criteria, `ac1` (Saturday due date moves to Monday: `Loan.due_date`) and `ac2` (SMS reminder: no match).

**Scope.** Not checked across the real pilot. Real Apache issue text is wiki markup too; where its sentences are followed by a capital letter the sentence fallback still splits them (AF-01: 2 criteria). The SBX issues have no such break, so each collapses to one criterion. A fix belongs in CodeAtlas (read `*heading*` and `#` list items); after a fix the packets would be rebuilt and the challenge semantic labels redone.
