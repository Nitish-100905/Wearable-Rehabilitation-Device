def describe_set(rx,report,metrics,history,current):
    key="reach" if rx.get("coordinated") else rx["primary"]
    label={"shoulder":"arm raise","elbow":"elbow bend","rotation":"forearm turn","wrist":"wrist bend","palm":"palm pressure","fist":"hand closing","reach":"elbow bend during the reach"}.get(key,key+" bend")
    m=metrics["range"]
    direction="short" if m["difference"]<0 else "far"
    if m["status"]=="met":
        movement=f"Your {label} matched the goal."
    elif key=="palm":
        movement="You pressed too lightly." if direction=="short" else "You pressed harder than planned."
    elif key=="shoulder":
        movement="You stopped before reaching the planned height." if direction=="short" else "You lifted your arm higher than planned."
    else:
        movement=f"Your {label} stopped short." if direction=="short" else f"Your {label} went farther than planned."
    pace=metrics["tempo"]
    rhythm="Your pace matched the plan." if pace["status"]=="met" else "You moved too quickly. Take a little more time on the next repetition." if pace["difference"]<0 else "You moved more slowly than planned. Follow the rhythm of the exercise."
    summary=("You completed the set. " if metrics["count"]["status"]=="met" else "You completed part of the set. ")+movement+" "+rhythm
    if key=="reach" and len(report["reach"]["rows"])==8 and all(x["rule"]=="Within range" for x in report["reach"]["rows"]):
        summary="Your shoulder, elbow, wrist and fingers all moved through the planned range. "+rhythm
    if current is None:motion="Chest readings were unavailable."
    elif (report.get("reach",{}).get("chest") if key=="reach" else current>5):
        motion="Your chest moved along with your arm. Watch the chest sensor in the replay and try keeping your upper body steady."
    elif history and history[0]["chest"] is not None and current+1<history[0]["chest"]:
        motion="Your chest stayed steadier than in your previous set."
    else:motion="Your chest stayed fairly still through the set."
    comparisons=[]
    for h in reversed(history):
        improvement=abs(h["span"]-m["target"])-abs(m["difference"])
        change="closer to the goal" if improvement>.03*m["target"] else "farther from the goal" if improvement<-.03*m["target"] else "about as close to the goal"
        comparisons.append(f'Compared with Session {h["id"]}, your {label} was {change}.')
    return summary,motion," ".join(comparisons) or "This is your first set on this plan. It gives you a starting point for next time."
