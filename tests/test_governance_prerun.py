"""Synthetic-only metric eligibility and D7 release artifact regression tests."""

import copy
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import governance_binding as b
import governance_prerun as p
import governance_release as g


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(p.canonical(obj) + b"\n")


@pytest.fixture
def synthetic(tmp_path):
    ids = ["AF-03", "AF-R03", "AR-05"] + [f"SBX-{i:02d}" for i in range(25)]
    original18 = ids[:2] + ids[3:19]
    scope = {"rules": {r: {"estimable_on_real_data": True} for r in g.legacy.RULES}}
    refs, cases, checked = {}, {}, {}
    for cid in ids:
        cases[cid] = p.canonical({"case_id": cid, "historical_diff_status": "verified"})
        final = {
            "rules": {r: {"result": "INSUFFICIENT_EVIDENCE"} for r in g.legacy.RULES},
            "overall_verdict": {"verdict": "REVIEW"},
        }
        refs[f"eval/cases/{cid}/adjudicated.yaml"] = p.canonical(
            {"case_id": cid, "final": final}
        )
        run = {
            "case_id": cid,
            "codeatlas_sha": "a" * 40,
            "policy_sha256": "c" * 64,
            "set": "scored",
            "status": "ok",
            "results": [
                {"case": r, "outcome": "INSUFFICIENT_EVIDENCE"} for r in g.legacy.RULES
            ],
            "verdict": {"value": "REVIEW"},
        }
        checked[cid] = (run, "")
        dump(tmp_path / "cases" / cid / "run.json", run)
    bound = b.BoundReferences(refs, cases, [], p.canonical(scope))
    masks = {
        cid: {
            "criterion_metrics_eligible": cid not in p.MASK["exclusions"],
            "reason": "pending",
        }
        for cid in ids
    }
    config = {
        "case_ids": ids,
        "scoring_definitions_sha256": g.DEFINITIONS_SHA256,
        "candidate_sha": "a" * 40,
        "eval_candidate_sha": "b" * 40,
        "policy_hashes": {cid: "c" * 64 for cid in ids},
    }
    metadata = {
        "policy_bindings": [
            {"case_id": cid, "declared_sha256": "c" * 64, "tag_blob_sha256": "d" * 64}
            for cid in ids
        ],
        "reference_manifest_sha256": "e" * 64,
    }
    return tmp_path, ids, original18, bound, masks, checked, config, metadata


def aggregate(synthetic):
    root, ids, original18, refs, masks, checked, _, _ = synthetic
    return g.score_release(
        root, None, checked, ids, original18, reference_bytes=refs, packet_masks=masks
    )


def test_mask_excludes_stored_c9_and_verdict_without_relabelling(synthetic):
    original = copy.deepcopy(synthetic[5])
    result = aggregate(synthetic)
    for cid in p.MASK["exclusions"]:
        assert not any(
            r["case_id"] == cid and r["rule"] == "C9" for r in result["rule_rows"]
        )
        assert not any(r["case_id"] == cid for r in result["verdict_rows"])
        assert sum(r["case_id"] == cid for r in result["rule_rows"]) == 8
    assert synthetic[5] == original
    assert all(r["predicted"] == "REVIEW" for r in result["verdict_rows"])
    assert (
        result["metric_eligibility_sha256"]
        == hashlib.sha256(p.canonical(p.MASK)).hexdigest()
    )


@pytest.mark.parametrize(
    "view,n,excluded", [("full_cohort", 28, 3), ("original_v1_18", 18, 2)]
)
def test_transparent_metric_denominators(synthetic, view, n, excluded):
    result = aggregate(synthetic)["views"][view]
    for metric in ["C9", "verdict", "criterion_dependent"]:
        counts = result["metric_denominators"][metric]
        assert counts["cohort"] == n
        assert counts["included"] == n - excluded and counts["excluded"] == excluded
        assert len(counts["exclusions"]) == excluded
    assert result["per_rule"]["C9"]["primary_full_denominator"]["n"] == n - excluded
    assert result["verdict"]["primary_full_denominator"]["n"] == n - excluded
    assert result["per_rule"]["C1"]["primary_full_denominator"]["n"] == n


def test_unmasked_comparisons_unchanged_and_failed_runs_stay_in_denominator(synthetic):
    cid = "SBX-00"
    synthetic[5][cid] = (synthetic[5][cid][0], "failed/refused run")
    result = aggregate(synthetic)
    assert any(
        r["case_id"] == cid and r["rule"] == "C9" and not r["valid"]
        for r in result["rule_rows"]
    )
    assert (
        result["views"]["full_cohort"]["per_rule"]["C9"]["primary_full_denominator"][
            "n"
        ]
        == 25
    )
    assert result["views"]["full_cohort"]["per_rule"]["C9"]["no_result"] == 1


def snapshot_hashes(config, root):
    hashes = {}
    g.validate_records(config, root, config["case_ids"], record_sha256=hashes)
    return hashes


def seal(synthetic):
    root, _, _, _, _, _, config, metadata = synthetic
    return p.seal_records(
        config, "f" * 64, root, metadata, snapshot_hashes(config, root)
    )


def verify(synthetic):
    root, _, _, _, _, _, config, metadata = synthetic
    manifest = root / "release-manifest.json"
    expected = b.sha(manifest.read_bytes()) if manifest.exists() else "0" * 64
    return p.verify_records(
        config, "f" * 64, root, metadata, expected, snapshot_hashes(config, root)
    )


def test_valid_sidecar_is_hashed_in_final_manifest_and_mask_bound(synthetic):
    manifest_hash = seal(synthetic)
    result = verify(synthetic)
    assert result["release_manifest_sha256"] == manifest_hash
    manifest = json.loads((synthetic[0] / "release-manifest.json").read_bytes())
    assert manifest["d7_sidecar"]["sha256"] == result["d7_sidecar_sha256"]
    assert manifest["metric_eligibility"] == {
        "version": p.MASK_VERSION,
        "sha256": p.MASK_SHA256,
    }


@pytest.mark.parametrize("artifact", ["d7-sidecar.json", "release-manifest.json"])
def test_missing_sidecar_or_manifest_refused(synthetic, artifact):
    seal(synthetic)
    (synthetic[0] / artifact).unlink()
    with pytest.raises((OSError, b.BindingError)):
        verify(synthetic)


@pytest.mark.parametrize(
    "mutation", ["unbound", "wrong_hash", "wrong_path", "unsupported_version"]
)
def test_unbound_or_mismatched_descriptor_refused(synthetic, mutation):
    seal(synthetic)
    path = synthetic[0] / "release-manifest.json"
    doc = json.loads(path.read_bytes())
    if mutation == "unbound":
        del doc["d7_sidecar"]
    elif mutation == "wrong_hash":
        doc["d7_sidecar"]["sha256"] = "0" * 64
    elif mutation == "wrong_path":
        doc["d7_sidecar"]["path"] = "../d7-sidecar.json"
    else:
        doc["version"] = "unsupported"
    dump(path, doc)
    with pytest.raises(b.BindingError):
        verify(synthetic)


@pytest.mark.parametrize(
    "field",
    [
        "run_sha",
        "merged_shas",
        "config_sha256",
        "policy_hashes",
        "policy_bindings",
        "metric_eligibility",
        "record_sha256",
        "input_bindings",
    ],
)
def test_sidecar_identity_mismatch_refused_even_if_rehashed(synthetic, field):
    seal(synthetic)
    root = synthetic[0]
    path = root / "d7-sidecar.json"
    doc = json.loads(path.read_bytes())
    doc[field] = "wrong"
    dump(path, doc)
    manifest = root / "release-manifest.json"
    final = json.loads(manifest.read_bytes())
    final["d7_sidecar"]["sha256"] = b.sha(path.read_bytes())
    dump(manifest, final)
    with pytest.raises(b.BindingError):
        verify(synthetic)


def test_changed_records_and_changed_final_manifest_refused(synthetic):
    seal(synthetic)
    path = synthetic[0] / "release-manifest.json"
    doc = json.loads(path.read_bytes())
    doc["run_sha"] = "0" * 40
    dump(path, doc)
    with pytest.raises(b.BindingError):
        verify(synthetic)
    # No stored outcome is rewritten by verification.
    assert (
        json.loads((synthetic[0] / "cases/SBX-00/run.json").read_bytes())["verdict"][
            "value"
        ]
        == "REVIEW"
    )


def test_changed_run_bytes_refused(synthetic):
    seal(synthetic)
    path = synthetic[0] / "cases/SBX-00/run.json"
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(b.BindingError):
        verify(synthetic)


def test_sealing_never_overwrites_evidence(synthetic):
    seal(synthetic)
    with pytest.raises(b.BindingError):
        seal(synthetic)


@pytest.mark.parametrize(
    "artifact", ["d7-sidecar.json", "release-manifest.json", "unbound", "mismatched"]
)
def test_cli_refuses_missing_unbound_or_mismatched_sidecar_nonzero(
    synthetic, monkeypatch, artifact
):
    root, ids, _, refs, masks, _checked, config, metadata = synthetic
    config["scoring_definitions_sha256"] = g.DEFINITIONS_SHA256
    config["cases_root"] = str(root / "cases")
    config_path = root / "config.json"
    dump(config_path, config)
    config_sha = b.sha(config_path.read_bytes())
    p.seal_records(config, config_sha, root, metadata, snapshot_hashes(config, root))
    if artifact in ["d7-sidecar.json", "release-manifest.json"]:
        (root / artifact).unlink()
    else:
        path = root / "release-manifest.json"
        doc = json.loads(path.read_bytes())
        if artifact == "unbound":
            del doc["d7_sidecar"]
        else:
            doc["d7_sidecar"]["sha256"] = "0" * 64
        dump(path, doc)
    monkeypatch.setattr(
        g,
        "digest",
        lambda path: config_sha if path == config_path else g.DEFINITIONS_SHA256,
    )
    monkeypatch.setattr(
        g.subprocess, "check_output", lambda *a, **k: config["eval_candidate_sha"]
    )
    monkeypatch.setattr(g, "cohort", lambda path: ids)
    real_pinned = b.pinned_file
    monkeypatch.setattr(
        b,
        "pinned_file",
        lambda path, expected: (
            real_pinned(path, expected)
            if path.name in {"d7-sidecar.json", "release-manifest.json"}
            else b""
        ),
    )
    monkeypatch.setattr(b, "bind_inputs", lambda *a: (refs, masks, metadata))
    monkeypatch.setattr(
        g, "score_release", lambda *a, **k: pytest.fail("must refuse before scoring")
    )
    # No approval file is created; mock its read for this synthetic CLI guard test.
    original_read = Path.read_text
    approval = root / "synthetic-approval-not-created"
    monkeypatch.setattr(
        Path,
        "read_text",
        lambda self, *a, **k: (
            config["candidate_sha"]
            if self == approval
            else original_read(self, *a, **k)
        ),
    )
    args = [
        "--config",
        str(config_path),
        "--config-sha256",
        config_sha,
        "--approval",
        str(approval),
    ]
    for name in [
        "definitions",
        "cohort",
        "original18",
        "records",
        "cases",
        "scope",
        "out",
        "reference-manifest",
        "packet-manifest",
    ]:
        value = (
            root
            if name == "records"
            else root / "cases"
            if name == "cases"
            else root / name
        )
        args += ["--" + name, str(value)]
    manifest = root / "release-manifest.json"
    expected = b.sha(manifest.read_bytes()) if manifest.exists() else "0" * 64
    args += ["--release-manifest-sha256", expected]
    assert g.main(args) != 0
    assert not (root / "out").exists()


def test_cli_seals_metadata_without_scoring_or_approval(synthetic, monkeypatch):
    root, ids, _, refs, masks, _checked, config, metadata = synthetic
    config["cases_root"] = str(root / "cases")
    config["scoring_definitions_sha256"] = g.DEFINITIONS_SHA256
    config_path = root / "config.json"
    dump(config_path, config)
    config_sha = b.sha(config_path.read_bytes())
    monkeypatch.setattr(
        g,
        "digest",
        lambda path: config_sha if path == config_path else g.DEFINITIONS_SHA256,
    )
    monkeypatch.setattr(
        g.subprocess, "check_output", lambda *a, **k: config["eval_candidate_sha"]
    )
    monkeypatch.setattr(g, "cohort", lambda path: ids)
    monkeypatch.setattr(b, "pinned_file", lambda *a: b"")
    monkeypatch.setattr(b, "bind_inputs", lambda *a: (refs, masks, metadata))
    monkeypatch.setattr(
        g,
        "score_release",
        lambda *a, **k: pytest.fail("metadata sealing must not score"),
    )
    args = [
        "--config",
        str(config_path),
        "--config-sha256",
        config_sha,
        "--seal-records",
    ]
    for name in [
        "definitions",
        "cohort",
        "original18",
        "records",
        "cases",
        "scope",
        "out",
        "reference-manifest",
        "packet-manifest",
    ]:
        value = (
            root
            if name == "records"
            else root / "cases"
            if name == "cases"
            else root / name
        )
        args += ["--" + name, str(value)]
    assert g.main(args) == 0
    # Direct verification uses the actual hash guard, restored after the CLI stub.
    assert (root / "release-manifest.json").is_file()
    assert not (root / "out").exists()


@pytest.mark.parametrize(
    "mode",
    [
        "whitespace",
        "missing",
        "wrong",
        "malformed",
        "correct",
        "seal",
        "sidecar-identity",
        "record-bytes",
        "sidecar-bytes",
        "record-snapshot",
    ],
)
def test_final_manifest_pin_real_process_exit(tmp_path, mode):
    # A separate OS process exercises the real CLI error return and sidecar pins.
    # Only upstream synthetic prerequisites and the comparison function are mocked.
    code = r"""
import builtins
import io
import json
import os
import sys
from pathlib import Path
import pytest
import codeatlas, governance_binding
print('codeatlas.__file__='+codeatlas.__file__,flush=True)
print('governance_binding.__file__='+governance_binding.__file__,flush=True)
assert Path(codeatlas.__file__).is_relative_to(Path(sys.argv[3]))
assert Path(governance_binding.__file__).is_relative_to(Path(sys.argv[4]))
import test_governance_prerun as t
import governance_release as g
import governance_prerun as p
import governance_binding as b
root=Path(sys.argv[1]);mode=sys.argv[2]
x=t.synthetic.__wrapped__(root)
_,ids,_,refs,masks,checked,config,metadata=x
config['cases_root']=str(root/'cases')
config['scoring_definitions_sha256']=g.DEFINITIONS_SHA256
cp=root/'config.json';t.dump(cp,config);ch=b.sha(cp.read_bytes())
if mode!='seal':p.seal_records(config,ch,root,metadata,t.snapshot_hashes(config,root))
manifest=root/'release-manifest.json'
expected=b.sha(manifest.read_bytes()) if manifest.exists() else None
if mode=='whitespace':manifest.write_bytes(manifest.read_bytes()+b' \n')
sidecar=root/'d7-sidecar.json'
record=root/'cases/SBX-00/run.json'
if mode=='sidecar-identity':
    identity=json.loads(sidecar.read_bytes())
    identity['merged_shas']['evaluator']='0'*40
    t.dump(sidecar,identity)
    doc=json.loads(manifest.read_bytes())
    doc['d7_sidecar']['sha256']=b.sha(sidecar.read_bytes())
    t.dump(manifest,doc)
    expected=b.sha(manifest.read_bytes())
if mode=='record-bytes':record.write_bytes(record.read_bytes()+b' ')
if mode=='sidecar-bytes':sidecar.write_bytes(sidecar.read_bytes()+b' ')
if mode=='wrong':expected='0'*64
if mode=='malformed':expected='invalid'
args=['--config',str(cp),'--config-sha256',ch]
if mode=='seal':args+=['--seal-records']
else:args+=['--approval',str(root/'mocked-approval-not-created')]
if mode not in {'missing','seal'}:args+=['--release-manifest-sha256',expected]
for name in ['definitions','cohort','original18','records','cases','scope','out','reference-manifest','packet-manifest']:
    value=root if name=='records' else root/'cases' if name=='cases' else root/name
    args+=['--'+name,str(value)]
real_pin=b.pinned_file;real_read=Path.read_text
with pytest.MonkeyPatch.context() as m:
    m.setattr(g,'digest',lambda path:ch if path==cp else g.DEFINITIONS_SHA256)
    m.setattr(g.subprocess,'check_output',lambda *a,**k:config['eval_candidate_sha'])
    m.setattr(g,'cohort',lambda path:ids)
    if mode=='record-snapshot':
        target=record.resolve()
        authentic=record.read_bytes()
        altered=json.loads(authentic)
        altered['verdict']['value']='FAIL'
        alternate=p.canonical(altered)
        assert alternate!=authentic
        reads=[]
        real_read_bytes=Path.read_bytes

        def is_target(path):
            return isinstance(path,(str,bytes,os.PathLike)) and Path(os.fsdecode(path)).resolve()==target

        def snapshot():
            reads.append(target)
            return alternate if len(reads)==1 else authentic

        def read_bytes(path):
            return snapshot() if is_target(path) else real_read_bytes(path)

        def intercept_open(original):
            def open_file(file,mode='r',buffering=-1,encoding=None,errors=None,newline=None,*args,**kwargs):
                if is_target(file) and mode in {'r','rt','tr','rb','br'}:
                    raw=io.BytesIO(snapshot())
                    if 'b' in mode:
                        return raw
                    return io.TextIOWrapper(raw,encoding=encoding,errors=errors,newline=newline)
                return original(file,mode,buffering,encoding,errors,newline,*args,**kwargs)
            return open_file

        m.setattr(Path,'read_bytes',read_bytes)
        m.setattr(builtins,'open',intercept_open(builtins.open))
        m.setattr(io,'open',intercept_open(io.open))
    m.setattr(b,'pinned_file',lambda path,expected:real_pin(path,expected) if path.name in {'d7-sidecar.json','release-manifest.json'} else b'')
    m.setattr(b,'bind_inputs',lambda *a:(refs,masks,metadata))
    def read_text(path,*args,**kwargs):
        if path==root/'mocked-approval-not-created':
            return config['candidate_sha']
        # Path.read_text delegates to the intercepted io.open.
        return real_read(path,*args,**kwargs)
    m.setattr(Path,'read_text',read_text)
    def comparison(*a,**k):
        (root/'comparison-reached').write_text('synthetic stub',encoding='utf-8')
        return {'synthetic_only':True}
    m.setattr(g,'score_release',comparison)
    result=g.main(args)
    if mode=='record-snapshot':
        print(f'record_snapshot_reads={len(reads)}')
        print(f'cli_exit={result} comparison_reached={(root/"comparison-reached").exists()} '
              f'score_written={(root/"out").exists()}')
raise SystemExit(result)
"""
    env = os.environ.copy()
    application = Path(__import__("codeatlas").__file__).resolve().parents[2]
    evaluator = Path(__file__).resolve().parents[1]
    env["PYTHONPATH"] = os.pathsep.join(
        [str(application / "src"), str(evaluator / "scripts"), str(evaluator / "tests")]
    )
    process = subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            code,
            str(tmp_path),
            mode,
            str(application),
            str(evaluator),
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if mode == "record-snapshot":
        assert "record_snapshot_reads=1" in process.stdout.splitlines(), (
            process.stdout + process.stderr
        )
        assert process.returncode == 1, process.stdout + process.stderr
    if mode not in {"correct", "seal"}:
        assert process.returncode != 0, process.stdout + process.stderr
        assert "REFUSED:" in process.stdout, process.stdout + process.stderr
        if mode in {"sidecar-identity", "record-bytes", "record-snapshot"}:
            assert "D7 sidecar identity/binding mismatch" in process.stdout
        if mode == "sidecar-bytes":
            assert "pinned input hash mismatch: d7-sidecar.json" in process.stdout
        assert not (tmp_path / "comparison-reached").exists()
        assert not (tmp_path / "out").exists()
    else:
        assert process.returncode == 0, process.stdout + process.stderr
        assert (tmp_path / "comparison-reached").exists() == (mode == "correct")
        if mode == "seal":
            assert (tmp_path / "release-manifest.json").exists()
            assert not (tmp_path / "out").exists()
