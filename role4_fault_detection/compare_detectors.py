
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

from role4_fault_detection.detector import (
    Detector,
    UpDownDetector,
    WeightedDetector,
    AdaptiveWeightedDetector,
)


# ==================================================
# 1. Experiment parameters
# ==================================================

DT = 0.1
DURATION = 20.0
FAULT_START = 10.0
NOISE_STD = 0.3
RANDOM_SEED = 42

RESIDUAL_THRESHOLD = 2.0
HIGH_THRESHOLD = 5.0

NORMAL_WEIGHT = 1
HIGH_WEIGHT = 2
DECAY = 1

INITIAL_LIMIT = 4
STABLE_LIMIT = 3

CONVERGENCE_TOL = 0.5
CONVERGENCE_TIME = 3.0

MIN_ABNORMAL_READINGS = 2

RESULTS_DIR = Path("role4_fault_detection/results")


# ==================================================
# 2. Detector configurations
# ==================================================

def create_detectors():

    weighted_params = dict(
        threshold=RESIDUAL_THRESHOLD,
        high_threshold=HIGH_THRESHOLD,
        normal_weight=NORMAL_WEIGHT,
        high_weight=HIGH_WEIGHT,
        decay=DECAY,
        min_abnormal_readings=MIN_ABNORMAL_READINGS,
    )

    return {
        "Original (3)": Detector(
            RESIDUAL_THRESHOLD, 3
        ),

        "UpDown (2)": UpDownDetector(
            RESIDUAL_THRESHOLD, 2
        ),

        "UpDown (3)": UpDownDetector(
            RESIDUAL_THRESHOLD, 3
        ),

        "Weighted (3)": WeightedDetector(
            required_readings=3,
            **weighted_params
        ),

        "Weighted (4)": WeightedDetector(
            required_readings=4,
            **weighted_params
        ),

        "Adaptive (4 to 3)": AdaptiveWeightedDetector(
            initial_limit=INITIAL_LIMIT,
            stable_limit=STABLE_LIMIT,
            convergence_tol=CONVERGENCE_TOL,
            convergence_time=CONVERGENCE_TIME,
            **weighted_params
        ),
    }


# ==================================================
# 3. Create residual scenarios
# ==================================================

def create_scenarios():

    rng = np.random.default_rng(RANDOM_SEED)

    t = np.arange(0, DURATION, DT)

    noise = rng.normal(0, NOISE_STD, len(t))
    fault_mask = t >= FAULT_START

    scenarios = {}

    # Healthy sensor
    scenarios["Healthy sensor"] = (
        noise.copy(),
        None
    )

    # Single measurement spike
    spike = noise.copy()
    spike[len(t) // 2] += 15

    scenarios["Single spike"] = (
        spike,
        None
    )

    # Persistent small fault
    small_fault = noise.copy()
    small_fault[fault_mask] += 3

    scenarios["Small persistent fault"] = (
        small_fault,
        FAULT_START
    )

    # Persistent severe fault
    severe_fault = noise.copy()
    severe_fault[fault_mask] += 7

    scenarios["Severe persistent fault"] = (
        severe_fault,
        FAULT_START
    )

    # Intermittent fault: two abnormal samples,
    # followed by one normal sample
    intermittent = noise.copy()

    fault_indices = np.where(fault_mask)[0]

    for i, index in enumerate(fault_indices):
        if i % 3 != 2:
            intermittent[index] += 4

    scenarios["Intermittent fault"] = (
        intermittent,
        FAULT_START
    )

    # Initial observer mismatch without a sensor fault
    startup = noise + 4 * np.exp(-0.4 * t)

    scenarios["Observer startup"] = (
        startup,
        None
    )

    # Gradually developing fault
    gradual = noise.copy()

    gradual[fault_mask] += (
        0.6 * (t[fault_mask] - FAULT_START)
    )

    scenarios["Gradual fault"] = (
        gradual,
        FAULT_START
    )

    return t, scenarios


# ==================================================
# 4. Run one detector
# ==================================================

def run_detector(detector, residuals):

    detector.reset()

    counters = []
    limits = []
    alarms = []

    latched_alarm = False

    for residual in residuals:

        detected = detector.update(
            float(residual), DT
        )

        latched_alarm = latched_alarm or detected

        counters.append(detector.count)

        limits.append(
            getattr(
                detector,
                "current_limit",
                detector.required_readings
            )
        )

        alarms.append(latched_alarm)

    return (
        np.array(counters),
        np.array(limits),
        np.array(alarms)
    )


# ==================================================
# 5. Evaluate detection performance
# ==================================================

def evaluate(t, alarms, fault_start):

    alarm_indices = np.flatnonzero(alarms)

    if len(alarm_indices) == 0:

        if fault_start is None:
            return "Correct rejection", None

        return "Missed fault", None

    first_alarm = t[alarm_indices[0]]

    if fault_start is None:
        return "False alarm", None

    if first_alarm < fault_start:
        return "Early false alarm", None

    delay = first_alarm - fault_start

    return "Detected", delay


# ==================================================
# 6. Compare and plot detectors
# ==================================================

def main():

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    t, scenarios = create_scenarios()

    for index, (scenario, data) in enumerate(
        scenarios.items(), start=1
    ):

        residuals, fault_start = data

        print("\n" + "=" * 65)
        print(scenario)
        print("=" * 65)

        fig, axes = plt.subplots(
            4, 1,
            figsize=(12, 12),
            sharex=True
        )

        axes[0].plot(
            t, np.abs(residuals),
            label="Absolute residual"
        )

        axes[0].axhline(
            RESIDUAL_THRESHOLD,
            linestyle="--",
            label="Normal threshold"
        )

        axes[0].axhline(
            HIGH_THRESHOLD,
            linestyle="--",
            label="Severe threshold"
        )

        for name, detector in create_detectors().items():

            counts, limits, alarms = run_detector(
                detector, residuals
            )

            status, delay = evaluate(
                t, alarms, fault_start
            )

            delay_text = (
                f"{delay:.2f} s"
                if delay is not None
                else "-"
            )

            print(
                f"{name:22s} "
                f"{status:20s} "
                f"{delay_text}"
            )

            axes[1].plot(
                t, counts, label=name
            )

            axes[2].plot(
                t, limits, label=name
            )

            axes[3].step(
                t,
                alarms.astype(int),
                where="post",
                label=name
            )

        for ax in axes:

            if fault_start is not None:
                ax.axvline(
                    fault_start,
                    color="black",
                    linestyle=":"
                )

            ax.grid(True, alpha=0.3)
            ax.legend(fontsize=8)

        axes[0].set_ylabel("Residual [C]")
        axes[1].set_ylabel("Counter")
        axes[2].set_ylabel("Counter limit")
        axes[3].set_ylabel("Alarm")
        axes[3].set_xlabel("Time [s]")

        axes[3].set_yticks([0, 1])

        fig.suptitle(scenario)

        fig.tight_layout()

        filename = (
            f"{index:02d}_"
            + scenario.lower().replace(" ", "_")
            + ".png"
        )

        fig.savefig(
            RESULTS_DIR / filename,
            dpi=200
        )

        plt.close(fig)

    print("\nAll experiments completed.")
    print(f"Results saved in: {RESULTS_DIR}")


if __name__ == "__main__":
    main()
