"""Versioned eligibility and mandatory D7 release identity; no label reads."""

import json
import re

import governance_binding as binding

MASK_VERSION = "governance-metric-eligibility@1"
MASK = {
    "version": MASK_VERSION,
    "exclusions": {
        cid: {
            "metrics": ["C9", "verdict", "criterion_dependent"],
            "reason": "pending re-adjudication of changed criteria",
        }
        for cid in ("AF-03", "AF-R03", "AR-05")
    },
}
SIDECAR_VERSION = "governance-d7-sidecar@1"
MANIFEST_VERSION = "governance-release-manifest@1"


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


MASK_SHA256 = binding.sha(canonical(MASK))


def exclusion(case_id, metric):
    item = MASK["exclusions"].get(case_id, {})
    return item.get("reason", "") if metric in item.get("metrics", []) else ""


def record_hashes(records, ids):
    paths = {p.parent.name: p for p in (records / "cases").glob("*/run.json")}
    if set(paths) != set(ids):
        raise binding.BindingError("D7 record membership mismatch")
    return {cid: binding.sha(paths[cid].read_bytes()) for cid in sorted(ids)}


def context(config, config_sha256, records, metadata):
    for field in ("candidate_sha", "eval_candidate_sha"):
        if not re.fullmatch(r"[0-9a-f]{40}", config.get(field, "")):
            raise binding.BindingError("D7 exact merged revisions required")
    if not re.fullmatch(r"[0-9a-f]{64}", config_sha256):
        raise binding.BindingError("D7 config identity required")
    ids = config["case_ids"]
    if not ids or len(ids) != len(set(ids)) or set(config["policy_hashes"]) != set(ids):
        raise binding.BindingError("D7 cohort/policy membership mismatch")
    policies = metadata.get("policy_bindings", [])
    if len(policies) != len(ids) or {p["case_id"] for p in policies} != set(ids):
        raise binding.BindingError("D7 verified policy bindings required")
    return {
        # Execution SHA is the CodeAtlas revision used in the stored run records.
        "run_sha": config["candidate_sha"],
        "merged_shas": {
            "application": config["candidate_sha"],
            "evaluator": config["eval_candidate_sha"],
        },
        "config_sha256": config_sha256,
        "policy_hashes": config["policy_hashes"],
        "policy_bindings": policies,
        "metric_eligibility": {"version": MASK_VERSION, "sha256": MASK_SHA256},
        "record_sha256": record_hashes(records, ids),
        "input_bindings": metadata,
    }


def seal_records(config, config_sha256, records, metadata):
    """Metadata-only finalisation after collection and a fresh bind_inputs check."""
    expected = context(config, config_sha256, records, metadata)
    sidecar = records / "d7-sidecar.json"
    manifest = records / "release-manifest.json"
    if sidecar.exists() or manifest.exists():
        raise binding.BindingError("D7 sealing would overwrite existing evidence")
    raw = canonical({"version": SIDECAR_VERSION, **expected}) + b"\n"
    # Both are new artifacts; an interrupted seal fails closed at verification.
    with sidecar.open("xb") as stream:
        stream.write(raw)
    document = {
        "version": MANIFEST_VERSION,
        **expected,
        "d7_sidecar": {"path": "d7-sidecar.json", "sha256": binding.sha(raw)},
    }
    with manifest.open("xb") as stream:
        stream.write(canonical(document) + b"\n")
    return binding.sha(manifest.read_bytes())


def verify_records(config, config_sha256, records, metadata, expected_manifest_sha256):
    """Recompute context; never trust a self-declared successful check."""
    expected = context(config, config_sha256, records, metadata)
    manifest_path = records / "release-manifest.json"
    manifest_raw = binding.pinned_file(manifest_path, expected_manifest_sha256)
    manifest = json.loads(manifest_raw)
    if manifest.get("version") != MANIFEST_VERSION:
        raise binding.BindingError("D7 release manifest version mismatch")
    descriptor = manifest.get("d7_sidecar", {})
    if descriptor.get("path") != "d7-sidecar.json":
        raise binding.BindingError("D7 sidecar missing or unbound")
    raw = binding.pinned_file(records / "d7-sidecar.json", descriptor.get("sha256"))
    sidecar = json.loads(raw)
    if sidecar != {"version": SIDECAR_VERSION, **expected}:
        raise binding.BindingError("D7 sidecar identity/binding mismatch")
    if manifest != {
        "version": MANIFEST_VERSION,
        **expected,
        "d7_sidecar": descriptor,
    }:
        raise binding.BindingError("D7 final manifest identity/binding mismatch")
    return {
        "release_manifest_sha256": binding.sha(manifest_raw),
        "d7_sidecar_sha256": binding.sha(raw),
        "metric_eligibility_version": MASK_VERSION,
        "metric_eligibility_sha256": MASK_SHA256,
    }
