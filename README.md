# CodeAtlas evaluation dataset (FYP-1)

Splits: `eval/cases/` = pilot (real public PRs), `eval/challenge/` = challenge (purposive real or constructed).
Rules and labelling: see `eval/LABELLING_GUIDE.md`. Sampling: see `eval/SAMPLING.md`. Data collection: see
`eval/results/dataset_collection_yusra.md`; integrity fixes and team decisions: `eval/results/dataset_integrity_fixes.md`.
Real identities are kept outside this repo: `scripts/pseudonymise.py` replaces e-mail addresses and GitHub logins with
pseudonyms (user-01, user-02, ...) and keeps the map in `../codeatlas-local/pseudonyms.yaml`. Raw evidence
(`sources/`, `eval/pool/raw/`, `eval/repos/`) is never committed; `scripts/audit_private.py` checks before a push.
Labels are silver labels (from 28 Nov 2026; approved by Dr. Ali Zeeshan Ijaz on 26 Nov): drafted by Claude with
`.claude/skills/codeatlas-silver-label/SKILL.md`, reviewed and signed by a named labeller (S = Saleha, Y = Yusra), checked
with `scripts/check_silver.py` and adjudicated by Areej. No CodeAtlas output is ever used in a label. Labels are
locked and adjudicated (git tag) before any CodeAtlas run is opened or scored.
