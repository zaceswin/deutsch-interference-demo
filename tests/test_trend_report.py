import json

from benchmarks.trend_report import compare_reports, find_regressions, render_markdown


def write_report(path, means):
    path.write_text(
        json.dumps(
            {
                "backend_summary": {
                    backend: {"mean_seconds": value} for backend, value in means.items()
                }
            }
        )
    )


def test_trend_report_marks_faster_candidate(tmp_path):
    baseline = tmp_path / "baseline.json"
    candidate = tmp_path / "candidate.json"
    write_report(baseline, {"statevector": 1.0})
    write_report(candidate, {"statevector": 0.8})

    report = compare_reports(baseline, {"optimized": candidate})
    values = report["comparisons"]["optimized"]["statevector"]
    assert abs(values["improvement_percent"] - 20.0) < 1e-9
    assert find_regressions(report, 5.0) == []
    assert "optimized" in render_markdown(report)


def test_trend_report_detects_regression(tmp_path):
    baseline = tmp_path / "baseline.json"
    candidate = tmp_path / "candidate.json"
    write_report(baseline, {"stabilizer": 1.0})
    write_report(candidate, {"stabilizer": 1.2})

    report = compare_reports(baseline, {"slower": candidate})
    regressions = find_regressions(report, 5.0)
    assert regressions[0]["backend"] == "stabilizer"
    assert abs(regressions[0]["regression_percent"] - 20.0) < 1e-9
