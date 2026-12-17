"""Canonical synchronized frames. Simulator values are engineering fixtures."""
import math
import arm
import random
from dataclasses import dataclass
from calibration import calibrate

POSITIONS = ("hand", "forearm", "upper_arm", "chest")
FLEX = ("thumb", "index", "middle", "ring", "little", "elbow")
CHANNELS = {p: ("flex", p, "deg") for p in FLEX}
CHANNELS["palm"] = ("fsr", "palm", "relative")
for position in POSITIONS:
    for sensor, unit in (("acc", "m/s2"), ("gyro", "deg/s")):
        for axis in "xyz":
            CHANNELS[f"{position}_{sensor}_{axis}"] = ("imu", position, unit)

LABELS = ("correct", "weak", "fast", "slow", "incorrect", "compensatory")

@dataclass(frozen=True)
class Reading:
    raw: float | None
    calibrated: float | None
    status: str

@dataclass(frozen=True)
class Frame:
    time: float
    samples: dict
    source: str
    calibration: str

def simulate(primary="elbow", target=70., reps=4, tempo=2., hz=25, scenario="correct",
             seed=1, noise=.003, missing=0., invalid=0., drift=0., compensation=0.):
    if (primary not in arm.PRESETS and primary!="reach") or scenario not in LABELS:
        raise ValueError("Unknown primary sensor or scenario")
    if min(target, reps, tempo, hz) <= 0 or noise < 0 or min(missing, invalid)<0 or missing+invalid>1:
        raise ValueError("Invalid simulation parameters")
    rng = random.Random(seed)
    period = tempo * {"fast":.60, "slow":1.6}.get(scenario, 1.)
    amplitude = target * (.52 if scenario == "weak" else 1.)
    for i in range(math.ceil((reps*period+.2)*hz)+1):
        t = i/hz
        phase = 2*math.pi*min(t, reps*period)/period
        shape = (1-math.cos(phase))/2
        rate = math.pi/period*math.sin(phase)
        if scenario == "incorrect":
            rate *= 3*shape**2
            shape = shape**3
        values = {p: amplitude*shape*(1 if p==primary else .03) for p in FLEX}
        values["palm"] = shape*(target if primary=="palm" else .06)
        for pos, gain in zip(POSITIONS,(1,.92,.08,.02)):
            if primary!="elbow": gain *= .14
            if scenario=="compensatory" and pos in ("upper_arm","chest"): gain += .48
            if pos in ("upper_arm","chest"): gain += .48*compensation
            angle = math.radians(65*shape*gain)
            for suffix,value in zip(("acc_x","acc_y","acc_z","gyro_x","gyro_y","gyro_z"),
                                    (9.81*math.sin(angle),0,9.81*math.cos(angle),0,65*rate*gain,0)):
                values[f"{pos}_{suffix}"] = value
        if primary in arm.DERIVED or primary=="palm":
            values=arm.movement(primary,amplitude,shape,rate,compensation+int(scenario=="compensatory"))
        if primary=="reach":
            gain=amplitude/48
            trunk=26*min(1,compensation+int(scenario=="compensatory"))
            values={"elbow":amplitude*shape,"palm":.7*shape**2,**{k:65*gain*shape for k in arm.FINGERS}}
            for pos,excursion in zip(POSITIONS,(108,84,36,0)):
                span=trunk+gain*excursion
                theta=math.radians(span*shape)
                for suffix,v in zip(("acc_x","acc_y","acc_z","gyro_x","gyro_y","gyro_z"),(9.81*math.sin(theta),0,9.81*math.cos(theta),0,span*rate,0)):
                    values[pos+"_"+suffix]=v
        samples = {}
        for channel, value in values.items():
            unit = CHANNELS[channel][2]
            scale = {"deg":10,"relative":2000,"m/s2":100,"deg/s":5}[unit]
            raw = 400 + scale*(value + (rng.gauss(0,noise)+drift*t)*max(1,abs(value)))
            fault = rng.random()
            if fault < missing: samples[channel] = Reading(None,None,"missing")
            elif fault < missing+invalid: samples[channel] = Reading(1e9,None,"invalid")
            else: samples[channel] = Reading(raw,calibrate(raw,400,400+scale,0,1),"valid")
        if primary in arm.DERIVED:
            estimate=arm.derived(samples,primary)
            samples[primary]=Reading(None,estimate,"derived" if estimate is not None else "missing")
        if primary=="reach":
            for name in ("shoulder","wrist"):
                v=arm.derived(samples,name)
                if v is not None:v=(v+180)%360-180
                samples[name]=Reading(None,v,"derived" if v is not None else "missing")
        yield Frame(t,samples,"simulation","simulation-linear-v1")

def esp32_frames(packets, decoder):
    """Decoder supplied by firmware integrator after protocol confirmation."""
    last = -math.inf
    for packet in packets:
        frame = decoder(packet)
        if frame.source!="hardware" or set(frame.samples)!=set(CHANNELS) or not math.isfinite(frame.time) or frame.time<=last:
            raise ValueError("Invalid hardware frame")
        last = frame.time
        yield frame
