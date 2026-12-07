# name: Marcelo Petersen Chavez 
import json
import os
from datetime import datetime

import requests

BASE = "http://127.0.0.1:8000"
TIMEOUT = 5
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "api_client_results.txt")

log_lines = []
summary = []


def log(text=""):
    print(text)
    log_lines.append(text)


def save_log():
    if summary:
        log("===== SUMMARY =====")
        for line in summary:
            log(line)
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(log_lines) + "\n")
    print(f"\nResults saved to {LOG_FILE}")


def call(method, path, body=None, title=""):
    log(f"--- {title}")
    request_line = f">>> {method} {path}"
    if body is not None:
        request_line += f"  body={json.dumps(body)}"
    log(request_line)

    try:
        response = requests.request(method, BASE + path, json=body, timeout=TIMEOUT)
    except requests.exceptions.ConnectionError:
        log("!!! Connection error: is api_server.py running on 127.0.0.1:8000?")
        log()
        return None, None
    except requests.exceptions.Timeout:
        log(f"!!! The request timed out after {TIMEOUT} seconds")
        log()
        return None, None
    except requests.exceptions.RequestException as error:
        log(f"!!! Request failed: {error}")
        log()
        return None, None

    try:
        data = response.json()
    except ValueError:
        data = response.text

    log(f"<<< HTTP {response.status_code}")
    if isinstance(data, list):
        log(f"[{len(data)} items] first item: {json.dumps(data[0]) if data else 'none'}")
    else:
        log(json.dumps(data))
    log()
    summary.append(f"{method:<7}{path:<22}HTTP {response.status_code}")
    return response.status_code, data


def main():
    log(f"NovaTech API client run: {datetime.now().isoformat(timespec='seconds')}")
    log(f"Server: {BASE}")
    log()

    status, data = call("GET", "/health", title="Step 1: Health check")
    if status is None:
        save_log()
        return

    call("GET", "/api/devices", title="Step 1: GET initial device list")

    new_device = {
        "hostname": "client-test-switch", "ip_address": "10.50.77.10",
        "device_type": "switch", "location": "Test Lab", "status": "up"
    }
    status, data = call("POST", "/api/devices", new_device, title="Step 2: POST a new test device")
    if status != 201:
        log("Could not create the test device. Stopping the workflow.")
        save_log()
        return
    new_id = data["id"]

    call("POST", "/api/devices", new_device, title="Step 2b: POST the same device again (expect 409)")

    call("PUT", f"/api/devices/{new_id}", {"status": "down"}, title="Step 3: PUT status to down")
    call("PUT", f"/api/devices/{new_id}", {"status": "broken"}, title="Step 3b: PUT invalid status (expect 400)")

    call("GET", f"/api/devices/{new_id}", title="Step 4: GET the updated device")

    call("DELETE", f"/api/devices/{new_id}", title="Step 5: DELETE the test device")

    call("GET", f"/api/devices/{new_id}", title="Step 6: GET the deleted device (expect 404)")

    save_log()


if __name__ == "__main__":
    main()