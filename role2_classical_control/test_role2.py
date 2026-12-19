"""Tests for the Role 2 simulation loop. Run from this folder: python -m pytest"""

from plant import F_MAX, F_MIN, TA, RDH, RHA, P_IDLE, K
from controllers import ConstantFrequency, ThresholdController
from scenarios import s1_cold_start, s4_cooling_fault
from simulation import run_simulation


def test_open_loop_reaches_formula_steady_state():
    log = run_simulation(ConstantFrequency(F_MAX), s1_cold_start())
    expected = TA + (RDH + RHA) * (P_IDLE + K * 1.0 * F_MAX ** 2)
    assert abs(log["Td"][-1] - expected) < 0.2


def test_saturation_is_applied():
    log = run_simulation(ConstantFrequency(5.0), s1_cold_start())
    assert (log["f_req"] == 5.0).all()
    assert (log["f_applied"] == F_MAX).all()

    log = run_simulation(ConstantFrequency(0.0), s1_cold_start())
    assert (log["f_applied"] == F_MIN).all()


def test_threshold_lowers_f_when_hot_and_raises_when_cool():
    ctrl = ThresholdController(h=1.0)
    ctrl.reset()
    assert ctrl.update(75.0, 80.0, 0.1) == F_MIN   # too hot
    assert ctrl.update(75.0, 70.0, 0.1) == F_MAX   # too cool
    assert ctrl.update(75.0, 75.5, 0.1) == F_MAX   # inside band: keep previous


def test_threshold_keeps_temperature_near_target():
    log = run_simulation(ThresholdController(h=1.0), s1_cold_start())
    late = log["Td"][log["t"] > 400]
    assert late.max() < 80.0 and late.min() > 70.0


def test_scenario_applies_fault_mid_run():
    log = run_simulation(ConstantFrequency(1.0), s4_cooling_fault())
    assert log["rha"][0] == RHA
    assert log["rha"][-1] > RHA


def test_operating_frequency_holds_target():
    from controllers import operating_frequency, PController
    from scenarios import s2_burst, T_EVENT
    f0 = operating_frequency(0.8, RHA)
    assert abs(f0 - 1.1456) < 1e-3
    log = run_simulation(PController(0.5, f0), s2_burst())
    before = log["e"][log["t"] < T_EVENT][-1]
    assert abs(before) < 0.01          # no error at the design point


def test_p_controller_direction_and_steady_state_error():
    from controllers import operating_frequency, PController
    from scenarios import s2_burst
    f0 = operating_frequency(0.8, RHA)
    ctrl = PController(0.5, f0)
    assert ctrl.update(75.0, 76.0, 0.1) < f0   # too hot -> lower f
    assert ctrl.update(75.0, 74.0, 0.1) > f0   # too cool -> raise f
    log = run_simulation(PController(0.5, f0), s2_burst())
    assert -0.4 < log["e"][-1] < -0.1          # P leaves a (small) negative error after the burst


# ---------- PI controller (Kp = 0.25, Ki = 0.06, Wasem 18 Dec 2026, D-014) ----------

def _pi(anti_windup=True):
    from controllers import operating_frequency, PIController
    from run_compare import KP_PI, KI
    return PIController(KP_PI, KI, operating_frequency(0.8, RHA), anti_windup=anti_windup)


def test_pi_removes_steady_state_error_after_burst():
    from scenarios import s2_burst
    log = run_simulation(_pi(), s2_burst())
    assert abs(log["e"][-1]) < 1e-3            # P leaves -0.24 K here; PI drives it to 0


def test_pi_removes_error_after_cooling_fault():
    log = run_simulation(_pi(), s4_cooling_fault())
    assert abs(log["e"][-1]) < 1e-3


def test_pi_direction():
    ctrl = _pi()
    ctrl.reset()
    assert ctrl.update(75.0, 76.0, 0.1) < ctrl.f0   # too hot -> lower f
    ctrl.reset()
    assert ctrl.update(75.0, 74.0, 0.1) > ctrl.f0   # too cool -> raise f


def test_pi_integrator_freezes_only_when_pushing_into_saturation():
    ctrl = _pi()
    ctrl.reset()
    ctrl.update(75.0, 25.0, 0.1)                     # cold: f_try > F_MAX and e > 0
    assert ctrl.frozen and ctrl.I == 0.0
    ctrl.update(75.0, 76.0, 0.1)                     # hot: e < 0 pulls out of saturation
    assert not ctrl.frozen and ctrl.I < 0.0          # integrator unwinds at once
    ctrl.reset()
    ctrl.update(75.0, 100.0, 0.1)                    # very hot: f_try < F_MIN and e < 0
    assert ctrl.frozen and ctrl.I == 0.0


def test_pi_anti_windup_prevents_cold_start_overshoot():
    on = run_simulation(_pi(anti_windup=True), s1_cold_start())
    off = run_simulation(_pi(anti_windup=False), s1_cold_start())
    assert on["Td"].max() - 75.0 < 0.2               # simulated 0.10 K
    assert off["Td"].max() - 75.0 > 5.0              # without clamping: ~17 K windup overshoot


def test_comparison_threshold_stays_in_band_but_switches_a_lot():
    """run_compare.py: on S2 the threshold controller keeps T_d near T_ref, at the cost of chatter."""
    from run_compare import controllers, metrics
    from controllers import operating_frequency
    from scenarios import s2_burst, T_EVENT
    log = run_simulation(controllers(operating_frequency(0.8, RHA))["Threshold"], s2_burst(w0=0.8, dw=0.2))
    m = metrics(log, T_EVENT)
    assert m["max over [K]"] < 1.0                  # band h = 0.75 K (D-014) plus thermal lag (simulated 0.80 K)
    assert m["switches"] > 100                      # simulated 889 switches in 800 s


def test_comparison_pi_has_smallest_final_error_on_s2_to_s4():
    from run_compare import controllers, metrics
    from controllers import operating_frequency
    from scenarios import s2_burst, s3_heavy_light_heavy, s4_cooling_fault, T_EVENT
    f0 = operating_frequency(0.8, RHA)
    for sc in (s2_burst(w0=0.8, dw=0.2), s3_heavy_light_heavy(), s4_cooling_fault()):
        final = {n: metrics(run_simulation(c, sc), T_EVENT)["final |e| [K]"] for n, c in controllers(f0).items()}
        assert final["PI"] < 0.01
        assert final["PI"] < final["P"] and final["PI"] < final["Threshold"]


# ---------- Retune for the agreed 0.3 K sensor noise (D-013, D-014) ----------

def test_retuned_pi_halves_clock_jitter_under_noise():
    """Jitter of f is about Kp * sigma, so halving Kp should halve it."""
    from controllers import operating_frequency, PIController
    from run_compare import KP_PI, KI
    from scenarios import s2_burst
    from simulator.sensor import Sensor
    f0 = operating_frequency(0.8, RHA)

    def jitter(kp, ki):
        log = run_simulation(PIController(kp, ki, f0), s2_burst(), sensor=Sensor(noise_std=0.3), seed=400)
        return log["f_applied"][log["t"] >= 1500.0].std()

    old, new = jitter(0.5, 0.12), jitter(KP_PI, KI)
    assert 0.4 < new / old < 0.6                      # simulated, seed 400: 0.153 -> 0.076 GHz (20-seed mean: 0.156 -> 0.078)


# ---------- Slowly refreshed sensor (sensor_timing.py) ----------

def test_slow_sensor_holds_its_value_and_applies_the_delay():
    from sensor_timing import SlowSensor
    s = SlowSensor(hold=0.5, delay=0.2, noise_std=0.0)
    s.reset(seed=1)
    out = [s.read(float(k), k * 0.1) for k in range(60)]    # "temperature" = step number
    new = [k for k in range(1, 60) if out[k] != out[k - 1]]
    assert all(b - a == 5 for a, b in zip(new[1:], new[2:]))   # a new value every 0.5 s
    assert all(out[k] == k - 2 for k in new[1:])               # and it is 0.2 s old


def test_retuned_pi_tolerates_the_measured_refresh_better_than_the_old_gains():
    import numpy as np
    from sensor_timing import one
    old, new = (np.mean([one(("PI", g, (0.45, 0.1), 1, s))[0] for s in (400, 401, 402)])
                for g in ((0.5, 0.12), (0.25, 0.06)))
    assert new < 1.0 and new < old                             # S2, limit 1 K
