"""Complete D7 controls using synthetic Git/tag/input data only."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import governance_binding as b
import governance_release as g

PACKET = b"criterion_id,text\nSBX:v1:ac1,synthetic\n"


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else json.dumps(data).encode())


def git(repo, *args):
    return (
        subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE)
        .decode()
        .strip()
    )


@pytest.fixture(scope="module")
def original(tmp_path_factory):
    root = tmp_path_factory.mktemp("d7-tag")
    repo = root / "repo"
    repo.mkdir()
    git(repo, "init")
    git(repo, "config", "user.name", "Saleha Muhammad")
    git(repo, "config", "user.email", "author@example.test")
    git(repo, "config", "core.autocrlf", "false")
    ids = [f"AF-{i:02d}" for i in range(1, 27)] + ["AF-R03", "AR-05"]
    scope = {
        "rules": {
            rule: {"estimable_on_real_data": rule != "C3"} for rule in g.legacy.RULES
        }
    }
    write(repo / "eval/rules_scope.yaml", scope)
    write(repo / "eval/policies/synthetic.yaml", b"synthetic: true\n")
    for cid in ids:
        folder = repo / "eval/cases" / cid
        write(
            folder / "case.yaml",
            {
                "case_id": cid,
                "historical_diff_status": "verified",
                "jira_links": [],
                "policy_file": "eval/policies/synthetic.yaml",
                "policy_sha256": b.sha(b"synthetic: true\n"),
            },
        )
        adj = {
            "case_id": cid,
            "final": {
                "rules": {
                    rule: {"result": "INSUFFICIENT_EVIDENCE"} for rule in g.legacy.RULES
                },
                "overall_verdict": {"verdict": "UNKNOWN"},
            },
        }
        write(folder / "adjudicated.yaml", adj)
        for name in ["S", "S.draft", "Y", "Y.draft"]:
            write(folder / "silver" / (name + ".yaml"), {"synthetic": True})
        write(folder / "packet/criteria.csv", PACKET)
        if cid == "AF-26":
            write(folder / "LABELS_STALE.txt", b"synthetic stale marker\n")
    git(repo, "add", "eval")
    git(repo, "commit", "-m", "test: synthetic immutable release inputs")
    git(repo, "tag", b.TAG)
    return repo, ids


@pytest.fixture
def inputs(original, tmp_path, monkeypatch):
    repo, ids = original
    head = git(repo, "rev-parse", "HEAD")
    tag = git(repo, "rev-parse", b.TAG)
    monkeypatch.setattr(b, "LOCKED_TAG_OID", tag)
    monkeypatch.setattr(
        b, "SCOPE_SHA256", b.sha((repo / "eval/rules_scope.yaml").read_bytes())
    )
    manifest = b.propose_reference_manifest(repo, ids)
    scope = tmp_path / "scope.yaml"
    write(scope, (repo / "eval/rules_scope.yaml").read_bytes())
    refs = tmp_path / "references.json"
    write(refs, manifest)
    cases = tmp_path / "cases"
    for cid in ids:
        write(
            cases / cid / "case.yaml",
            (repo / "eval/cases" / cid / "case.yaml").read_bytes(),
        )
        if cid == "AF-26":
            write(
                cases / cid / "LABELS_STALE.txt",
                (repo / "eval/cases" / cid / "LABELS_STALE.txt").read_bytes(),
            )
    packet = tmp_path / "packet.csv"
    write(packet, PACKET)
    packets = tmp_path / "packets.json"
    write(
        packets,
        {
            "cases": [
                {
                    "case_id": cid,
                    "packet_path": str(packet),
                    "packet_sha256": b.sha(PACKET),
                    "adjudicated_packet_sha256": b.sha(PACKET),
                }
                for cid in ids
            ]
        },
    )
    cohort = tmp_path / "cohort.csv"
    original18 = tmp_path / "original18.csv"
    write(cohort, ("case_id\n" + "\n".join(ids) + "\n").encode())
    write(original18, ("case_id\n" + "\n".join(ids[:18]) + "\n").encode())
    defs = tmp_path / "definitions.md"
    write(defs, b"synthetic fixed definitions\n")
    monkeypatch.setattr(b, "COHORT_SHA256", b.sha(cohort.read_bytes()))
    monkeypatch.setattr(b, "ORIGINAL18_SHA256", b.sha(original18.read_bytes()))
    monkeypatch.setattr(b, "SCORING_DEFINITIONS_SHA256", b.sha(defs.read_bytes()))
    config = {
        "application_repo": str(repo),
        "evaluator_repo": str(repo),
        "candidate_sha": head,
        "eval_candidate_sha": head,
        "scope_sha256": b.sha(scope.read_bytes()),
        "reference_manifest_sha256": b.sha(refs.read_bytes()),
        "reference_tag_oid": tag,
        "packet_manifest_sha256": b.sha(packets.read_bytes()),
        "cases_root": str(cases),
        "case_ids": ids,
        "cohort_path": str(cohort),
        "cohort_sha256": b.COHORT_SHA256,
        "original18_path": str(original18),
        "original18_sha256": b.ORIGINAL18_SHA256,
        "scoring_definitions_path": str(defs),
        "scoring_definitions_sha256": b.SCORING_DEFINITIONS_SHA256,
        "criterion_exclusion_disposition_sha256": b.MANDATORY_EXCLUSION_SHA256,
        "policy_hashes": {cid: b.sha(b"synthetic: true\n") for cid in ids},
    }
    return repo, ids, scope, refs, packets, config, tmp_path


def bind(x, disposition=None, out=None):
    repo, ids, scope, refs, packets, config, root = x
    return b.bind_inputs(
        config,
        scope,
        refs,
        packets,
        repo,
        ids,
        out or root / "new-results",
        [root / "v1"],
        disposition,
    )


def repin_refs(x, doc):
    write(x[3], doc)
    x[5]["reference_manifest_sha256"] = b.sha(x[3].read_bytes())


def incompatible(x, cid="AF-01"):
    doc = json.loads(x[4].read_text())
    entry = next(e for e in doc["cases"] if e["case_id"] == cid)
    selected = x[-1] / ("candidate-" + cid + ".csv")
    write(selected, PACKET + b"SBX:v1:ac2,new criterion\n")
    entry["packet_path"] = str(selected)
    entry["packet_sha256"] = b.sha(selected.read_bytes())
    write(x[4], doc)
    x[5]["packet_manifest_sha256"] = b.sha(x[4].read_bytes())
    return entry


def test_complete_immutable_inputs_positive(inputs):
    raw, masks, meta = bind(inputs)
    assert len(raw) == 140 and meta["reference_file_count"] == 140
    assert len(raw.case_bytes) == 28 and raw.stale_cases == frozenset({"AF-26"})
    for cid, mask in masks.items():
        assert mask["criterion_metrics_eligible"] is (
            cid not in {"AF-03", "AF-R03", "AR-05"}
        )
        assert mask["case_packet_manifest_sha256"] and mask["packet_manifest_sha256"]
        assert mask["adjudicated_packet_sha256"] == b.sha(PACKET)


@pytest.mark.parametrize("field", ["candidate_sha", "eval_candidate_sha"])
def test_wrong_application_or_evaluator_revision_fails(inputs, field):
    inputs[5][field] = "0" * 40
    with pytest.raises(b.BindingError, match="revision mismatch"):
        bind(inputs)


@pytest.mark.parametrize(
    "field",
    [
        "cohort_sha256",
        "original18_sha256",
        "scoring_definitions_sha256",
        "criterion_exclusion_disposition_sha256",
    ],
)
def test_wrong_fixed_contract_hashes_fail(inputs, field):
    inputs[5][field] = "0" * 64
    with pytest.raises(b.BindingError):
        bind(inputs)


@pytest.mark.parametrize(
    "field", ["cohort_path", "original18_path", "scoring_definitions_path"]
)
def test_tampered_cohort_or_definitions_file_fails(inputs, field):
    Path(inputs[5][field]).write_bytes(b"tampered")
    with pytest.raises(b.BindingError, match="hash mismatch"):
        bind(inputs)


@pytest.mark.parametrize(
    "content", [b"tampered", b"rules: {C3: {estimable_on_real_data: true}}", None]
)
def test_working_scope_is_never_an_input(inputs, content):
    before = bind(inputs)
    if content is None:
        inputs[2].unlink()
    else:
        inputs[2].write_bytes(content)
    after = bind(inputs)
    assert before[0].scope_bytes == after[0].scope_bytes
    assert before[1:] == after[1:]
    ids = inputs[1]
    checked = {
        cid: ({"results": [], "verdict": {"value": "UNKNOWN"}}, "synthetic no result")
        for cid in ids
    }

    def score(bound):
        return g.score_release(
            None,
            inputs[2],
            checked,
            ids,
            ids[:18],
            reference_bytes=bound[0],
            packet_masks=bound[1],
        )

    assert score(before) == score(after)


def test_repinning_an_unapproved_scope_does_not_authorize_it(inputs):
    inputs[5]["scope_sha256"] = "0" * 64
    with pytest.raises(b.BindingError, match="unapproved locked scope"):
        bind(inputs)


@pytest.mark.parametrize("kind", ["missing", "wrong_bytes"])
def test_locked_scope_missing_or_wrong_hash_fails_closed(inputs, monkeypatch, kind):
    if kind == "missing":
        original = b.locked_tree

        def changed(*args):
            tree = original(*args)
            tree.pop("eval/rules_scope.yaml")
            return tree

        monkeypatch.setattr(b, "locked_tree", changed)
    else:
        oid = git(inputs[0], "rev-parse", b.TAG + ":eval/rules_scope.yaml")
        original = b.read_blobs

        def changed(*args):
            blobs = original(*args)
            blobs[oid] = b"wrong scope bytes"
            return blobs

        monkeypatch.setattr(b, "read_blobs", changed)
    with pytest.raises(b.BindingError, match="scope"):
        bind(inputs)


@pytest.mark.parametrize("kind", ["hash", "blob", "missing", "membership", "duplicate"])
def test_reference_manifest_tampering_fails(inputs, kind):
    doc = json.loads(inputs[3].read_text())
    if kind == "missing":
        inputs[3].unlink()
    else:
        if kind == "hash":
            doc["references"][0]["sha256"] = "0" * 64
        elif kind == "blob":
            doc["references"][0]["blob_oid"] = "0" * 40
        elif kind == "membership":
            doc["references"][0]["path"] = "eval/cases/AF-99/adjudicated.yaml"
        else:
            doc["references"][0] = doc["references"][1]
        repin_refs(inputs, doc)
    with pytest.raises((b.BindingError, FileNotFoundError)):
        bind(inputs)


def test_tampered_blob_bytes_fail_even_with_matching_object_id(inputs, monkeypatch):
    real = b.read_blobs
    doc = json.loads(inputs[3].read_text())
    target = doc["references"][0]["blob_oid"]

    def changed(repo, oids):
        values = real(repo, oids)
        values[target] += b"tamper"
        return values

    monkeypatch.setattr(b, "read_blobs", changed)
    with pytest.raises(b.BindingError, match="checksum"):
        bind(inputs)


def test_wrong_tag_identity_cannot_be_reapproved_by_manifest(inputs):
    doc = json.loads(inputs[3].read_text())
    doc["tag_oid"] = "0" * 40
    repin_refs(inputs, doc)
    inputs[5]["reference_tag_oid"] = "0" * 40
    with pytest.raises(b.BindingError, match="tag identity"):
        bind(inputs)


@pytest.mark.parametrize(
    "kind", ["case", "stale_added", "stale_removed", "stale_tampered"]
)
def test_mutable_case_or_stale_state_cannot_change_eligibility(inputs, kind):
    root = Path(inputs[5]["cases_root"])
    if kind == "case":
        (root / "AF-01/case.yaml").write_bytes(b"case_id: tampered")
    elif kind == "stale_added":
        write(root / "AF-01/LABELS_STALE.txt", b"added")
    elif kind == "stale_removed":
        (root / "AF-26/LABELS_STALE.txt").unlink()
    else:
        (root / "AF-26/LABELS_STALE.txt").write_bytes(b"tampered")
    with pytest.raises(b.BindingError):
        bind(inputs)


@pytest.mark.parametrize(
    "field", ["case_sha256", "case_blob_oid", "stale_sha256", "original_packet_sha256"]
)
def test_case_manifest_cannot_lie_about_tag_inputs(inputs, field):
    doc = json.loads(inputs[3].read_text())
    entry = next(e for e in doc["cases"] if e["case_id"] == "AF-26")
    entry[field] = "0" * (40 if field.endswith("oid") else 64)
    repin_refs(inputs, doc)
    with pytest.raises(b.BindingError):
        bind(inputs)


def test_crlf_case_and_reference_working_copies_remain_untouched(inputs):
    path = Path(inputs[5]["cases_root"]) / "AF-01/case.yaml"
    raw = path.read_bytes()
    path.write_bytes(raw.replace(b"\n", b"\r\n"))
    bound, _, _ = bind(inputs)
    assert bound.case_bytes["AF-01"] == raw
    assert path.read_bytes() == raw.replace(b"\n", b"\r\n")


@pytest.mark.parametrize("kind", ["bytes", "baseline", "missing"])
def test_packet_input_or_original_baseline_tampering_fails(inputs, kind):
    doc = json.loads(inputs[4].read_text())
    if kind == "bytes":
        Path(doc["cases"][0]["packet_path"]).write_bytes(b"tampered")
    elif kind == "baseline":
        doc["cases"][0]["adjudicated_packet_sha256"] = "0" * 64
        write(inputs[4], doc)
        inputs[5]["packet_manifest_sha256"] = b.sha(inputs[4].read_bytes())
    else:
        inputs[4].unlink()
    with pytest.raises((b.BindingError, FileNotFoundError)):
        bind(inputs)


def test_incompatible_packet_excluded_without_disposition(inputs):
    incompatible(inputs)
    _, masks, _ = bind(inputs)
    assert (
        not masks["AF-01"]["criterion_metrics_eligible"]
        and "differs" in masks["AF-01"]["reason"]
    )
    assert masks["AF-02"]["criterion_metrics_eligible"]


def disposition(x, entry, decision):
    path = x[-1] / "synthetic-disposition.json"
    write(
        path,
        {
            "approved": True,
            "approved_by": "synthetic-test-owner",
            "cases": {
                entry["case_id"]: {
                    "packet_sha256": entry["packet_sha256"],
                    "adjudicated_packet_sha256": entry["adjudicated_packet_sha256"],
                    "reference_manifest_sha256": x[5]["reference_manifest_sha256"],
                    "criterion_metrics": decision,
                    "reason": "synthetic explicit compatibility decision",
                }
            },
        },
    )
    x[5]["packet_disposition_sha256"] = b.sha(path.read_bytes())
    return path


@pytest.mark.parametrize("decision,expected", [("allow", True), ("exclude", False)])
def test_explicit_hashed_disposition_for_nonmandatory_case(inputs, decision, expected):
    entry = incompatible(inputs)
    d = disposition(inputs, entry, decision)
    _, masks, _ = bind(inputs, d)
    assert masks["AF-01"]["criterion_metrics_eligible"] is expected


def test_mandatory_d4_exclusion_cannot_be_overridden_by_allow(inputs):
    entry = incompatible(inputs, "AF-03")
    d = disposition(inputs, entry, "allow")
    _, masks, _ = bind(inputs, d)
    for cid in ["AF-03", "AF-R03", "AR-05"]:
        assert (
            not masks[cid]["criterion_metrics_eligible"]
            and masks[cid]["mandatory_disposition_sha256"]
            == b.MANDATORY_EXCLUSION_SHA256
        )


def test_missing_unapproved_tampered_disposition_refused(inputs):
    entry = incompatible(inputs)
    d = disposition(inputs, entry, "allow")
    with pytest.raises(b.BindingError):
        bind(inputs)
    d.write_bytes(b"tampered")
    with pytest.raises(b.BindingError):
        bind(inputs, d)
    write(d, {"approved": False})
    inputs[5]["packet_disposition_sha256"] = b.sha(d.read_bytes())
    with pytest.raises(b.BindingError):
        bind(inputs, d)


@pytest.mark.parametrize("path", ["v1", "v1/new", "v1/../v1/new"])
def test_output_inside_original_results_is_refused(inputs, path):
    with pytest.raises(b.BindingError, match="original V1"):
        bind(inputs, out=inputs[-1] / path)


def test_masks_are_independent_and_failed_runs_stay_in_denominator(inputs):
    incompatible(inputs)
    raw, masks, _ = bind(inputs)
    ids = inputs[1]
    checked = {
        cid: (
            {
                "results": [
                    {"case": rule, "outcome": "INSUFFICIENT_EVIDENCE"}
                    for rule in g.legacy.RULES
                ],
                "verdict": {"value": "UNKNOWN"},
            },
            "failed/refused run" if cid == "AF-01" else "",
        )
        for cid in ids
    }
    # Changing working metadata after binding cannot change the bound scoring snapshot.
    write(Path(inputs[5]["cases_root"]) / "AF-01/case.yaml", {"case_id": "wrong"})
    result = g.score_release(
        Path(inputs[5]["cases_root"]),
        inputs[2],
        checked,
        ids,
        ids[:18],
        reference_bytes=raw,
        packet_masks=masks,
    )
    reference = next(
        x
        for x in result["reference_eligibility_mask"]
        if x["case_id"] == "AF-01" and x["rule"] == "C3"
    )
    assert reference["eligible"] and not result["v2_estimability_mask"]["C3"]
    assert any(x["case_id"] == "AF-01" and not x["valid"] for x in result["rule_rows"])
    assert any(x["case_id"] == "AF-01" for x in result["excluded_criterion_metrics"])
    assert (
        len(result["criterion_metric_masks"]) == 28
        and not result["criterion_metrics_implemented"]
    )
    assert (
        next(
            x for x in result["reference_eligibility_mask"] if x["case_id"] == "AF-26"
        )["reason"]
        == "stale reference"
    )


def test_unbound_score_call_is_refused(inputs):
    with pytest.raises(g.InvalidRelease, match="bound"):
        g.score_release(None, None, None, [], [])


@pytest.mark.parametrize("kind", ["missing", "checksum", "blob", "duplicate"])
def test_policy_manifest_fails_closed(inputs, kind):
    doc = json.loads(inputs[3].read_text())
    if kind == "missing":
        doc["policies"] = []
    elif kind == "duplicate":
        doc["policies"].append(doc["policies"][0].copy())
    else:
        doc["policies"][0]["sha256" if kind == "checksum" else "blob_oid"] = "0" * (
            64 if kind == "checksum" else 40
        )
    repin_refs(inputs, doc)
    with pytest.raises(b.BindingError, match="policy"):
        bind(inputs)


def test_config_policy_hash_fails_closed(inputs):
    inputs[5]["policy_hashes"]["AF-01"] = "0" * 64
    with pytest.raises(b.BindingError, match="policy"):
        bind(inputs)


def test_working_policy_tampering_fails_closed(inputs, monkeypatch):
    original = Path.read_bytes
    target = inputs[0] / "eval/policies/synthetic.yaml"

    def altered(path):
        return b"tampered" if path == target else original(path)

    monkeypatch.setattr(Path, "read_bytes", altered)
    with pytest.raises(b.BindingError, match="working policy"):
        bind(inputs)


@pytest.mark.parametrize(
    "raw,declared,expected",
    [
        (b"a: 1\n", b.sha(b"a: 1\n"), "tag-raw"),
        (b"a: 1\n", b.sha(b"a: 1\r\n"), "tag-lf-to-crlf"),
        (b"a: 1\r\n", b.sha(b"a: 1\r\n"), "tag-raw"),
    ],
)
def test_policy_hash_exact_permitted_forms(raw, declared, expected):
    assert b.policy_hash_form(raw, declared) == expected


@pytest.mark.parametrize(
    "raw,declared",
    [
        (b"a: 1\r\n", b.sha(b"a: 1\r\r\n")),
        (b"a: 1\r\nb: 2\n", b.sha(b"a: 1\r\r\nb: 2\r\n")),
        (b"a: 1\nb: 2\n", b.sha(b"a: 1\r\nb: 2\n")),
        (b"a: 1\n", b.sha(b"a: 2\n")),
        (b"a: 1\n", "0" * 64),
    ],
)
def test_policy_hash_other_forms_fail_closed(raw, declared):
    with pytest.raises(b.BindingError, match="policy hash"):
        b.policy_hash_form(raw, declared)


def test_missing_policy_blob_fails_closed(inputs, monkeypatch):
    oid = git(inputs[0], "rev-parse", b.TAG + ":eval/policies/synthetic.yaml")
    original = b.read_blobs

    def without_policy(*args):
        blobs = original(*args)
        blobs.pop(oid)
        return blobs

    monkeypatch.setattr(b, "read_blobs", without_policy)
    with pytest.raises(b.BindingError, match="policy tag blob missing"):
        bind(inputs)
