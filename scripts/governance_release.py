"""Guarded governance V2 scoring. Never invoked on real governance labels during readiness."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path

import governance_binding as binding
import governance_prerun as prerun
import score_governance as legacy
import yaml

DEFINITIONS_SHA256 = "9ff3c3f86ccddfe2d1fcc099b6e640409fc0358357e20570fb67f92254735d98"
RULE_DECIDED = {"SATISFIED", "VIOLATED"}
VERDICT_DECIDED = {"PASS", "FAIL", "REVIEW"}


class InvalidRelease(ValueError):
    pass


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cohort(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    ids = [r.get("case_id", "") for r in rows]
    if (
        not ids
        or any(not isinstance(i, str) or not i.strip() or i != i.strip() for i in ids)
        or len(set(ids)) != len(ids)
    ):
        raise InvalidRelease("missing, empty or duplicate cohort identity")
    if any(i == "AF-D01" or i.startswith("CH-") for i in ids):
        raise InvalidRelease("development/challenge cohort cannot enter governance")
    return ids


def validate_records(config, records, ids, *, record_sha256=None):
    if set(ids) != set(config["case_ids"]):
        raise InvalidRelease("cohort/config membership differs")
    if config.get("scoring_definitions_sha256") != DEFINITIONS_SHA256:
        raise InvalidRelease("scoring definitions missing or incompatible")
    sha = config.get("candidate_sha")
    if not isinstance(sha, str) or len(sha) != 40:
        raise InvalidRelease("exact CodeAtlas revision required")
    if not config.get("eval_candidate_sha"):
        raise InvalidRelease("evaluator revision required")
    found = {f.parent.name: f for f in (records / "cases").glob("*/run.json")}
    if set(found) != set(ids):
        raise InvalidRelease("missing or unrecognized run identities")
    checked = {}
    problems = []
    for cid in ids:
        raw = found[cid].read_bytes()
        if record_sha256 is not None:
            record_sha256[cid] = binding.sha(raw)
        run = json.loads(raw.decode("utf-8"))
        error = ""
        if run.get("case_id") != cid:
            error = "case identity mismatch"
        elif run.get("codeatlas_sha") != sha:
            error = "revision mismatch"
        elif (
            not config.get("policy_hashes", {}).get(cid)
            or run.get("policy_sha256") != config["policy_hashes"][cid]
        ):
            error = "policy hash mismatch"
        elif run.get("set") != "scored":
            error = "wrong cohort set"
        elif run.get("status") != "ok":
            error = "failed/refused run"
        checked[cid] = (run, error)
        if error and error != "failed/refused run":
            problems.append({"case_id": cid, "error": error})
    return checked, problems


def measure(rows, decided, abstained):
    n = len(rows)
    dec = [r for r in rows if r["valid"] and r["predicted"] in decided]
    complete = [r for r in rows if r["valid"]]
    return {
        "primary_full_denominator": legacy.rate(sum(r["match"] for r in rows), n),
        "secondary_decided_agreement": legacy.rate(
            sum(r["match"] for r in dec), len(dec)
        ),
        "secondary_decided_coverage": legacy.rate(len(dec), n),
        "secondary_completed_only": legacy.rate(
            sum(r["match"] for r in complete), len(complete)
        ),
        "abstained": sum(r["valid"] and r["predicted"] == abstained for r in rows),
        "not_applicable": sum(
            r["valid"] and r["predicted"] == "NOT_APPLICABLE" for r in rows
        ),
        "no_result": sum(not r["valid"] for r in rows),
    }


def score_release(
    cases,
    scope_path,
    checked,
    ids,
    original18,
    *,
    reference_bytes=None,
    packet_masks=None,
):
    if not isinstance(reference_bytes, binding.BoundReferences) or packet_masks is None:
        raise InvalidRelease("bound reference and packet inputs required")
    if len(original18) != 18 or not set(original18).issubset(ids):
        raise InvalidRelease(
            "original 18 cohort must be explicit, unique and within full cohort"
        )
    estimable = legacy.estimable_rules(
        yaml.safe_load(reference_bytes.scope_bytes) or {}
    )
    rows = []
    verdicts = []
    exclusions = []
    reference_masks = []
    for cid in ids:
        case = yaml.safe_load(reference_bytes.case_bytes[cid]) or {}
        adj = (
            yaml.safe_load(reference_bytes[f"eval/cases/{cid}/adjudicated.yaml"]) or {}
        )
        if case.get("case_id") != cid or adj.get("case_id") != cid:
            raise InvalidRelease("reference/case identity mismatch")
        final = adj.get("final") or {}
        keys, unknown = legacy.scored_keys(case, final)
        refs, _ = legacy.reference_rules(final, keys, unknown, True)
        run, error = checked[cid]
        valid = not error
        results = run.get("results") or []
        names = [x.get("case") for x in results]
        if len(set(names)) != len(names):
            raise InvalidRelease("duplicate rule identity")
        predictions = {x["case"]: x for x in results}
        ref_exclusion = ""
        if adj.get("indeterminate") is True:
            ref_exclusion = "indeterminate reference"
        elif cid in reference_bytes.stale_cases:
            ref_exclusion = "stale reference"
        elif case.get("historical_diff_status") != "verified":
            ref_exclusion = "unverified historical diff"
        for rule in legacy.RULES:
            metric_exclusion = prerun.exclusion(cid, rule)
            reference_masks.append(
                {
                    "case_id": cid,
                    "rule": rule,
                    "eligible": not ref_exclusion and refs[rule] in legacy.OUTCOMES,
                    "reason": ref_exclusion
                    or (
                        "invalid reference outcome"
                        if refs[rule] not in legacy.OUTCOMES
                        else ""
                    ),
                }
            )
            if (
                ref_exclusion
                or metric_exclusion
                or not estimable[rule]
                or refs[rule] not in legacy.OUTCOMES
            ):
                exclusions.append(
                    {
                        "case_id": cid,
                        "rule": rule,
                        "reason": metric_exclusion
                        or ref_exclusion
                        or "not reference-eligible/estimable",
                    }
                )
                continue
            pred = (predictions.get(rule) or {}).get("outcome", "") if valid else ""
            rows.append(
                {
                    "case_id": cid,
                    "rule": rule,
                    "reference": refs[rule],
                    "predicted": pred,
                    "valid": valid and pred in legacy.OUTCOMES,
                    "match": valid and pred == refs[rule],
                    "error": error,
                }
            )
        ref = (final.get("overall_verdict") or {}).get("verdict", "")
        reference_masks.append(
            {
                "case_id": cid,
                "rule": "verdict",
                "eligible": not ref_exclusion and ref in legacy.VERDICTS,
                "reason": ref_exclusion
                or ("invalid reference verdict" if ref not in legacy.VERDICTS else ""),
            }
        )
        verdict_exclusion = prerun.exclusion(cid, "verdict")
        if ref_exclusion or verdict_exclusion or ref not in legacy.VERDICTS:
            exclusions.append(
                {
                    "case_id": cid,
                    "rule": "verdict",
                    "reason": verdict_exclusion
                    or ref_exclusion
                    or "invalid reference verdict",
                }
            )
            continue
        pred = (run.get("verdict") or {}).get("value", "") if valid else ""
        verdicts.append(
            {
                "case_id": cid,
                "reference": ref,
                "predicted": pred,
                "valid": valid and pred in legacy.VERDICTS,
                "match": valid and pred == ref,
                "error": error,
            }
        )
    views = {}
    for label, members in [("full_cohort", ids), ("original_v1_18", original18)]:
        rr = [r for r in rows if r["case_id"] in members]
        vv = [r for r in verdicts if r["case_id"] in members]
        counts = {}
        for metric in (*legacy.RULES, "verdict"):
            included = (
                len(vv) if metric == "verdict" else sum(x["rule"] == metric for x in rr)
            )
            counts[metric] = {
                "cohort": len(members),
                "included": included,
                "excluded": len(members) - included,
                "exclusions": [
                    x
                    for x in exclusions
                    if x["case_id"] in members and x["rule"] == metric
                ],
            }
        criterion_exclusions = [
            {
                "case_id": cid,
                "reason": prerun.exclusion(cid, "criterion_dependent")
                or packet_masks[cid]["reason"],
            }
            for cid in members
            if prerun.exclusion(cid, "criterion_dependent")
            or not packet_masks[cid]["criterion_metrics_eligible"]
        ]
        counts["criterion_dependent"] = {
            "cohort": len(members),
            "included": len(members) - len(criterion_exclusions),
            "excluded": len(criterion_exclusions),
            "exclusions": criterion_exclusions,
            "implemented": False,
        }
        views[label] = {
            "metric_denominators": counts,
            "cohort_n": len(members),
            "rules": measure(rr, RULE_DECIDED, "INSUFFICIENT_EVIDENCE"),
            "verdict": measure(vv, VERDICT_DECIDED, "UNKNOWN"),
            "per_rule": {
                rule: measure(
                    [x for x in rr if x["rule"] == rule],
                    RULE_DECIDED,
                    "INSUFFICIENT_EVIDENCE",
                )
                for rule in legacy.RULES
            },
        }
    return {
        "metric_eligibility_mask": prerun.MASK,
        "metric_eligibility_sha256": prerun.MASK_SHA256,
        "views": views,
        "rule_rows": rows,
        "verdict_rows": verdicts,
        "reference_exclusions": exclusions,
        "reference_eligibility_mask": reference_masks,
        "v2_estimability_mask": {rule: bool(estimable[rule]) for rule in legacy.RULES},
        "criterion_metric_masks": packet_masks,
        "excluded_criterion_metrics": [
            {
                "case_id": cid,
                "metric_family": "criterion_dependent",
                "reason": mask["reason"],
            }
            for cid, mask in packet_masks.items()
            if not mask["criterion_metrics_eligible"]
        ],
        "criterion_metrics_implemented": False,
        "published_v1_verdict": "6/18 (quoted as published; not recomputed)",
        "definitions_sha256": DEFINITIONS_SHA256,
    }


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--config", type=Path, required=True)
    a.add_argument("--config-sha256", required=True)
    a.add_argument(
        "--release-manifest-sha256",
        help="Required for scoring: independently supplied SHA-256 of raw release-manifest.json bytes",
    )
    a.add_argument("--definitions", type=Path, required=True)
    a.add_argument("--cohort", type=Path, required=True)
    a.add_argument("--original18", type=Path, required=True)
    a.add_argument("--records", type=Path, required=True)
    a.add_argument("--cases", type=Path, required=True)
    a.add_argument("--scope", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--approval", type=Path)
    a.add_argument(
        "--seal-records",
        action="store_true",
        help="Bind D7 sidecar and final manifest only; no scoring or approval required",
    )
    a.add_argument("--reference-manifest", type=Path, required=True)
    a.add_argument("--packet-manifest", type=Path, required=True)
    a.add_argument("--reference-repo", type=Path, default=legacy.ROOT)
    a.add_argument("--packet-disposition", type=Path)
    args = a.parse_args(argv)
    try:
        if (
            digest(args.config) != args.config_sha256
            or digest(args.definitions) != DEFINITIONS_SHA256
        ):
            raise InvalidRelease("config/definition hash mismatch")
        config = json.loads(args.config.read_text(encoding="utf-8"))
        sha = config["candidate_sha"]
        current = subprocess.check_output(
            [
                "git",
                "-C",
                str(Path(__file__).resolve().parent.parent),
                "rev-parse",
                "HEAD",
            ],
            text=True,
        ).strip()
        if current != config["eval_candidate_sha"]:
            raise InvalidRelease("evaluator revision mismatch")
        if not args.seal_records and (
            args.approval is None
            or args.approval.read_text(encoding="utf-8").strip() != sha
        ):
            raise InvalidRelease("scoring approval SHA missing/mismatched")
        binding.pinned_file(args.cohort, config.get("cohort_sha256"))
        binding.pinned_file(args.original18, config.get("original18_sha256"))
        if Path(config["cases_root"]).resolve() != args.cases.resolve():
            raise InvalidRelease("case input root mismatch")
        ids = cohort(args.cohort)
        record_sha256 = {}
        checked, problems = validate_records(
            config, args.records, ids, record_sha256=record_sha256
        )
        # Bind exact input bytes before parsing reference decisions.
        reference_bytes, packet_masks, binding_metadata = binding.bind_inputs(
            config,
            args.scope,
            args.reference_manifest,
            args.packet_manifest,
            args.reference_repo,
            ids,
            args.out,
            [
                legacy.OUT,
                args.reference_repo / "eval" / "results" / "governance_fyp1_v1",
                args.cases.parent / "results" / "governance_fyp1_v1",
            ],
            args.packet_disposition,
        )
        if args.seal_records:
            if problems:
                raise InvalidRelease("invalid run identities cannot be sealed")
            manifest_sha = prerun.seal_records(
                config,
                args.config_sha256,
                args.records,
                binding_metadata,
                record_sha256,
            )
            print("D7 SEALED (metadata only):", manifest_sha)
            return 0
        release_identity = prerun.verify_records(
            config,
            args.config_sha256,
            args.records,
            binding_metadata,
            args.release_manifest_sha256,
            record_sha256,
        )
        result = score_release(
            args.cases,
            args.scope,
            checked,
            ids,
            cohort(args.original18),
            reference_bytes=reference_bytes,
            packet_masks=packet_masks,
        )
        result["invalid_run_identities"] = problems
        result["input_bindings"] = binding_metadata
        result["release_identity"] = release_identity
        result["codeatlas_sha"] = sha
        result["eval_sha"] = current
        result["publishable"] = not problems
        if args.out.exists():
            raise InvalidRelease("output already exists; preserve original results")
        args.out.mkdir(parents=True)
        (args.out / "metrics.json").write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8"
        )
        return 1 if problems else 0
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        print("REFUSED:", error)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
