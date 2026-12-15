# Network Health Monitor

[![Tests](https://github.com/kimtanong/network-health-monitor/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/kimtanong/network-health-monitor/actions/workflows/tests.yml)

Lightweight, dependency-free HTTP(S) availability checks for services you operate or have permission to monitor. Designed for small self-hosted environments, with bounded sampling, explicit endpoints, standard certificate validation, no redirect following and JSON summaries.

## Run

Python 3.9+.

```sh
python monitor.py https://example.com/ --count 3 --interval 5
python -m unittest -v
```

Replace the example with your authorized service. Checks use HEAD; endpoints that do not support HEAD may report failures. A 2xx response indicates HTTP success, not application correctness. Redirects are reported, not followed. Latency includes connection and response headers; successful sample median excludes failures. The output excludes target URLs and response bodies. TLS certificates are verified by the standard library. Socket timeouts are not a strict end-to-end DNS deadline.

Exit 0 if every sample is healthy, 1 otherwise, 2 for invalid arguments. This is a CLI for trusted local operators, not a hosted API for untrusted URLs. It does not discover hosts, scan address ranges or measure ICMP latency.

## Contribute

Issues and focused pull requests welcome. Test against local fixtures, never against systems without permission. See [CONTRIBUTING.md](CONTRIBUTING.md).

Maintainer: Kim Angelo Tanong (Kim Tanong) — https://kimangelotanong.pages.dev/

[MIT License](LICENSE).
