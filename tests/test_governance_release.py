"""Release safeguards using synthetic records only; no real governance labels."""
import sys
from pathlib import Path
import json
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import governance_release as g

SHA="a"*40
@pytest.fixture
def fixture(tmp_path):
    folder=tmp_path/"cases"/"AF-01";folder.mkdir(parents=True)
    config={"case_ids":["AF-01"],"candidate_sha":SHA,"eval_candidate_sha":"b"*40,"policy_hashes":{"AF-01":"c"*64},"scoring_definitions_sha256":g.DEFINITIONS_SHA256}
    run={"case_id":"AF-01","codeatlas_sha":SHA,"policy_sha256":"c"*64,"set":"scored","status":"ok"}
    return tmp_path,folder,config,run

@pytest.mark.parametrize("field,value",[("case_id",None),("case_id",""),("case_id","AF-02"),("codeatlas_sha","wrong"),("policy_sha256",None),("policy_sha256","wrong"),("set","dev")])
def test_invalid_identity_counts_as_no_result(fixture,field,value):
    root,folder,config,run=fixture;run[field]=value;(folder/"run.json").write_text(json.dumps(run),encoding="utf-8")
    checked,problems=g.validate_records(config,root,["AF-01"])
    assert problems and checked["AF-01"][1]

@pytest.mark.parametrize("field",["case_id","codeatlas_sha","policy_sha256"])
def test_missing_identity_is_invalid(fixture,field):
    root,folder,config,run=fixture;run.pop(field);(folder/"run.json").write_text(json.dumps(run),encoding="utf-8")
    assert g.validate_records(config,root,["AF-01"])[1]

def test_missing_record_or_definitions_fails_closed(fixture):
    root,folder,config,run=fixture
    with pytest.raises(g.InvalidRelease):g.validate_records(config,root,["AF-01"])
    (folder/"run.json").write_text(json.dumps(run),encoding="utf-8");config.pop("scoring_definitions_sha256")
    with pytest.raises(g.InvalidRelease):g.validate_records(config,root,["AF-01"])

def test_full_denominator_retains_failed_abstained_and_na():
    rows=[dict(valid=True,predicted="SATISFIED",match=True),dict(valid=False,predicted="",match=False),dict(valid=True,predicted="INSUFFICIENT_EVIDENCE",match=True),dict(valid=True,predicted="NOT_APPLICABLE",match=True)]
    result=g.measure(rows,g.RULE_DECIDED,"INSUFFICIENT_EVIDENCE")
    assert result["primary_full_denominator"]["n"]==4
    assert result["primary_full_denominator"]["k"]==3
    assert result["secondary_decided_agreement"]["n"]==1
    assert result["secondary_decided_coverage"]["n"]==4
    assert result["no_result"]==1 and result["abstained"]==1 and result["not_applicable"]==1

def test_empty_metrics_are_not_estimable():
    assert g.measure([],g.RULE_DECIDED,"INSUFFICIENT_EVIDENCE")["primary_full_denominator"]["value"] is None
