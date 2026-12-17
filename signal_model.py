"""Conv1D inputs: calibrated streams, sample times and prescribed settings only."""
from pathlib import Path
import numpy as np
from learning import window,patches
from multilabel import LABELS,forward
from acquisition import CHANNELS
MODEL=Path(__file__).with_name("signal_cnn.npz")
def inputs(fs,rx):
    data=window(fs)
    selected=data[:,list(CHANNELS).index(rx["primary"])]/rx["target"]
    elapsed=np.linspace(0,fs[-1].time-fs[0].time,len(data))/rx["tempo"]
    return np.column_stack([data,selected,elapsed,np.full(len(data),rx["range_tol"]),np.full(len(data),rx["tempo_tol"])])
def predict_signal(fs,rx):
    with np.load(MODEL,allow_pickle=False) as m:
        if list(m["channels"])!=list(CHANNELS) or list(m["labels"])!=list(LABELS):raise ValueError("Unexpected signal model schema")
        p=patches(((inputs(fs,rx)-m["mu"])/m["sd"])[None])
        score=forward(p,*[m[k] for k in ("k","b","w","h")])[0][0]
        return dict(zip(LABELS,map(float,score)))
