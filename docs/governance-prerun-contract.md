# Governance pre-run contract

V2 only: the legacy `score_governance.py` and published V1 outputs are unchanged.

## Eligibility

`governance-metric-eligibility@1` is the canonical JSON mask in
`scripts/governance_prerun.py`. Its SHA-256 hashes sorted, compact UTF-8 JSON.
AF-03, AF-R03 and AR-05 are excluded from stored C9 comparisons, overall verdict
comparisons and criterion-dependent metrics pending re-adjudication. They are
not relabelled UNKNOWN. Other rules and other cases retain their existing
reference eligibility and estimability checks. Failed/refused eligible runs stay
in the full denominator. Both full-cohort and original-18 views include per-metric
cohort, included and excluded counts and exclusion reasons. Criterion-dependent
counts describe eligibility only: criterion metrics remain unimplemented.

## Mandatory D7 artifacts

After collection, use the existing `governance_release.py` arguments with
`--seal-records` (omit `--approval`). This calls the unchanged `bind_inputs`
guards, validates record identities, and creates new `d7-sidecar.json` and
`release-manifest.json` in the records root. This mode computes no scores, parses
no reference decisions, needs no approval file and refuses existing artifacts.
It does not alter the collector's original `manifest.json` or any run record.

The sidecar carries version `governance-d7-sidecar@1`, execution `run_sha` (the
stored CodeAtlas revision, not an invented separate collection ID), application
and evaluator merged SHAs, exact config byte hash, per-case policy hashes and
verified policy identities, mask version/hash, exact per-case run-record byte
hashes, and the complete freshly verified D7 input-binding metadata. The final
`governance-release-manifest@1` repeats the context and pins the sidecar hash.
Record hashes distinguish stored collections even when execution SHAs match.
The config must name the actual final application/evaluator revisions; after
merging this PR regenerate revision-bound proposed manifests, never reuse an
older candidate config as final.

Normal V2 scoring retains its existing explicit approval check, then recomputes
D7 inputs and verifies both mandatory artifacts before comparing labels. Missing
manifest/sidecar, absent hash, wrong path, changed artifact, unsupported version,
unbound/mismatched run/config/revision/policy/mask/input/record identities refuse
with nonzero exit and no scoring output. Rehashing a tampered sidecar cannot
bypass comparison with freshly derived context. The metrics output records the
final manifest and sidecar hashes. These artifacts are integrity bindings, not
approval or signatures; producing them does not authorize an official run.

## TECH-006 disposition: defer with disclosure

Read records: application `docs/specs/frozen-c1-c6-history.md` and
`docs/v2-handover/PHASE1_RELEASE_STATUS.md` at
34350f052581099831e8f66a91927e26f33d8766. Frozen6 implementation and tests exist,
but the original TECH-006 fixture evidence and 29-key inventory remain open
traceability items. No small evaluator-only fix establishes that evidence. This
PR does not close TECH-006 or infer missing inventory from implementation tests.
No application change is proposed; a separate evidence follow-up is required.

The stale `_corroborated_body_keys` docstring is a separate application follow-up
and is intentionally untouched.

## Limits

The guarded V2 CLI is the release entrypoint. Its pure `score_release` aggregation
helper remains usable with synthetic bound inputs for tests; callers must not
use that helper to bypass the CLI release gates. Legacy V1 scoring is unchanged.
The sidecar is byte-sensitive: exact-byte LF evaluator checkouts remain required
for the unchanged mandatory exclusion guard. No policy-hash allowances or guard
constants are broadened. No labels, reference/case/policy/packet/cohort bytes are
changed by this PR.


## Independently pinned final-manifest bytes

Normal scoring additionally requires `--release-manifest-sha256 <SHA-256>`,
provided independently just like `--config-sha256`. Preserve the manifest hash
returned by the metadata sealing step in the reviewed external run record; do
not derive the expected pin from an untrusted manifest at scoring time. Before
JSON parsing or any field comparison, the unchanged `pinned_file` guard checks
raw `release-manifest.json` bytes against this expected hash. Missing, malformed,
wrong pins and even whitespace-only changes refuse with nonzero exit before
label comparison. The manifest never contains its own hash. The accepted raw
manifest hash remains recorded in the scoring result. `--seal-records` remains
metadata-only and needs neither the manifest pin nor scoring approval.

Six additional subprocess-level synthetic CLI tests cover whitespace tampering,
missing/wrong/malformed pins, correct-pin acceptance, and unchanged sealing.
