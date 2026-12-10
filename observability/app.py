"""The application all five examples use. One file, no framework magic.

It exposes the four things lab 6 asks for and nothing it does not:

  /            some work to measure, with a configurable error rate
  /metrics     Prometheus text: a counter by status, an error counter, a histogram
  /health      liveness
  /ready       a hash of the configuration this copy was started with

The metric names are deliberately boring. What matters is the TYPE of each one,
which is the thing you cannot change later without breaking every query written
against it.
"""
import hashlib
import json
import os
import random
import sys
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock

ENV = os.environ.get("APP_ENV", "dev")
# Read, hashed into /ready, and never connected to. The point here is that two
# environments pointed at two different databases are observably two different
# environments; talking to it is lab 5's job, not this example's.
DATABASE_URL = os.environ.get("DATABASE_URL", "")
ERROR_RATE = float(os.environ.get("ERROR_RATE", "0.05"))
SLOW_RATE = float(os.environ.get("SLOW_RATE", "0.1"))
PORT = int(os.environ.get("PORT", "8000"))

# Buckets chosen for THIS application, not the library defaults. The defaults
# run .005 .01 .025 .05 .075 .1 .25 .5 .75 1 2.5 5 7.5 10, which spends eleven
# of its fourteen boundaries on latencies this service never has and leaves a
# single boundary between 100ms and 250ms, where all the interesting answers
# are. A bucket boundary you do not have is an answer you cannot give: p95 is
# interpolated WITHIN a bucket, so the width of the bucket it lands in is the
# width of your error bar.
BUCKETS = [0.005, 0.01, 0.025, 0.05, 0.1, 0.2, 0.5, 1.0]

LOCK = Lock()
LAST = [0.0]         # the most recent request's duration, for example 5
COUNT = {}           # status -> n
ERRORS = 0
BUCKET_HITS = [0] * (len(BUCKETS) + 1)
SUM = 0.0
# The mistake, present but off by default. Turn it on in 4-cardinality.
BAD_LABEL = os.environ.get("BAD_CARDINALITY") == "1"
BAD = {}             # request_id -> 1


def log(level, msg, **kw):
    """One JSON object per line, on stdout, with the request id in every one.

    Not a formatted string. A log line is data: something will parse it, and
    the thing that parses it is not a person reading a terminal.
    """
    print(json.dumps({"ts": time.time(), "level": level, "msg": msg,
                      "env": ENV, **kw}), flush=True)


def observe(seconds, status, rid):
    global SUM, ERRORS
    with LOCK:
        COUNT[status] = COUNT.get(status, 0) + 1
        SUM += seconds
        if status >= 500:
            ERRORS += 1
        # Cumulative: every bucket counts everything at or below its boundary,
        # which is what le= means and why the last one is +Inf.
        for i, b in enumerate(BUCKETS):
            if seconds <= b:
                BUCKET_HITS[i] += 1
        BUCKET_HITS[-1] += 1
        if BAD_LABEL:
            BAD[rid] = 1


def render():
    with LOCK:
        out = [
            "# HELP app_requests_total Requests served.",
            "# TYPE app_requests_total counter",
        ]
        for status, n in sorted(COUNT.items()):
            out.append(f'app_requests_total{{status="{status}"}} {n}')
        out += [
            "# HELP app_errors_total Requests that failed.",
            "# TYPE app_errors_total counter",
            f"app_errors_total {ERRORS}",
            "# HELP app_request_seconds Request latency.",
            "# TYPE app_request_seconds histogram",
        ]
        running = 0
        for i, b in enumerate(BUCKETS):
            running = BUCKET_HITS[i]
            out.append(f'app_request_seconds_bucket{{le="{b}"}} {running}')
        out.append(f'app_request_seconds_bucket{{le="+Inf"}} {BUCKET_HITS[-1]}')
        out.append(f"app_request_seconds_sum {SUM:.6f}")
        out.append(f"app_request_seconds_count {BUCKET_HITS[-1]}")

        # A gauge of the last request's duration, for 5-histogram-not-gauge to
        # compare against. It is here to be shown insufficient, not to be used.
        out += [
            "# HELP app_last_request_seconds The most recent request's duration.",
            "# TYPE app_last_request_seconds gauge",
            f"app_last_request_seconds {LAST[0]:.6f}",
        ]

        # A label the example platform must override: honor_labels is false, so
        # this arrives as exported_env and the scraper's env wins.
        out += [
            "# HELP app_claimed_env What this copy says it is.",
            "# TYPE app_claimed_env gauge",
            f'app_claimed_env{{env="whatever-i-want"}} 1',
        ]

        if BAD_LABEL:
            out += [
                "# HELP app_bad_cardinality One series per request, forever.",
                "# TYPE app_bad_cardinality counter",
            ]
            out += [f'app_bad_cardinality{{request_id="{k}"}} {v}'
                    for k, v in BAD.items()]
    return "\n".join(out) + "\n"


# Everything this copy was configured with, hashed. Two environments that
# return the same hash are the same environment wearing two names, which is the
# check lab 5 is graded on.
CFG_HASH = hashlib.sha256(
    json.dumps({"env": ENV, "error_rate": ERROR_RATE, "slow_rate": SLOW_RATE,
                "database_url": DATABASE_URL}, sort_keys=True).encode()
).hexdigest()[:12]


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def reply(self, code, body, ctype="text/plain; charset=utf-8", extra=None):
        raw = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        # The id comes from the caller when there is one, so one id spans every
        # service a request touched. Invented only when absent, and returned, so
        # the caller can quote it in a bug report.
        rid = self.headers.get("X-Request-ID") or uuid.uuid4().hex[:16]

        if self.path.startswith("/metrics"):
            return self.reply(200, render(),
                              "text/plain; version=0.0.4; charset=utf-8")
        if self.path.startswith("/health"):
            return self.reply(200, "ok\n")
        if self.path.startswith("/ready"):
            return self.reply(200, f"{CFG_HASH}\n")

        start = time.perf_counter()
        log("info", "request started", request_id=rid, path=self.path)
        time.sleep(random.uniform(0.2, 0.6) if random.random() < SLOW_RATE
                   else random.uniform(0.002, 0.05))
        status = 500 if random.random() < ERROR_RATE else 200
        took = time.perf_counter() - start
        LAST[0] = took
        observe(took, status, rid)
        log("error" if status >= 500 else "info", "request finished",
            request_id=rid, status=status, seconds=round(took, 4))
        return self.reply(status, f"{'error' if status >= 500 else 'ok'}\n",
                          extra={"X-Request-ID": rid})

    def log_message(self, *a):
        pass          # the JSON above is the log; this would double every line


if __name__ == "__main__":
    log("info", "starting", port=PORT, config_hash=CFG_HASH,
        buckets=len(BUCKETS), database=bool(DATABASE_URL))
    try:
        ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
    except KeyboardInterrupt:
        sys.exit(0)
