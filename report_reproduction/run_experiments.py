"""Replay the submitted report's standard cases and supplementary experiments.

Run from the repository root: python -m report_reproduction.run_experiments
All plant, control, observer, detector and metric calculations use the team's
existing modules and Role 6's actual controller configurations.
"""
import argparse
import csv
import json
import math
import pathlib
import subprocess
import sys
from statistics import median

import numpy as np
import scipy

ROOT = pathlib.Path(__file__).resolve().parent
REPO = ROOT.parent
OUTPUT = ROOT / "results" / "experiment_data.json"
REFERENCE = ROOT / "experiment_data.json"
BASELINE = "80ccd47832a9f608e6e0da2d7d643dc25c949554"
sys.path.insert(0, str(REPO / "role2_classical_control"))

from params import F_MIN, F_MAX, P_IDLE, K, F_REF, RHA
from role2_classical_control.controllers import PIController, ConstantFrequency
from role2_classical_control.run_compare import KP_PI, KI, W0
from role2_classical_control.controllers import operating_frequency
from role2_classical_control.scenarios import (
    s1_cold_start, s2_burst, s3_heavy_light_heavy, s4_cooling_fault, Scenario,
)
from role3_state_space.modern_control import Observer, StateFeedbackController
from role4_fault_detection.detector import AdaptiveMeanDetector
from role4_fault_detection.validate_pi import NoiseStepSensor
from role6_validation.robustness import setups
from role6_validation.metrics import compute_metrics
from role6_validation.reliability import CASES, SEEDS, run_case
from simulator.loop import run_simulation
from simulator.sensor import Sensor
from role1_thermal_model import thermal_model as plant

F0 = operating_frequency(W0, RHA)
SCENS = [(s1_cold_start, 0), (s2_burst, 1000),
         (s3_heavy_light_heavy, 1000), (s4_cooling_fault, 1000)]
if (KP_PI, KI, W0) != (0.25, 0.06, 0.8):
    raise RuntimeError("The submission uses D-014. Check out the documented baseline.")

def git_revision():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=REPO, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def json_safe(value):
    """Use standard JSON null for missing/non-finite values."""
    if isinstance(value, dict):
        return {k: json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def load_data(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def save_data(path, data):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(json_safe(data), allow_nan=False, separators=(",", ":")),
                   encoding="utf-8")
    tmp.replace(path)


def compare_values(actual, expected, label):
    """Recursively compare numerical data; tolerate floating-point platform variation."""
    if isinstance(expected, dict):
        for key, v in expected.items():
            assert key in actual, (label, key)
            compare_values(actual[key], v, f"{label}.{key}")
    elif isinstance(expected, list):
        assert len(actual) == len(expected), label
        for i, (a, b) in enumerate(zip(actual, expected)):
            compare_values(a, b, f"{label}[{i}]")
    elif expected is None:
        assert actual is None or (isinstance(actual, float) and math.isnan(actual)), label
    elif isinstance(expected, bool) or isinstance(expected, str):
        assert actual == expected, (label, actual, expected)
    else:
        assert math.isclose(actual, expected, rel_tol=3e-8, abs_tol=1e-8), (label, actual, expected)


def verify_reference(actual, include_long=False):
    """Compare a fresh run with compact historical report evidence."""
    expected = load_data(REFERENCE)
    for key, value in expected["metrics"].items():
        if key == "long_protection" and not include_long:
            continue
        compare_values(actual[key], value, key)
    for name, trace in expected["trace_samples"].items():
        if name.startswith("severe_long_") and not include_long:
            continue
        actual_trace = actual["traces"][name]
        for key, expected_value in trace["values"].items():
            if isinstance(expected_value, list):
                values = [actual_trace[key][i] for i in trace["indices"]]
            else:
                values = actual_trace[key]
            compare_values(values, expected_value, name + "." + key)
    print("Archived report reference matched.", flush=True)

def log_dict(log, keys=('Td','Th','Td_hat','Th_hat','T_meas','f_applied','P','W','residual','alarm'), step=1):
    d={'t':log['t'][::step].tolist()}
    for k in keys: d[k]=log[k][::step].tolist()
    return d
def read_csv(name): return list(csv.DictReader((REPO/name).open(encoding='utf-8-sig',newline='')))
def compare_numeric(a,b,omit=()):
    for k,v in a.items():
        if k in omit: continue
        assert k in b, k
        if isinstance(v,str): assert v==b[k],(k,v,b[k])
        else:
            z=float(b[k])
            assert math.isclose(v,z,rel_tol=3e-8,abs_tol=1e-8) or (math.isnan(v) and math.isnan(z)),(k,v,z)


def run_experiments():
    repo_bench=read_csv('role6_validation/results/benchmark_metrics.csv')
    repo_rel=read_csv('role6_validation/results/reliability.csv')
    repo_noise=read_csv('role6_validation/results/robustness_noise.csv')
    out={'commit':BASELINE,'execution_commit':git_revision(),'numpy':np.__version__,'scipy':scipy.__version__,'python':sys.version.split()[0], 'trace_resolution':'full',
         'benchmark':[],'noise_s4':[],'pi_fault':[],'ablation':[],'protection':[],'checks':{},'traces':{}}
    o=Observer(); sf=StateFeedbackController()
    A,B,C,D=map(np.asarray,(*plant.state_space_matrices(), *plant.output_matrices()))
    out['model']={'A':A.tolist(),'B':B.tolist(),'C':C.tolist(),'D':D.tolist(),'L':o.L.tolist(),'Kx':sf.Kx.tolist(),
                  'f0':F0,'plant_poles':np.linalg.eigvals(A).tolist(),
                  'observer_poles':np.linalg.eigvals(A-o.L@C).tolist(),
                  'feedback_poles':np.linalg.eigvals(A-B@sf.Kx).tolist()}
    assert np.linalg.matrix_rank(np.column_stack((B,A@B)))==2
    assert np.linalg.matrix_rank(np.vstack((C,C@A)))==2
    assert math.isclose(plant.calculate_power(1,1.3),94.5)
    assert plant.saturate_frequency(2)==1.3 and plant.saturate_frequency(.1)==.5

    def make_rows(name, log, t0):
        return dict(scenario=name[0],controller=name[1],**compute_metrics(log,t_start=t0))
    for make,t0 in SCENS:
        for name,(ctrl,obs) in setups().items():
            if name=='PI+LPF': continue
            sc=make();log=run_simulation(ctrl,sc,observer=obs)
            row=make_rows((sc.name,name),log,t0)
            baseline=next(r for r in repo_bench if r['scenario']==sc.name and r['controller']==name)
            compare_numeric(row,baseline)
            assert np.all(log['f_applied']>=F_MIN) and np.all(log['f_applied']<=F_MAX)
            assert np.max(np.abs(log['P']-(P_IDLE+K*log['W']*(log['f_applied']/F_REF)**2)))<1e-10
            out['benchmark'].append(row)
            # Keep all temperature and frequency dynamics for the plots.
            out['traces'][sc.name+'_'+name]=log_dict(log,('Td','Th','f_applied','P'),step=2 if name!='Threshold' else 1)
        print('Benchmark matches:',make().name,flush=True)
    out['checks']['benchmark_rows_matched']=len(out['benchmark'])

    # Cold-start anti-windup comparison, identical PI gains.
    noaw=run_simulation(PIController(KP_PI,KI,F0,anti_windup=False),s1_cold_start())
    fixed=run_simulation(ConstantFrequency(F_MAX),s1_cold_start())
    out['traces']['S1_noaw']=log_dict(noaw,('Td','f_applied'),step=2)
    out['traces']['S1_fixed']=log_dict(fixed,('Td','f_applied'),step=2)
    out['antiwindup']={'without_peak':float(noaw['Td'].max()),'with_peak':next(r['peak_Td_C'] for r in out['benchmark'] if r['scenario']=='S1' and r['controller']=='PI'),'fixed_peak':float(fixed['Td'].max())}
    print('Anti-windup peaks',out['antiwindup'],flush=True)

    # Directly isolate the hidden-state term without claiming a separately optimized design.
    class DieOnly(StateFeedbackController):
        def __init__(self):
            super().__init__()
            self.Kx=self.Kx.copy(); self.Kx[0,1]=0.
    for make,t0 in SCENS:
        sc=make()
        log=run_simulation(DieOnly(),sc,observer=Observer())
        row=make_rows((sc.name,'Die-only ablation'),log,t0)
        out['ablation'].append(row)
        out['traces'][sc.name+'_DieOnly']=log_dict(log,('Td','Th','f_applied','P'),step=2)
    out['ablation_poles']=np.linalg.eigvals(A-B@DieOnly().Kx).tolist()
    print('Ablation completed',flush=True)

    # Deliberately wrong initialization; no direct access to true temperatures after reset.
    class OffsetObserver(Observer):
        def reset(self,Td0,Th0):
            super().reset(30.,35.)
    sc=Scenario('observer-test','deliberate initial estimate error',50.,lambda t:.8 if t<25. else 1.,lambda t:RHA,55.,48.)
    log=run_simulation(ConstantFrequency(1.05),sc,observer=OffsetObserver())
    err=np.hypot(log['Td_hat']-log['Td'],log['Th_hat']-log['Th'])
    out['observer_test']={'initial_norm':float(err[0]),'final_norm':float(err[-1]),'time_below_0p1':float(log['t'][np.flatnonzero(err<.1)[0]]),
                         'die_rmse':float(np.sqrt(np.mean((log['Td_hat']-log['Td'])**2))),
                         'heatsink_rmse':float(np.sqrt(np.mean((log['Th_hat']-log['Th'])**2)))}
    out['traces']['observer']=log_dict(log,('Td','Th','Td_hat','Th_hat','residual'))
    out['traces']['observer']['err']=err.tolist()
    print('Wrong initialization test',out['observer_test'],flush=True)

    # Noise S4, same seeds 0..4 as the committed robustness runs (five controller setups).
    for name in setups():
        metrics=[]
        for seed in range(5):
            ctrl,obs=setups()[name]
            log=run_simulation(ctrl,s4_cooling_fault(),observer=obs,sensor=Sensor(noise_std=.3),seed=seed)
            metrics.append(compute_metrics(log,t_start=1000.))
            if seed==0 and name in ('PI','StateFB','PI+LPF'):
                out['traces']['noise_'+name]=log_dict(log,('Td','Th','Td_hat','Th_hat','f_applied','T_meas'),step=1)
        row={'controller':name,'runs':5}
        for key in ['peak_Td_C','overshoot_K','ss_error_K','ripple_K','f_travel_GHz','switches','J_per_GHz_s','work_GHz_s','sat_pct']:
            values=np.array([m[key] for m in metrics])
            row[key]=float(values.mean());row[key+'_std']=float(values.std(ddof=1))
        ref=next(r for r in repo_noise if float(r['noise_std_K'])==.3 and r['scenario']=='S4' and r['controller']==name)
        compare_numeric(row,ref)
        out['noise_s4'].append(row)
        print('Noise S4 matches:',name,flush=True)
    out['checks']['noise_rows_matched']=len(out['noise_s4'])

    # Repeat the report's retuned PI fault matrix (120 runs), not the historical validate_pi.py gains.
    for case,onset in CASES:
        results=[run_case('PI',case,onset,seed,setup=setups()['PI']) for seed in SEEDS]
        statuses=[r[0] for r in results]
        delays=[r[1] for r in results if r[0]=='hit']
        peaks=[r[2] for r in results if r[0]=='hit']
        row={'case':case,'onset_s':onset,'controller':'PI','runs':len(results),'false_alarms':statuses.count('false'),
             'hits':len(delays),'misses':statuses.count('miss'),'median_delay_s':round(median(delays),2) if delays else float('nan'),
             'max_delay_s':round(max(delays),2) if delays else float('nan'),'delays_over_5s':sum(d>5 for d in delays),
             'peak_Td_C':round(max(peaks),2) if peaks else float('nan')}
        ref=next(r for r in repo_rel if r['case']==case and r['onset_s']==('' if onset is None else str(onset)) and r['controller']=='PI')
        compare_numeric(row,ref,omit=('onset_s',))
        out['pi_fault'].append(row)
        print('PI fault case matches',row,flush=True)
    out['checks']['pi_fault_runs_matched']=sum(r['runs'] for r in out['pi_fault'])

    # Added one illustrative residual trace per fault type plus severe safe-mode on/off using seed 400.
    class TraceDetector(AdaptiveMeanDetector):
        def reset(self):
            super().reset();self.mean_trace=[];self.threshold_trace=[]
        def update(self,residual,dt):
            alarm=super().update(residual,dt)
            self.mean_trace.append(self._mean.total/len(self._mean.values))
            self.threshold_trace.append(self.threshold)
            return alarm
    def make_fault(case,onset,sev=2.2):
        sc=s1_cold_start();sens=NoiseStepSensor()
        if case=='bias':sens.bias,sens.bias_start=5.,onset
        elif case=='stuck':sens.stuck_start=onset
        else:sc.rha=lambda t: .5 if t<onset else (sev if case=='severe cooling' else .7)
        return sc,sens
    for case,onset in [('bias',500),('stuck',500),('weak cooling',500),('severe cooling',600)]:
        sc,sens=make_fault(case,onset)
        det=TraceDetector();ctrl,_=setups()['PI']
        log=run_simulation(ctrl,sc,sensor=sens,observer=Observer(),detector=det,seed=400)
        data=log_dict(log,('Td','Th','Td_hat','Th_hat','f_applied','residual','T_meas','alarm'))
        data['mean']=det.mean_trace;data['theta']=det.threshold_trace
        out['traces']['fault_'+case]=data
        first=np.flatnonzero(log['alarm'])
        data['alarm_time']=float(log['t'][first[0]]) if first.size else None
        sc,sens=make_fault(case,onset);ctrl,_=setups()['PI']
        onlog=run_simulation(ctrl,sc,sensor=sens,observer=Observer(),detector=AdaptiveMeanDetector(),safe_mode=True,seed=400)
        onfirst=np.flatnonzero(onlog['alarm'])
        if onfirst.size:
            assert np.all(onlog['f_applied'][onfirst[0]:]==F_MIN)
        if 'cooling' in case:
            out['traces']['safe_'+case]=log_dict(onlog,('Td','f_applied','alarm','T_meas'))
        for status,ll in [('off',log),('on',onlog)]:
            mask=ll['t']>=onset;ids=np.flatnonzero(ll['alarm'])
            out['protection'].append({'case':case,'safe':status,'seed':400,
               'delay':float(ll['t'][ids[0]]-onset) if ids.size else None,
               'peak_post_fault':float(np.max(ll['Td'][mask])),
               'final_mean_td':float(np.mean(ll['Td'][ll['t']>=ll['t'][-1]-20])),
               'mean_f_post':float(np.mean(ll['f_applied'][mask]))})
    print('Representative fault traces and safe-mode cases complete',flush=True)
    verify_reference(out)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=pathlib.Path, default=OUTPUT)
    args = parser.parse_args()
    out = run_experiments()
    save_data(args.output, out)
    print("Passed:", out["checks"], "Data:", args.output, flush=True)


if __name__ == "__main__":
    main()
