# Why successful HTTP checks are not the same as uptime

Technical tutorial · Network Health Monitor · December 2026

A small team running a web service can benefit from a simple, inspectable monitoring tool. But a green dashboard is useful only when the metric behind it is defined. A successful HTTP HEAD request tells us that an endpoint returned a 2xx response at one observation, not that every feature worked or that the service was available continuously.

This tutorial uses the open-source [Network Health Monitor](https://github.com/kimtanong/network-health-monitor), maintained by Kim Angelo Tanong (Kim Tanong), to explore that difference with a local synthetic example.

## 1. Start a test service

Clone the repository and enter it. Python 3.9 or later is required; the monitor has no third-party runtime dependencies. Use two terminals. In the first terminal, create a directory containing only a disposable test file, and bind the test server to loopback:

```sh
mkdir -p demo-content
printf 'local test\n' > demo-content/index.html
python -m http.server 8765 --bind 127.0.0.1 --directory demo-content
```

In the second terminal, make three bounded observations:

```sh
python monitor.py http://127.0.0.1:8765/ --count 3 --interval 5
```

A successful response is represented by a healthy flag, an HTTP status, and elapsed milliseconds. The timing includes connection and response headers; it is not ICMP round-trip time or application processing time. A HEAD-incompatible endpoint may fail even when ordinary GET requests work.

## 2. Add a bounded history

Create a file named demo-services.json:

```json
[
  {"name": "Local demo", "url": "http://127.0.0.1:8765/"}
]
```

Run the dashboard in the second terminal:

```sh
python dashboard.py demo-services.json --db demo-health.sqlite3 --output demo-dashboard.html --rounds 6 --interval 10
```

Open demo-dashboard.html after the first observation. Stop the test server for a few sampling intervals, then restart it using the same command. If the observations capture the interruption, the report will show failed-check groups and a subsequent recovery observation. This is a proposed reproducible exercise, not a reported production incident.

## 3. Interpret the numbers correctly

Suppose six observations are successful, successful, failed, failed, successful, successful. The observed successful-check percentage is 4/6, or 66.7%. It does not measure continuous availability: an outage could start or end between observations. Conversely, an entire short incident could occur between two successful checks.

The dashboard reports median latency among successful observations. It excludes failed observations, so read it alongside the success percentage. A low successful median with frequent failures is not a healthy service.

The implementation groups adjacent failed observations and records the next successful observation as recovery. It does not infer a precise incident duration. It keeps up to 1,000 observations per service label and displays the latest 60 by default.

## 4. Keep local diagnostics local

Use only endpoints you operate or have permission to monitor. Avoid exposing the configuration file, database or generated report publicly. The tool does not include authentication or a multi-tenant access-control layer. Labels and timestamps may themselves disclose operational information.

For applications with critical workflows, design additional authorized checks that exercise the relevant functionality. This monitor is a small local diagnostic aid, not a substitute for end-to-end testing or a production monitoring platform.

## 5. Reproduce the checks

```sh
python -m unittest -v
```

The repository includes local HTTP fixtures, retention tests, incident grouping tests and HTML escaping checks. The release page contains versioned source archives. Community feedback should use fictional service labels and local test fixtures, not real internal endpoints.

- Source and documentation: https://github.com/kimtanong/network-health-monitor
- Issue tracker: https://github.com/kimtanong/network-health-monitor/issues
- License: MIT
