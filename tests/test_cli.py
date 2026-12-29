import json

from healthcare_agent.audit import AuditStore
from healthcare_agent.cli import main

GUIDELINES = [
    {"snippet_id": "G1", "text": "Rest and fluids help a mild headache", "keywords": ["headache"]}
]


def _write(path, payload):
    path.write_text(json.dumps(payload), encoding="utf-8")


def _inputs(tmp_path, query_payload):
    query = tmp_path / "query.json"
    guidelines = tmp_path / "guidelines.json"
    _write(query, query_payload)
    _write(guidelines, GUIDELINES)
    audit = tmp_path / "trail.db"
    return [str(query), str(guidelines), "--audit", str(audit)], audit


def test_cli_routine_prints_grounded_advice(tmp_path, capsys):
    argv, _ = _inputs(tmp_path, {"symptoms": ["mild_headache"], "question": "headache"})
    code = main(argv)
    out = capsys.readouterr().out
    assert code == 0
    assert "Triage: ROUTINE" in out
    assert "[G1]" in out


def test_cli_routine_without_match_reports_none_grounded(tmp_path, capsys):
    argv, _ = _inputs(tmp_path, {"symptoms": ["mild_rash"], "question": "itchy rash"})
    main(argv)
    out = capsys.readouterr().out
    assert "none grounded" in out


def test_cli_emergency_prints_action(tmp_path, capsys):
    argv, _ = _inputs(tmp_path, {"symptoms": ["chest_pain"], "question": "chest hurts"})
    main(argv)
    out = capsys.readouterr().out
    assert "Triage: EMERGENCY" in out
    assert "Action:" in out


def test_cli_writes_the_run_to_the_audit_trail(tmp_path):
    argv, audit = _inputs(tmp_path, {"symptoms": ["mild_headache"], "question": "headache"})
    main(argv)
    stored = AuditStore(str(audit)).recent()
    assert stored[0].escalation == "ROUTINE"


def test_cli_rejects_malformed_query(tmp_path, capsys):
    query = tmp_path / "query.json"
    guidelines = tmp_path / "guidelines.json"
    _write(query, {"symptoms": "chest_pain"})
    _write(guidelines, GUIDELINES)
    code = main([str(query), str(guidelines), "--audit", str(tmp_path / "t.db")])
    assert code == 2
    assert "input error" in capsys.readouterr().err


def test_cli_reports_a_missing_file(tmp_path, capsys):
    code = main([str(tmp_path / "missing.json"), str(tmp_path / "none.json")])
    assert code == 2
    assert "cannot read input" in capsys.readouterr().err
