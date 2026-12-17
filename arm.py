"""Computed signals from the fixed wearable. Planar tilt assumes gravity dominates."""
import math
from statistics import mean
from html import escape

FINGERS=("thumb","index","middle","ring","little")
DERIVED=("shoulder","rotation","wrist","fist")
PRESETS={
    "elbow":("Elbow flexion",70),
    "shoulder":("Upper-arm raise",55),
    "rotation":("Forearm rotation",60),
    "wrist":("Wrist flexion",45),
    "fist":("Five-finger closing",65),
    "palm":("Palm pressure",.8),
    **{p:(p.title()+" flexion",50) for p in FINGERS}
}

def choices():
    return "".join(f'<option value="{key}" data-target="{target}">{escape(title)}</option>' for key,(title,target) in PRESETS.items())

def movement(primary,amplitude,shape,rate,compensation):
    """Rotate the linked segments together, adding local joint motion."""
    fingers={k:0. for k in FINGERS}
    if primary=="fist":
        fingers={k:amplitude*shape for k in FINGERS}
    if primary=="palm":
        fingers={k:42*shape for k in FINGERS}
    values={**fingers,"elbow":0.,"palm":amplitude*shape if primary=="palm" else .1*shape}
    chest=compensation*26
    arm=chest+(amplitude if primary=="shoulder" else 0)
    for pos in ("chest","upper_arm","forearm","hand"):
        pitch=chest if pos=="chest" else arm
        if primary=="wrist" and pos=="hand":pitch+=amplitude
        roll=amplitude if primary=="rotation" and pos in ("hand","forearm") else 0.
        a,b=math.radians(pitch*shape),math.radians(roll*shape)
        signals=(9.81*math.sin(a),9.81*math.cos(a)*math.sin(b),9.81*math.cos(a)*math.cos(b),roll*rate,pitch*rate,0.)
        for axis,value in zip(("acc_x","acc_y","acc_z","gyro_x","gyro_y","gyro_z"),signals):
            values[pos+"_"+axis]=value
    return values

def derived(samples,primary):
    def read(k):
        v=samples[k].calibrated
        if v is None:raise ValueError("Missing sensor")
        return v
    def tilt(pos,axis="x"):
        return math.degrees(math.atan2(read(pos+"_acc_"+axis),read(pos+"_acc_z")))
    try:
        if primary=="fist":return mean(read(k) for k in FINGERS)
        if primary=="wrist":return tilt("hand")-tilt("forearm")
        if primary=="rotation":return tilt("forearm","y")-tilt("upper_arm","y")
        if primary=="shoulder":return tilt("upper_arm")-tilt("chest")
    except ValueError:return None
