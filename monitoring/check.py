import json
import time
import urllib.request

def get(port, endpoint):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{endpoint}", timeout=4) as r:
        return json.load(r)

for _ in range(45):
    try:
        targets = get(9090, "/api/v1/targets")["data"]["activeTargets"]
        jobs = {t["labels"]["job"] for t in targets if t["health"] == "up"}
        panels = get(3000, "/api/dashboards/uid/auction8")["dashboard"]["panels"]
        data = get(3000, "/api/datasources/proxy/uid/prom/api/v1/query?query=auction_ready")
        values = data["data"]["result"]
        if jobs >= {"api","debian"} and len(panels)==12 and values and values[0]["value"][1]=="1":
            print("Grafana: 12 panels; Prometheus: api + debian UP; auction_ready=1")
            break
        issue = f"targets={jobs}, panels={len(panels)}, ready={values}"
    except (OSError,ValueError,KeyError) as e:
        issue = str(e)
    time.sleep(3)
else:
    raise SystemExit("Monitoring check failed: "+issue)
