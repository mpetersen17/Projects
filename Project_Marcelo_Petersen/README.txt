CNT 4713 - Final Project: NovaTech Network Monitoring REST API
Full name: Marcelo Petersen Chavez

ENVIRONMENT
  Python version : Python 3.14.7
  OS version     : Windows
  Install requests:  python -m pip install requests
  Database file  : network_monitor.db, a working copy of the instructor starter database
  Starter file   : CNT4713_database.db, the original database downloaded from Canvas.
                   It is not included in this ZIP; download it from Canvas to reset the database.

FILES
  api_server.py                  REST API server using http.server and sqlite3. The only program that opens the database.
  api_client.py                  Client that uses requests, without SQLite, to run the full GET/POST/PUT/DELETE workflow.
  api_monitor.py                 Availability and response-time monitor for GET /health.
  network_monitor.db             Working SQLite database.
  api_client_results.txt         Log written by api_client.py.
  api_monitor_report.txt         Report written by api_monitor.py.
  Final_REST_API_Assessment.pdf  Final report.
  evidence/                      Screenshots 01-08, one per exercise.

HOW TO START THE SERVER
  1. Open a terminal in the project folder:
       cd C:\Users\marce\Desktop\CNT4713_Final
  2. Start the server:
       python api_server.py
     It prints:  API: http://127.0.0.1:8000
  3. Optional check in a browser:  http://127.0.0.1:8000/health
  4. Stop the server with Ctrl+C.

HOW TO RUN THE CLIENT AND THE MONITOR
  Keep the server running in Terminal 1 and open a second terminal in the same folder.
  Client:
       python api_client.py
     Runs GET -> POST -> PUT -> GET -> DELETE -> GET 404, prints each status code and
     JSON response, and saves everything to api_client_results.txt.
  Monitor:
       python api_monitor.py
     Takes 10 timed samples of GET /health and prints success/failure, minimum, maximum
     and average response time in ms. When it asks, stop the server with Ctrl+C in
     Terminal 1 and press Enter to run the unavailable-server test. Results are saved to
     api_monitor_report.txt.

IMPLEMENTED ENDPOINTS
  GET    /health                           200
  GET    /api/devices                      200
  GET    /api/devices/<id>                 200 / 404, or 400 if the ID is not a number
  GET    /api/measurements                 200
  GET    /api/measurements?device_id=<id>  200, or 400 if device_id is not a number
  POST   /api/devices                      201 / 400 / 409
  PUT    /api/devices/<id>                 200 / 400 / 404
  DELETE /api/devices/<id>                 200 / 404 / 409
  GET    /api/incidents                    200
  POST   /api/incidents                    201 / 400 / 404
  All responses are JSON. Errors look like {"error": "Device not found"}.
  All user-supplied values are passed to SQLite with ? placeholders.

HOW TO RESET THE DATABASE
  1. Stop the server with Ctrl+C.
  2. Download CNT4713_database.db from Canvas into the project folder.
  3. Copy it over the working copy:
       copy CNT4713_database.db network_monitor.db
     Answer Y if asked to overwrite.
  4. Start the server again. The database is back to 20 devices, 100 measurements
     and 15 incidents.

KNOWN LIMITATIONS
  - No authentication: any program that can reach the server can read or change data.
  - HTTPServer is single-threaded, so it handles one request at a time.
  - PUT only updates a device's status; there is no endpoint to resolve incidents.
  - IP addresses are not checked for a valid format, only that they are non-empty and unique.
  - Plain HTTP, not HTTPS, so traffic is not encrypted.
  - The server listens only on 127.0.0.1, localhost, and must not be exposed to the Internet.

CITATIONS
  See section 8 of Final_REST_API_Assessment.pdf.
