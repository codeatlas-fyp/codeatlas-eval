"""Immutable release inputs; verification never computes evaluation scores."""

import hashlib
import io
import json
import re
import subprocess
from pathlib import Path, PurePosixPath

import yaml

TAG = "silver-reference-fyp1-v1"
LOCKED_TAG_OID = "79d4898ea54a3ac055448f20a283c03885c1e9f3"
REFERENCE_COUNT = 140
SCOPE_SHA256 = "7b87c3e069ddf26b066a17ad55d42dca7267395683f4cb35dbf933f20b2928a8"
HEX64 = re.compile(r"[0-9a-f]{64}")
HEX40 = re.compile(r"[0-9a-f]{40}")
SCORING_DEFINITIONS_SHA256 = (
    "9ff3c3f86ccddfe2d1fcc099b6e640409fc0358357e20570fb67f92254735d98"
)
COHORT_SHA256 = "ef8788115ec9436755f8197ff82c02c3e30b21923dfe0efb32e010a1007a8f7d"
ORIGINAL18_SHA256 = "66a74961ed21b63bee01933e7a503ce8f0c2fbdc0966f20704328ed32dfa5346"
MANDATORY_EXCLUSION_SHA256 = (
    "6388ebe06e6b42f850359d6664d0ce98a7de3a333cc9f4677f9a058d1cf21ccd"
)
EXCLUSION_PATH = (
    Path(__file__).resolve().parents[1] / "eval/protocol/v2-criterion-exclusions.json"
)


class BindingError(ValueError):
    pass


class BoundReferences(dict):
    """Verified blobs plus the exact non-label inputs used for eligibility."""

    def __init__(self, refs, cases, stale, scope):
        super().__init__(refs)
        self.case_bytes = cases
        self.stale_cases = frozenset(stale)
        self.scope_bytes = scope


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pinned_file(path, expected):
    if not isinstance(expected, str) or not HEX64.fullmatch(expected):
        raise BindingError("missing pinned SHA-256")
    data = Path(path).read_bytes()
    if sha(data) != expected:
        raise BindingError("pinned input hash mismatch: " + Path(path).name)
    return data


def git(repo, *args, input=None):
    for attempt in range(2):
        try:
            return subprocess.check_output(
                ["git", "-C", str(repo), *args], input=input, stderr=subprocess.PIPE
            )
        except subprocess.CalledProcessError as error:
            if attempt == 0 and error.returncode & 0xFFFFFFFF == 0xC0000142:
                continue
            raise
    raise BindingError("git process could not start")


def protected_output(out, roots):
    target = Path(out).resolve()
    if any(target.is_relative_to(Path(root).resolve()) for root in roots):
        raise BindingError("output is inside original V1 results tree")


def read_blobs(repo, oids):
    requested = sorted(set(oids))
    if not requested:
        return {}
    raw = git(
        repo, "cat-file", "--batch", input=("\n".join(requested) + "\n").encode("ascii")
    )
    stream = io.BytesIO(raw)
    result = {}
    for expected in requested:
        header = stream.readline().decode("ascii").strip().split()
        if len(header) != 3 or header[0] != expected or header[1] != "blob":
            raise BindingError("locked object is not a readable blob")
        size = int(header[2])
        data = stream.read(size)
        if len(data) != size or stream.read(1) != b"\n":
            raise BindingError("truncated locked blob stream")
        result[expected] = data
    if stream.read():
        raise BindingError("unexpected locked blob data")
    return result


def locked_tree(repo, manifest, config):
    if (
        manifest.get("tag") != TAG
        or manifest.get("tag_oid") != LOCKED_TAG_OID
        or config.get("reference_tag_oid") != LOCKED_TAG_OID
    ):
        raise BindingError("locked reference tag identity mismatch")
    if git(repo, "rev-parse", TAG).decode().strip() != LOCKED_TAG_OID:
        raise BindingError("reference tag moved")
    result = {}
    for line in (
        git(
            repo,
            "ls-tree",
            "-r",
            TAG,
            "--",
            "eval/cases",
            "eval/rules_scope.yaml",
            "eval/policies",
        )
        .decode()
        .splitlines()
    ):
        meta, path = line.split("\t", 1)
        _mode, kind, oid = meta.split()
        if kind == "blob":
            result[path] = oid
    return result


def reference_paths(tree):
    return {
        p
        for p in tree
        if p.endswith("/adjudicated.yaml") or ("/silver/" in p and p.endswith(".yaml"))
    }


def normal(data):
    return data.replace(b"\r\n", b"\n")


def csv_ids(raw):
    import csv

    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    ids = [row.get("case_id", "") for row in rows]
    if (
        not ids
        or len(set(ids)) != len(ids)
        or any(not i or i != i.strip() or "/" in i or "\\" in i for i in ids)
    ):
        raise BindingError("invalid cohort identity")
    return ids


def validate_identity(config):
    for field, path in [
        ("candidate_sha", "application_repo"),
        ("eval_candidate_sha", "evaluator_repo"),
    ]:
        expected = config.get(field)
        if not isinstance(expected, str) or not HEX40.fullmatch(expected):
            raise BindingError("exact release revision required: " + field)
        actual = git(config[path], "show", "-s", "--format=%H", "HEAD").decode().strip()
        if actual != expected:
            raise BindingError("release revision mismatch: " + field)
    if config.get("scoring_definitions_sha256") != SCORING_DEFINITIONS_SHA256:
        raise BindingError("unapproved scoring definitions")
    pinned_file(config["scoring_definitions_path"], SCORING_DEFINITIONS_SHA256)
    if (
        config.get("cohort_sha256") != COHORT_SHA256
        or config.get("original18_sha256") != ORIGINAL18_SHA256
    ):
        raise BindingError("unapproved cohort hash")
    ids = csv_ids(pinned_file(config["cohort_path"], COHORT_SHA256))
    original18 = csv_ids(pinned_file(config["original18_path"], ORIGINAL18_SHA256))
    if (
        len(original18) != 18
        or not set(original18).issubset(ids)
        or ids != config.get("case_ids")
    ):
        raise BindingError("release cohort membership mismatch")
    return ids


def verify_cases(repo, cases_root, ids, manifest, tree, blobs):
    entries = manifest.get("cases", [])
    names = [x.get("case_id") for x in entries]
    if len(set(names)) != len(names) or set(names) != set(ids):
        raise BindingError("case manifest membership mismatch")
    case_bytes = {}
    stale = set()
    baselines = {}
    info = []
    for entry in entries:
        cid = entry["case_id"]
        folder = Path(cases_root) / cid
        case_path = f"eval/cases/{cid}/case.yaml"
        stale_path = f"eval/cases/{cid}/LABELS_STALE.txt"
        packet_path = f"eval/cases/{cid}/packet/criteria.csv"
        if case_path not in tree or entry.get("case_blob_oid") != tree[case_path]:
            raise BindingError("case blob identity mismatch")
        raw = blobs[tree[case_path]]
        if entry.get("case_sha256") != sha(raw):
            raise BindingError("case blob checksum mismatch")
        if not (folder / "case.yaml").is_file() or normal(
            (folder / "case.yaml").read_bytes()
        ) != normal(raw):
            raise BindingError("working case.yaml differs from locked tag")
        case_bytes[cid] = raw
        stale_oid = tree.get(stale_path)
        if entry.get("stale_blob_oid") != stale_oid or entry.get(
            "stale_present"
        ) is not bool(stale_oid):
            raise BindingError("stale-label tag status mismatch")
        working_stale = folder / "LABELS_STALE.txt"
        if working_stale.exists() != bool(stale_oid):
            raise BindingError("working stale-label presence differs from locked tag")
        if stale_oid:
            stale_raw = blobs[stale_oid]
            if entry.get("stale_sha256") != sha(stale_raw) or normal(
                working_stale.read_bytes()
            ) != normal(stale_raw):
                raise BindingError("stale-label bytes differ from locked tag")
            stale.add(cid)
        elif entry.get("stale_sha256") is not None:
            raise BindingError("unexpected stale-label checksum")
        packet_oid = tree.get(packet_path)
        baseline = sha(blobs[packet_oid]) if packet_oid else None
        if (
            entry.get("original_packet_blob_oid") != packet_oid
            or entry.get("original_packet_sha256") != baseline
        ):
            raise BindingError(
                "original packet manifest differs from authoritative tag"
            )
        baselines[cid] = baseline
        info.append(
            {
                "case_id": cid,
                "case_blob_oid": tree[case_path],
                "case_sha256": sha(raw),
                "stale_present": bool(stale_oid),
                "original_packet_sha256": baseline,
            }
        )
    return case_bytes, stale, baselines, info


def policy_hash_form(raw, declared):
    """Only exact tag bytes or a CR-free tag's exact LF-to-CRLF derivation."""
    if declared == sha(raw):
        return "tag-raw"
    if b"\r" not in raw and declared == sha(raw.replace(b"\n", b"\r\n")):
        return "tag-lf-to-crlf"
    raise BindingError(
        "declared policy hash is neither tag-raw nor permitted CRLF derivation"
    )


def verify_policies(repo, ids, cases, manifest, tree, blobs, config):
    paths = {p for p in tree if p.startswith("eval/policies/") and p.endswith(".yaml")}
    entries = manifest.get("policies", [])
    names = [entry.get("path") for entry in entries]
    if not paths or len(set(names)) != len(names) or set(names) != paths:
        raise BindingError("policy manifest membership mismatch")
    policy_bytes = {}
    for entry in entries:
        path = entry["path"]
        if tree[path] not in blobs:
            raise BindingError("policy tag blob missing")
        raw = blobs[tree[path]]
        if entry.get("blob_oid") != tree[path] or entry.get("sha256") != sha(raw):
            raise BindingError("policy tag identity/checksum mismatch")
        working = Path(repo) / path
        if not working.is_file() or normal(working.read_bytes()) != normal(raw):
            raise BindingError("working policy differs from locked tag")
        policy_bytes[path] = raw
    if set(config.get("policy_hashes", {})) != set(ids):
        raise BindingError("policy hash cohort mismatch")
    bindings = []
    for cid in ids:
        case = yaml.safe_load(cases[cid]) or {}
        path = case.get("policy_file")
        raw = policy_bytes.get(path)
        if raw is None:
            raise BindingError(
                "case policy path absent from authoritative policy blobs"
            )
        declared = case.get("policy_sha256")
        configured = config["policy_hashes"].get(cid)
        case_form = policy_hash_form(raw, declared)
        config_form = policy_hash_form(raw, configured)
        if declared != configured:
            raise BindingError("case/config policy hashes disagree")
        bindings.append(
            {
                "case_id": cid,
                "path": path,
                "blob_oid": tree[path],
                "sha256": sha(raw),
                "tag_blob_sha256": sha(raw),
                "derived_crlf_sha256": sha(raw.replace(b"\n", b"\r\n"))
                if b"\r" not in raw
                else None,
                "declared_sha256": declared,
                "config_sha256": configured,
                "matched_form": case_form,
                "config_matched_form": config_form,
                "result": "PASS",
            }
        )
    return bindings


def mandatory_exclusions(config):
    if (
        config.get("criterion_exclusion_disposition_sha256")
        != MANDATORY_EXCLUSION_SHA256
    ):
        raise BindingError("mandatory exclusion disposition missing or unapproved")
    document = json.loads(pinned_file(EXCLUSION_PATH, MANDATORY_EXCLUSION_SHA256))
    entries = document.get("dispositions", {})
    if (
        set(entries) != {"AF-03", "AF-R03", "AR-05"}
        or document.get("metric_family") != "criterion_dependent"
    ):
        raise BindingError("mandatory exclusion membership mismatch")
    if any(
        x.get("decision") != "exclude" or not x.get("reason") for x in entries.values()
    ):
        raise BindingError("mandatory exclusion decision mismatch")
    return entries


def bind_packets(
    manifest_path, config, ids, baselines, mandatory, disposition_path=None
):
    raw = pinned_file(manifest_path, config.get("packet_manifest_sha256"))
    manifest = json.loads(raw)
    entries = manifest.get("cases", [])
    names = [x.get("case_id") for x in entries]
    if len(set(names)) != len(names) or set(names) != set(ids):
        raise BindingError("packet manifest cohort mismatch")
    dispositions = {}
    if disposition_path is not None:
        approved = json.loads(
            pinned_file(disposition_path, config.get("packet_disposition_sha256"))
        )
        if approved.get("approved") is not True or not approved.get("approved_by"):
            raise BindingError("packet disposition is not approved")
        dispositions = approved.get("cases", {})
    elif config.get("packet_disposition_sha256"):
        raise BindingError("pinned packet disposition file missing")
    result = {}
    for entry in entries:
        cid = entry["case_id"]
        current = entry.get("packet_sha256")
        original = baselines[cid]
        if entry.get("adjudicated_packet_sha256") != original:
            raise BindingError(
                "packet baseline differs from authoritative original tag bytes"
            )
        if current is None:
            if entry.get("packet_path") is not None:
                raise BindingError("absent packet has an input path")
        else:
            pinned_file(entry["packet_path"], current)
        compatible = current == original and current is not None
        reason = (
            "packet identical to authoritative adjudicated packet"
            if compatible
            else "no criterion packet exists"
            if current is None and original is None
            else "packet differs from adjudicated packet; approved disposition required"
        )
        disposition = dispositions.get(cid)
        if disposition is not None:
            if (
                disposition.get("packet_sha256") != current
                or disposition.get("adjudicated_packet_sha256") != original
                or disposition.get("reference_manifest_sha256")
                != config.get("reference_manifest_sha256")
                or not disposition.get("reason")
                or disposition.get("criterion_metrics") not in {"allow", "exclude"}
            ):
                raise BindingError("packet disposition identities or decision mismatch")
            compatible = (
                disposition["criterion_metrics"] == "allow" and current is not None
            )
            reason = "approved disposition: " + disposition["reason"]
        if cid in mandatory:
            compatible = False
            reason = "owner D4 mandatory exclusion: " + mandatory[cid]["reason"]
        result[cid] = {
            "packet_sha256": current,
            "adjudicated_packet_sha256": original,
            "packet_manifest_sha256": sha(raw),
            "case_packet_manifest_sha256": sha(
                json.dumps(entry, sort_keys=True, separators=(",", ":")).encode()
            ),
            "criterion_metrics_eligible": compatible,
            "reason": reason,
            "disposition_sha256": config.get("packet_disposition_sha256")
            if disposition
            else None,
            "mandatory_disposition_sha256": MANDATORY_EXCLUSION_SHA256
            if cid in mandatory
            else None,
        }
    return result


def bind_inputs(
    config, scope, references, packets, repo, ids, out, v1_roots, disposition=None
):
    protected_output(out, v1_roots)
    # Cheap/config gates precede any reference blob reads.
    if config.get("scope_sha256") != SCOPE_SHA256:
        raise BindingError("unapproved locked scope hash")
    if validate_identity(config) != list(ids):
        raise BindingError("caller cohort differs from pinned cohort")
    mandatory = mandatory_exclusions(config)
    manifest_raw = pinned_file(references, config.get("reference_manifest_sha256"))
    manifest = json.loads(manifest_raw)
    tree = locked_tree(repo, manifest, config)
    paths = reference_paths(tree)
    entries = manifest.get("references", [])
    names = [x.get("path", "") for x in entries]
    if (
        len(names) != REFERENCE_COUNT
        or len(set(names)) != len(names)
        or set(names) != paths
    ):
        raise BindingError("reference manifest must contain all 140 unique tag files")
    needed = (
        set(paths)
        | {"eval/rules_scope.yaml"}
        | {p for p in tree if p.startswith("eval/policies/") and p.endswith(".yaml")}
    )
    for cid in ids:
        needed.update(
            f"eval/cases/{cid}/" + rel
            for rel in ["case.yaml", "LABELS_STALE.txt", "packet/criteria.csv"]
        )
    if "eval/rules_scope.yaml" not in tree:
        raise BindingError("approved scope absent from locked tag")
    blobs = read_blobs(repo, [tree[path] for path in needed if path in tree])
    approved_scope = blobs[tree["eval/rules_scope.yaml"]]
    if sha(approved_scope) != SCOPE_SHA256:
        raise BindingError("locked scope blob checksum mismatch")
    verified = {}
    for entry in entries:
        path = entry["path"]
        if (
            ".." in PurePosixPath(path).parts
            or PurePosixPath(path).is_absolute()
            or entry.get("blob_oid") != tree[path]
        ):
            raise BindingError("reference blob identity mismatch")
        raw = blobs[tree[path]]
        if sha(raw) != entry.get("sha256"):
            raise BindingError("reference blob checksum mismatch")
        verified[path] = raw
    cases, stale, baselines, info = verify_cases(
        repo, config["cases_root"], ids, manifest, tree, blobs
    )
    policies = verify_policies(repo, ids, cases, manifest, tree, blobs, config)
    masks = bind_packets(packets, config, ids, baselines, mandatory, disposition)
    bound = BoundReferences(verified, cases, stale, approved_scope)
    metadata = {
        "reference_manifest_sha256": sha(manifest_raw),
        "reference_tag_oid": LOCKED_TAG_OID,
        "reference_file_count": len(verified),
        "byte_authority": "locked git blobs",
        "scope_sha256": sha(approved_scope),
        "scope_tag_sha256": sha(approved_scope),
        "packet_manifest_sha256": config["packet_manifest_sha256"],
        "criterion_exclusion_disposition_sha256": MANDATORY_EXCLUSION_SHA256,
        "case_bindings": info,
        "policy_bindings": policies,
        "case_inputs_from_locked_tag": True,
        "stale_cases": sorted(stale),
        "cohort_sha256": COHORT_SHA256,
        "original18_sha256": ORIGINAL18_SHA256,
    }
    return bound, masks, metadata


def propose_reference_manifest(repo, ids):
    """Hash immutable inputs without parsing label decisions; not a run approval."""
    tree = locked_tree(
        repo,
        {"tag": TAG, "tag_oid": LOCKED_TAG_OID},
        {"reference_tag_oid": LOCKED_TAG_OID},
    )
    refs = reference_paths(tree)
    if len(refs) != REFERENCE_COUNT:
        raise BindingError("locked reference inventory is not 140 files")
    policies = {
        p for p in tree if p.startswith("eval/policies/") and p.endswith(".yaml")
    }
    needed = set(refs) | policies
    for cid in ids:
        needed.update(
            f"eval/cases/{cid}/" + rel
            for rel in ["case.yaml", "LABELS_STALE.txt", "packet/criteria.csv"]
        )
    blobs = read_blobs(repo, [tree[x] for x in needed if x in tree])
    entries = []
    for cid in ids:
        stem = f"eval/cases/{cid}/"
        case_oid = tree.get(stem + "case.yaml")
        if case_oid is None:
            raise BindingError("case absent from locked tag")
        stale_oid = tree.get(stem + "LABELS_STALE.txt")
        packet_oid = tree.get(stem + "packet/criteria.csv")
        entries.append(
            {
                "case_id": cid,
                "case_blob_oid": case_oid,
                "case_sha256": sha(blobs[case_oid]),
                "stale_present": bool(stale_oid),
                "stale_blob_oid": stale_oid,
                "stale_sha256": sha(blobs[stale_oid]) if stale_oid else None,
                "original_packet_blob_oid": packet_oid,
                "original_packet_sha256": sha(blobs[packet_oid])
                if packet_oid
                else None,
            }
        )
    return {
        "status": "PROPOSAL_NOT_RUN_APPROVAL",
        "tag": TAG,
        "tag_oid": LOCKED_TAG_OID,
        "references": [
            {"path": x, "blob_oid": tree[x], "sha256": sha(blobs[tree[x]])}
            for x in sorted(refs)
        ],
        "cases": entries,
        "policies": [
            {"path": p, "blob_oid": tree[p], "sha256": sha(blobs[tree[p]])}
            for p in sorted(policies)
        ],
    }
