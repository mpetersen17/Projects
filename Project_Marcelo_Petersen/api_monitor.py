#name: Marcelo Petersen Chavez
import os
import time
from datetime import datetime

import requests

URL = "http://127.0.0.1:8000/health"
SAMPLES = 10
TIMEOUT = 3
INTERVAL = 1
REPORT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "api_monitor_report.txt")

report = []


def out(text=""):
    print(text)
    report.append(text)


def take_sample(number):
    stamp = datetime.now().isoformat(timespec="seconds")
    start = time.perf_counter()
    try:
        response = requests.get(URL, timeout=TIMEOUT)
        elapsed_ms = (time.perf_counter() - start) * 1000
        if response.status_code == 200 and response.json().get("status") == "up":
            out(f"{stamp}  sample {number:2d}  SUCCESS  HTTP 200  {elapsed_ms:7.2f} ms")
            return elapsed_ms
        out(f"{stamp}  sample {number:2d}  FAIL     HTTP {response.status_code}")
    except requests.exceptions.ConnectionError:
        out(f"{stamp}  sample {number:2d}  FAIL     ConnectionError (server not reachable)")
    except requests.exceptions.Timeout:
        out(f"{stamp}  sample {number:2d}  FAIL     Timeout (no answer in {TIMEOUT} s)")
    except requests.exceptions.RequestException as error:
        out(f"{stamp}  sample {number:2d}  FAIL     {error}")
    return None


def run_round(title, count):
    out(f"=== {title} ===")
    latencies = []
    for number in range(1, count + 1):
        ms = take_sample(number)
        if ms is not None:
            latencies.append(ms)
        if number < count:
            time.sleep(INTERVAL)
    out(f"Samples: {count}   Success: {len(latencies)}   Failure: {count - len(latencies)}")
    if latencies:
        average = sum(latencies) / len(latencies)
        out(f"Minimum: {min(latencies):.2f} ms   Maximum: {max(latencies):.2f} ms   "
            f"Average: {average:.2f} ms")
    else:
        out("No successful samples: the API was unreachable.")
    out()


def main():
    out(f"NovaTech API monitor report - started {datetime.now().isoformat(timespec='seconds')}")
    out(f"Target: {URL}   timeout={TIMEOUT}s   interval={INTERVAL}s")
    out()

    run_round("Test 1: server running", SAMPLES)

    input("Now stop the server (Ctrl+C in the server terminal), then press Enter here... ")
    print()
    run_round("Test 2: server stopped", 3)
    out("Explanation: with the server stopped, nothing is listening on port 8000 of 127.0.0.1,")
    out("so Windows refuses the TCP connection. requests raises a ConnectionError, and the")
    out("monitor catches it and records the sample as a failure instead of crashing.")

    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(report) + "\n")
    print(f"\nReport saved to {REPORT_FILE}")


if __name__ == "__main__":
    main()