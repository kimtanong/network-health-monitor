"""Bounded HTTP availability checks for explicitly configured services."""
import argparse
import json
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.error import HTTPError, URLError


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def check(url, timeout=5.0):
    parts = urlsplit(url)
    if (parts.scheme not in ('http', 'https') or not parts.hostname
            or parts.username is not None or parts.password is not None
            or parts.query or parts.fragment):
        raise ValueError('Use an HTTP(S) URL without credentials, query or fragment.')
    if not 0 < timeout <= 60:
        raise ValueError('Timeout must be between 0 and 60 seconds.')
    start = time.monotonic()
    status = None
    error = None
    try:
        with build_opener(NoRedirect()).open(
                Request(url, method='HEAD', headers={'User-Agent':'network-health-monitor/0.1'}),
                timeout=timeout) as response:
            status = response.status
    except HTTPError as exc:
        status = exc.code
        exc.close()
    except (URLError, OSError):
        error = 'connection_error'
    return {
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'status': status,
        'healthy': status is not None and 200 <= status < 300,
        'latency_ms': round((time.monotonic()-start)*1000, 1),
        'error': error,
    }


def summarize(samples):
    if not samples:
        return {'checks': 0, 'success_rate': None, 'median_success_ms': None}
    good = sorted(s['latency_ms'] for s in samples if s['healthy'])
    n = len(good)
    median = (good[(n-1)//2]+good[n//2])/2 if n else None
    return {'checks': len(samples), 'success_rate': n/len(samples),
            'median_success_ms': round(median, 1) if median is not None else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url')
    parser.add_argument('--count', type=int, default=3)
    parser.add_argument('--interval', type=float, default=5)
    parser.add_argument('--timeout', type=float, default=5)
    args = parser.parse_args()
    if not 1 <= args.count <= 100 or not 1 <= args.interval <= 3600:
        parser.error('count must be 1..100 and interval 1..3600 seconds')
    samples = []
    try:
        for i in range(args.count):
            samples.append(check(args.url, args.timeout))
            if i+1 < args.count:
                time.sleep(args.interval)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps({'samples': samples, 'summary': summarize(samples)}, indent=2))
    return 0 if all(s['healthy'] for s in samples) else 1


if __name__ == '__main__':
    raise SystemExit(main())
