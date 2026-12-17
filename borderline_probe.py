"""Probe the frozen model near prescription cutoffs. No training or database writes."""
import csv,itertools
from pathlib import Path
from acquisition import simulate
from review import assess,prescription

def main():
    rx=prescription()
    rows=[]
    for amp,speed,seed in itertools.product((80,83,85,90,95),(110,120,125,130,150),(6061,6062,6063)):
        r=assess(list(simulate(target=70*amp/100,tempo=2*100/speed,seed=seed)),rx)
        m=r["metrics"]
        rows.append(dict(amplitude_pct=amp,speed_pct=speed,seed=seed,span=m[0]["measured"],active_duration=m[1]["measured"],short_rule=m[0]["status"]=="outside",fast_rule=m[1]["status"]=="outside",cnn_short=r["probabilities"]["short"],cnn_fast=r["probabilities"]["fast"],dtw=r["distance"]))
    with Path(__file__).with_name("borderline_results.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
    print("Sessions",len(rows),"disagreements",*[sum(row[key+"_rule"]!=(row["cnn_"+key]>=.5) for row in rows) for key in ("short","fast")],"DTW flags",sum(row["dtw"]>.4 for row in rows))
    for row in rows:
        if row["amplitude_pct"]==85 and row["speed_pct"]==120:print(row)
if __name__=="__main__":main()
