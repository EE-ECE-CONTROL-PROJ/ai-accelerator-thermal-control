"""Verify that the report can be reproduced using the actual team modules."""
from report_reproduction.run_experiments import run_experiments, verify_reference
from report_reproduction.long_protection import extend


def test_submission_report_reference():
    # Includes the new experiments, numerical tables and representative traces.
    # No PDF tools are needed by the numerical test.
    data = run_experiments()
    assert data["checks"] == {
        "benchmark_rows_matched": 16,
        "noise_rows_matched": 5,
        "pi_fault_runs_matched": 120,
    }
    extend(data)
    verify_reference(data, include_long=True)

