# V2 scorer safeguards

Challenge scoring retains PR11 safeguards at 3d0b5e0, adds explicit category validation and represents missing/malformed run artifacts as full-denominator mismatches. Such outputs remain refused for publication through revision/identity rejection. Missing manifest rows/folders still stop scoring. Original published artifacts remain unchanged; corrected rescoring is external and revisioned.

Governance V1 score_governance.py remains the legacy reference projection. New governance_release.py is the guarded V2 entrypoint: explicit exact cohort, CodeAtlas/evaluator revisions, policy hashes, definition hash and scoring-approval SHA; all record validation precedes reference reads. Failed/refused results remain in eligible denominators; original18 and full cohort are separate; Wilson intervals and completed-only/decided views are secondary. Definitions hash is fixed in code. Real governance scoring is not run during readiness.

Custom challenge cohorts require an explicit policy; no silent or publishable policy bypass exists. Unsupported categories are rejected. Both scorers preserve their separate cohort contracts. Only challenge expected outcomes are read for challenge rescoring.
