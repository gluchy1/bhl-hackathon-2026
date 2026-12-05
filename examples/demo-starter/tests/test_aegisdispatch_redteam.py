from demo_api.analyses.aegisdispatch.backtest import evaluate, main
from demo_api.analyses.aegisdispatch.redteam_cases import THRESHOLDS, redteam_cases


def test_redteam_suite_runs_and_evaluates_every_threshold(capsys) -> None:
    suite = redteam_cases()
    assert len(suite) >= 12
    corpus = [case.to_case() for case in suite if case.valid]
    baseline, candidate, misses = evaluate(corpus)

    assert len(THRESHOLDS) >= 3
    for threshold in THRESHOLDS:
        value = threshold.measure(baseline, candidate, len(corpus), len(misses))
        assert isinstance(threshold.passes(value, baseline, candidate, len(corpus)), bool)

    main(["--suite", "redteam"])
    output = capsys.readouterr().out
    for threshold in THRESHOLDS:
        assert f"- {threshold.id}: " in output
