"""Count active ticket time inside a configured local support calendar."""
import argparse
from datetime import date,datetime,time,timedelta
import json
from pathlib import Path

STATES={"opened","waiting_customer","resumed","closed"}

def support_seconds(start,end,windows,holidays):
    total=0
    day=start.date()
    while day<=end.date():
        if day.weekday()<5 and day not in holidays:
            for opens,closes in windows:
                low=max(start,datetime.combine(day,opens))
                high=min(end,datetime.combine(day,closes))
                total+=max(0,(high-low).total_seconds())
        day+=timedelta(days=1)
    return total

def measure(config,ticket):
    windows=sorted((time.fromisoformat(start),time.fromisoformat(end))
                   for start,end in config["windows"])
    if not windows or any(start>=end for start,end in windows) or any(
        previous[1]>current[0] for previous,current in zip(windows,windows[1:])
    ):
        raise ValueError("Support windows must be non-overlapping within one day")
    holidays={date.fromisoformat(day) for day in config["holidays"]}
    duration_limit=ticket["target_minutes"]
    if type(duration_limit) is not int or duration_limit<1:
        raise ValueError("Target must be a positive integer")
    prior=None
    seconds=0
    mode=None
    transitions={None:{"opened"},"opened":{"waiting_customer","closed"},
                 "resumed":{"waiting_customer","closed"},"waiting_customer":{"resumed","closed"},"closed":set()}
    for moment,event in ticket["events"]:
        current=datetime.fromisoformat(moment)
        if current.tzinfo is not None or (prior is not None and current<=prior):
            raise ValueError("Use increasing local timestamps")
        if event not in STATES or event not in transitions[mode]:
            raise ValueError("Invalid ticket state transition")
        if mode in {"opened","resumed"}:
            seconds+=support_seconds(prior,current,windows,holidays)
        prior,mode=current,event
    as_of=datetime.fromisoformat(ticket["as_of"])
    if prior is None or as_of.tzinfo is not None or as_of<prior:
        raise ValueError("Evaluation time must follow at least one event")
    if mode in {"opened","resumed"}:
        seconds+=support_seconds(prior,as_of,windows,holidays)
    budget=duration_limit*60
    return {"ticket":ticket["id"],"elapsed_minutes":round(seconds/60,2),
            "remaining_minutes":round(max(0,budget-seconds)/60,2),
            "breached":seconds>budget,"state":mode}

def evaluate(data):
    return [measure(data["calendar"],ticket) for ticket in data["tickets"]]

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample",nargs="?",type=Path,default=Path(__file__).with_name("样例数据.json"))
    print(json.dumps(evaluate(json.loads(parser.parse_args().sample.read_text(encoding="utf-8"))),
                     ensure_ascii=False,indent=2))
