"""Tests for run_all.py (Role 5): the step list, the results table and one real step."""

import json
import os

import pytest

import run_all

ROOT = run_all.ROOT


def test_step_ids_are_unique_and_ordered():
    ids = [s.id for s in run_all.STEPS]
    assert ids == sorted(ids)
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("step", run_all.STEPS, ids=lambda s: s.id)
def test_every_step_points_at_an_existing_script(step):
    cwd = os.path.join(ROOT, step.cwd)
    assert os.path.isdir(cwd)
    if step.cmd[0] == "-m":
        script = os.path.join(ROOT, *step.cmd[1].split(".")) + ".py"
    else:
        script = os.path.join(cwd, step.cmd[0])
    assert os.path.isfile(script), script


def test_output_names_cannot_collide():
    # Two steps never share an id, so names only collide inside one step, where the basename is unique.
    a, b = run_all.STEPS[5], run_all.STEPS[7]
    assert run_all.output_name(a, "x/S1.png") == "06_statefb_S1.png"
    assert run_all.output_name(b, "x/benchmark_metrics.csv") == "08_benchmark_metrics.csv"


def test_quick_skips_only_the_slow_steps():
    quick = run_all.select_steps(quick=True)
    assert all(not s.slow for s in quick)
    assert len(quick) == len(run_all.STEPS) - sum(s.slow for s in run_all.STEPS)
    assert [s.id for s in run_all.select_steps(only=["04", "08"])] == ["04", "08"]
    with pytest.raises(SystemExit):
        run_all.select_steps(only=["99"])


def _write(path, text):
    path.write_text(text)
    return str(path)


def test_results_table_copies_values_and_handles_nan(tmp_path):
    bench = _write(tmp_path / "b.csv",
                   "scenario,controller,peak_Td_C,overshoot_K,ss_error_K,mean_P_W,settling_s\n"
                   "S4,PI,75.034,0.034,-0.0001,50.33,nan\n")
    rel = _write(tmp_path / "r.csv",
                 "case,onset_s,controller,runs,false_alarms,hits,misses,median_delay_s,max_delay_s\n"
                 "stuck,600,PI,20,0,19,1,3.2,9.75\n")
    table = run_all.build_results_table(bench, rel, "abc1234")
    assert "| S4 | PI | 0.03 | 0.00 | 75.03 | 50.3 | – |" in table   # no "-0.00", NaN shown as –
    assert "| stuck | PI | 19 / 20 | 0 | 3.20 | 9.75 |" in table
    assert "abc1234" in table and "SIMULATED" in table


def test_results_table_says_when_a_part_was_not_run(tmp_path):
    table = run_all.build_results_table(None, str(tmp_path / "missing.csv"))
    assert table.count("_Not run") == 2


def test_refuses_to_wipe_a_folder_it_did_not_make(tmp_path):
    (tmp_path / "keep.txt").write_text("mine")
    with pytest.raises(SystemExit):
        run_all.main(["--only", "01", "--out", str(tmp_path)])
    assert (tmp_path / "keep.txt").exists()


def test_one_real_step_end_to_end(tmp_path):
    out = tmp_path / "figures"
    assert run_all.main(["--only", "01", "--out", str(out)]) == 0
    assert (out / "01_baseline_open_loop.png").stat().st_size > 0
    assert "_Not run" in (out / "results_table.md").read_text()
    m = json.loads((out / "manifest.json").read_text())
    assert m["steps"][0]["ok"] and m["steps"][0]["files"] == ["01_baseline_open_loop.png"]
    assert "git_commit" in m
    # A second run may wipe the folder, because run_all.py made it.
    assert run_all.main(["--only", "01", "--out", str(out)]) == 0


def test_stale_check_ignores_float_noise_but_not_real_changes(tmp_path):
    base = _write(tmp_path / "a.csv", "scenario,x,y\nS1,75.23614443555843,nan\n")
    noise = _write(tmp_path / "b.csv", "scenario,x,y\nS1,75.23614443555845,nan\n")
    real = _write(tmp_path / "c.csv", "scenario,x,y\nS1,75.24,nan\n")
    renamed = _write(tmp_path / "d.csv", "scenario,x,y\nS2,75.23614443555843,nan\n")
    shorter = _write(tmp_path / "e.csv", "scenario,x,y\n")
    assert run_all.tables_match(base, noise)
    assert not run_all.tables_match(base, real)
    assert not run_all.tables_match(base, renamed)
    assert not run_all.tables_match(base, shorter)
