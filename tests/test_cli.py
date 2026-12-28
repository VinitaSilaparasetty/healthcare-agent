import json

from healthcare_agent.cli import main

GUIDELINES = [
    {"snippet_id": "G1", "text": "Rest and fluids help a mild headache", "keywords": ["headache"]}
]


def _write(path, payload):
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_cli_routine_prints_grounded_advice(tmp_path, capsys):
    query = tmp_path / "query.json"
    guidelines = tmp_path / "guidelines.json"
    _write(query, {"symptoms": ["mild_headache"], "question": "headache"})
    _write(guidelines, GUIDELINES)

    code = main([str(query), str(guidelines)])
    out = capsys.readouterr().out
    assert code == 0
    assert "Triage: ROUTINE" in out
    assert "[G1]" in out


def test_cli_routine_without_match_reports_none_grounded(tmp_path, capsys):
    query = tmp_path / "query.json"
    guidelines = tmp_path / "guidelines.json"
    _write(query, {"symptoms": ["mild_rash"], "question": "itchy rash"})
    _write(guidelines, GUIDELINES)

    main([str(query), str(guidelines)])
    out = capsys.readouterr().out
    assert "none grounded" in out


def test_cli_emergency_prints_action(tmp_path, capsys):
    query = tmp_path / "query.json"
    guidelines = tmp_path / "guidelines.json"
    _write(query, {"symptoms": ["chest_pain"], "question": "chest hurts"})
    _write(guidelines, GUIDELINES)

    main([str(query), str(guidelines)])
    out = capsys.readouterr().out
    assert "Triage: EMERGENCY" in out
    assert "Action:" in out
