from trustchain.story import make_engine, run_story


def test_tamper_detected_and_reliability_drops(tmp_path):
    engine = make_engine(tmp_path)
    first, result, second = run_story(engine)

    assert first.decision.outcome == "APPROVE" and first.conflicts
    assert result["label"] == "bad_source"
    assert result["blamed_sources"] == ["application_form"]
    assert result["after"]["application_form"] < result["before"]["application_form"]
    assert second.decision.outcome == "ESCALATE"

    assert engine.ledger.verify_chain() == (True, None)
    engine.ledger.tamper(0)
    assert engine.ledger.verify_chain() == (False, 0)
