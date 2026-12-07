#name: Marcelo Petersen Chavez
import json
import os
import sqlite3
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "network_monitor.db")
VALID_STATUSES = ("up", "down", "maintenance")
VALID_SEVERITIES = ("low", "medium", "high", "critical")
DEVICE_FIELDS = ("hostname", "ip_address", "device_type", "location", "status")

class APIHandler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return None
        if not isinstance(data, dict):
            return None
        return data

    def do_GET(self):
        url = urlparse(self.path)
        path = url.path
        query = parse_qs(url.query)

        if path == "/health":
            self.send_json({"service": "NovaTech API", "status": "up"})

        elif path == "/api/devices":
            with sqlite3.connect(DB_FILE) as conn:
                conn.row_factory = sqlite3.Row
                rows = conn.execute("SELECT * FROM devices ORDER BY id").fetchall()
                self.send_json([dict(row) for row in rows])

        elif path.startswith("/api/devices/"):
            id_text = path.split("/")[-1]
            if not id_text.isdigit():
                self.send_json({"error": "Device ID must be a number"}, 400)
                return
            device_id = int(id_text)
            with sqlite3.connect(DB_FILE) as conn:
                conn.row_factory = sqlite3.Row
                row = conn.execute("SELECT * FROM devices WHERE id = ?",
                                   (device_id,)).fetchone()
            if row is None:
                self.send_json({"error": "Device not found"}, 404)
            else:
                self.send_json(dict(row))

        elif path == "/api/measurements":
            with sqlite3.connect(DB_FILE) as conn:
                conn.row_factory = sqlite3.Row
                if "device_id" in query:
                    id_text = query["device_id"][0]
                    if not id_text.isdigit():
                        self.send_json({"error": "device_id must be a number"}, 400)
                        return
                    rows = conn.execute(
                        "SELECT * FROM measurements WHERE device_id = ? ORDER BY id",
                        (int(id_text),)).fetchall()
                else:
                    rows = conn.execute("SELECT * FROM measurements ORDER BY id").fetchall()
            self.send_json([dict(row) for row in rows])

        elif path == "/api/incidents":
            with sqlite3.connect(DB_FILE) as conn:
                conn.row_factory = sqlite3.Row
                rows = conn.execute("SELECT * FROM incidents ORDER BY id").fetchall()
            self.send_json([dict(row) for row in rows])

        else:
            self.send_json({"error": "Not found"}, 404)

    def do_POST(self):
        path = urlparse(self.path).path

        if path == "/api/devices":
            data = self.read_json_body()
            if data is None:
                self.send_json({"error": "Request body must be a JSON object"}, 400)
                return

            missing = [field for field in DEVICE_FIELDS
                       if not isinstance(data.get(field), str) or data.get(field).strip() == ""]
            if missing:
                self.send_json({"error": "Missing required fields", "fields": missing}, 400)
                return

            if data["status"] not in VALID_STATUSES:
                self.send_json({"error": "Invalid status; use up, down, or maintenance"}, 400)
                return

            try:
                with sqlite3.connect(DB_FILE) as conn:
                    cursor = conn.execute(
                        "INSERT INTO devices (hostname, ip_address, device_type, location, status) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (data["hostname"], data["ip_address"], data["device_type"],
                         data["location"], data["status"]))
                    new_id = cursor.lastrowid
            except sqlite3.IntegrityError:
                self.send_json({"error": "A device with this hostname or IP address already exists"}, 409)
                return

            self.send_json({"message": "Device created", "id": new_id}, 201)

        elif path == "/api/incidents":
            data = self.read_json_body()
            if data is None:
                self.send_json({"error": "Request body must be a JSON object"}, 400)
                return

            device_id = data.get("device_id")
            severity = data.get("severity")
            description = data.get("description")

            if not isinstance(device_id, int) or isinstance(device_id, bool):
                self.send_json({"error": "device_id is required and must be a number"}, 400)
                return
            if severity not in VALID_SEVERITIES:
                self.send_json({"error": "Invalid severity; use low, medium, high, or critical"}, 400)
                return
            if not isinstance(description, str) or description.strip() == "":
                self.send_json({"error": "description is required"}, 400)
                return

            opened_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

            with sqlite3.connect(DB_FILE) as conn:
                conn.row_factory = sqlite3.Row
                device = conn.execute("SELECT id FROM devices WHERE id = ?",
                                      (device_id,)).fetchone()
                if device is None:
                    self.send_json({"error": "Device not found"}, 404)
                    return
                cursor = conn.execute(
                    "INSERT INTO incidents (device_id, severity, description, resolved, opened_at) "
                    "VALUES (?, ?, ?, 0, ?)",
                    (device_id, severity, description, opened_at))
                row = conn.execute("SELECT * FROM incidents WHERE id = ?",
                                   (cursor.lastrowid,)).fetchone()

            self.send_json({"message": "Incident recorded", "incident": dict(row)}, 201)

        else:
            self.send_json({"error": "Not found"}, 404)

    def do_PUT(self):
        path = urlparse(self.path).path

        if path.startswith("/api/devices/"):
            id_text = path.split("/")[-1]
            if not id_text.isdigit():
                self.send_json({"error": "Device ID must be a number"}, 400)
                return
            device_id = int(id_text)

            data = self.read_json_body()
            if data is None:
                self.send_json({"error": "Request body must be a JSON object"}, 400)
                return
            status = data.get("status")
            if status not in VALID_STATUSES:
                self.send_json({"error": "Invalid status; use up, down, or maintenance"}, 400)
                return

            with sqlite3.connect(DB_FILE) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute("UPDATE devices SET status = ? WHERE id = ?",
                                      (status, device_id))
                if cursor.rowcount == 0:
                    self.send_json({"error": "Device not found"}, 404)
                    return
                row = conn.execute("SELECT * FROM devices WHERE id = ?",
                                   (device_id,)).fetchone()
            self.send_json(dict(row))

        else:
            self.send_json({"error": "Not found"}, 404)

    def do_DELETE(self):
        path = urlparse(self.path).path

        if path.startswith("/api/devices/"):
            id_text = path.split("/")[-1]
            if not id_text.isdigit():
                self.send_json({"error": "Device ID must be a number"}, 400)
                return
            device_id = int(id_text)

            with sqlite3.connect(DB_FILE) as conn:
                device = conn.execute("SELECT id FROM devices WHERE id = ?",
                                      (device_id,)).fetchone()
                if device is None:
                    self.send_json({"error": "Device not found"}, 404)
                    return

                measurement_count = conn.execute(
                    "SELECT COUNT(*) FROM measurements WHERE device_id = ?",
                    (device_id,)).fetchone()[0]
                incident_count = conn.execute(
                    "SELECT COUNT(*) FROM incidents WHERE device_id = ?",
                    (device_id,)).fetchone()[0]
                if measurement_count > 0 or incident_count > 0:
                    self.send_json({
                        "error": "Device has related records and cannot be deleted",
                        "measurements": measurement_count,
                        "incidents": incident_count}, 409)
                    return

                conn.execute("DELETE FROM devices WHERE id = ?", (device_id,))

            self.send_json({"message": "Device deleted", "id": device_id})

        else:
            self.send_json({"error": "Not found"}, 404)


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8000), APIHandler)
    print("API: http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()