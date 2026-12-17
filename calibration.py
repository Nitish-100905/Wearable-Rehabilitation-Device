"""Affine calibration for channels with known reference readings."""
import math

def calibrate(raw,raw_low,raw_high,known_low,known_high):
    if not all(math.isfinite(x) for x in (raw,raw_low,raw_high,known_low,known_high)) or raw_low==raw_high:
        raise ValueError("Finite readings and distinct calibration anchors required")
    return known_low+(raw-raw_low)*(known_high-known_low)/(raw_high-raw_low)
