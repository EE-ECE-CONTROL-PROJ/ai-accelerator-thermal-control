"""Extend the report's severe cooling case to 2000 s.

Run after run_experiments (or use finalize.py --rebuild).
"""
import argparse
import pathlib
import numpy as np
from report_reproduction.run_experiments import (
    OUTPUT, setups, s1_cold_start, Observer, NoiseStepSensor,
    AdaptiveMeanDetector, run_simulation, log_dict, load_data, save_data,
    verify_reference,
)

def extend(data):
    out = data
    out['long_protection']=[]
    for safe in [False,True]:
        sc=s1_cold_start();sc.t_end=2000.;sc.rha=lambda t:.5 if t<600 else 2.2
        ctrl,obs=setups()['PI']
        log=run_simulation(ctrl,sc,sensor=NoiseStepSensor(),observer=Observer(),detector=AdaptiveMeanDetector(),safe_mode=safe,seed=400)
        idx=np.flatnonzero(log['alarm'])
        d=log_dict(log,('Td','Th','f_applied','P','alarm'),step=5)
        out['traces']['severe_long_'+str(safe)]=d
        post=log['t']>=600
        final=log['t']>=1900
        out['long_protection'].append({'safe':safe,'alarm_delay':float(log['t'][idx[0]]-600) if idx.size else None,
            'peak_post':float(log['Td'][post].max()),'final_td':float(np.mean(log['Td'][final])),
            'final_f':float(np.mean(log['f_applied'][final]))})
    verify_reference(out, include_long=True)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=pathlib.Path, default=OUTPUT)
    args = parser.parse_args()
    out = extend(load_data(args.data))
    save_data(args.data, out)
    print(out["long_protection"], flush=True)


if __name__ == "__main__":
    main()
