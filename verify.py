from copy import deepcopy
from pathlib import Path
import json
from sla_clock import evaluate

data=json.loads(Path(__file__).with_name("样例数据.json").read_text(encoding="utf-8"))
result=evaluate(data)
assert [(r["elapsed_minutes"],r["breached"]) for r in result]==[(210.0,True),(30.0,False),(150.0,True)]
assert result[1]["remaining_minutes"]==90 and result[0]["state"]=="closed"
resumed=deepcopy(data["tickets"][0])
resumed["events"]=[["2026-11-27T17:30","opened"]]
resumed["as_of"]="2026-12-01T09:30"
assert evaluate({"calendar":data["calendar"],"tickets":[resumed]})[0]["elapsed_minutes"]==60
wrong=deepcopy(data)
wrong["tickets"][0]["events"].reverse()
try:
    evaluate(wrong)
except ValueError:
    pass
else:
    raise AssertionError("Invalid event sequence was accepted")
print("PASS: three timing outcomes; weekend, holiday, lunch and customer pause; invalid sequence rejected")
