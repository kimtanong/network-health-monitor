# Network Health Monitor

[![PyPI version](https://img.shields.io/pypi/v/network-health-monitor)](https://pypi.org/project/network-health-monitor/) [![Package checks](https://github.com/kimtanong/network-health-monitor/actions/workflows/package.yml/badge.svg?branch=main)](https://github.com/kimtanong/network-health-monitor/actions/workflows/package.yml)

[![Tests](https://github.com/kimtanong/network-health-monitor/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/kimtanong/network-health-monitor/actions/workflows/tests.yml)

Lightweight, dependency-free HTTP(S) availability checks for services you operate or have permission to monitor. Designed for small self-hosted environments, with bounded sampling, explicit endpoints, standard certificate validation, no redirect following and JSON summaries.

## Install from PyPI

```sh
python -m pip install network-health-monitor
```

[Public PyPI distribution](https://pypi.org/project/network-health-monitor/) · Initial published version: 0.3.0.

## Try it in a minute

For a local-only trial, start a temporary HTTP server in a new empty directory:

```sh
mkdir -p monitor-demo
cd monitor-demo
python -m http.server 8765 --bind 127.0.0.1
```

In another terminal with the package installed:

```sh
network-health-check http://127.0.0.1:8765/ --count 1
```

Stop the server with Ctrl+C afterward. Use only endpoints you operate or have permission to monitor.

## Install from source

From a cloned repository, preferably in a virtual environment:

```sh
python -m pip install .
network-health-check https://example.com/ --count 3 --interval 5
network-health-dashboard services.json --rounds 1
```

Versioned wheels and source archives are available via [GitHub Releases](https://github.com/kimtanong/network-health-monitor/releases) after successful package checks.

## Run

Python 3.9+.

```sh
python monitor.py https://example.com/ --count 3 --interval 5
python -m unittest -v
```

Replace the example with your authorized service. Checks use HEAD; endpoints that do not support HEAD may report failures. A 2xx response indicates HTTP success, not application correctness. Redirects are reported, not followed. Latency includes connection and response headers; successful sample median excludes failures. The output excludes target URLs and response bodies. TLS certificates are verified by the standard library. Socket timeouts are not a strict end-to-end DNS deadline.

Exit 0 if every sample is healthy, 1 otherwise, 2 for invalid arguments. This is a CLI for trusted local operators, not a hosted API for untrusted URLs. It does not discover hosts, scan address ranges or measure ICMP latency.

## Multi-service local dashboard

The dashboard adds SQLite history, successful-check percentage, median successful latency, and observed failure/recovery groups. It generates an automatically refreshed static HTML file without JavaScript, a server API or dependencies.

```sh
cp examples/services.json services.json
# Edit services.json to list only endpoints you own or may monitor.
python dashboard.py services.json --rounds 10 --interval 60
```

Open dashboard.html in a browser. It refreshes while the local command runs; for an optional local-only server use a dedicated directory containing only the generated report. Do not serve the repository, database or configuration publicly. The config and output paths must be distinct. Service labels and historical status data may be sensitive; keep files private. A sample is not continuous uptime; failure groups only reflect observations within the latest 60 checks. SQLite retains up to 1,000 observations per service label; old labels persist until the operator removes their local database. No authentication, alerting or external telemetry is included. This is a trusted local operator tool, not a multi-tenant web service.

## Tutorial

[Why successful HTTP checks are not the same as uptime](docs/http-checks-versus-uptime.md) — a reproducible local exercise using synthetic observations.

## Contribute

Issues and focused pull requests welcome. Test against local fixtures, never against systems without permission. See [CONTRIBUTING.md](CONTRIBUTING.md).

Maintainer: Kim Angelo Tanong (Kim Tanong) — https://kimangelotanong.pages.dev/

[MIT License](LICENSE).
