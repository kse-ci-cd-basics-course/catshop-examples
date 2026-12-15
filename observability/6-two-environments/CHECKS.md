# Checks

Seven, in order. Each fails for one reason. Check 3 cannot pass while 2 fails.

```bash
docker compose up -d
```

## 1 · The proxy parses and runs

```bash
curl -s localhost:8080/health          # proxy ok
```

Fails only if `nginx.conf` does not parse — nginx exits rather than start badly:
`docker compose logs proxy | tail -20`.

## 2 · Both environments answer

```bash
curl -s localhost:8080/integration/    # ok
curl -s localhost:8080/prod/           # ok
```

| | |
|---|---|
| `catshop: no environment at this path` | your `location` does not match; the catch-all caught it |
| `502` | wrong upstream name, or nginx resolved it at startup before the container existed. Use a variable |
| `ok` | correct — **and also what you get when the prefix is not stripped.** Check 3 decides |

## 3 · They are genuinely two environments

```bash
curl -s localhost:8080/integration/ready
curl -s localhost:8080/prod/ready
```

Two different 12-character hashes, e.g. `3e176aedfd39` and `cead14b3c581`.

| | |
|---|---|
| **`ok` from both** | **the prefix is not stripped.** With a variable in `proxy_pass` the trailing slash does nothing — use `rewrite ^/integration/(.*)$ /$1 break;` |
| the same hash twice | both paths reach one container, or both environments have the same configuration — in which case they are one environment with two names |

The first row fails silently and check 2 cannot see it. That is why this check
is separate.

## 4 · Metrics arrived — and `up` cannot tell you

```bash
curl -s 'localhost:8428/api/v1/query?query=scrape_samples_scraped' | python3 -m json.tool
```

Expect hundreds for both environments.

| `up` | `samples` | |
|---|---|---|
| 1 | > 0 | working |
| 1 | **0** | **the trap.** Something answered; it was not metrics |
| 0 | — | nothing answered: wrong address, wrong port, container down |
| absent | absent | the target does not exist in `scrape.yml` |

The scraper reports the URL it fetched and the error verbatim, with no latency
offset: `http://localhost:8428/vmui/#/targets`.

## 5 · The scraper's label won

```bash
curl -s 'localhost:8428/api/v1/query?query=app_claimed_env' | python3 -m json.tool
```

`env` is `integration`/`prod`; `exported_env` is `whatever-i-want` — the app's
claim, kept but not believed. If `env` is `whatever-i-want`, something set
`honor_labels: true`, which is what every push-based platform does by default.

## 6 · Closed to the world, open to the scraper

```bash
curl -s -o /dev/null -w 'scraper  %{http_code}\n' localhost:8080/prod/metrics/0
curl -s -o /dev/null -w 'browser  %{http_code}\n' \
  -H 'X-Forwarded-For: 203.0.113.7' localhost:8080/prod/metrics/0
```

`scraper 200`, `browser 403`. Then re-run check 4: still hundreds. If it went to
zero, you refused the scraper too.

## 7 · Each copy answers for itself, and the balanced path does not

```bash
for c in 0 1; do curl -s localhost:8080/prod/metrics/$c \
  | awk '/^app_requests_total\{/ {gsub(/.* /,"");s+=$1} END {print s+0}'; done
```

Two different numbers: two processes, two counters. Then watch the balanced
path move backwards, which is the whole reason the per-copy routes exist:

```bash
for i in $(seq 10); do curl -s localhost:8080/prod/metrics \
  | awk '/^app_requests_total\{/ {gsub(/.* /,"");s+=$1} END {print s+0}'; sleep 1; done
```

Measured here: `33 34 39 36 40 41 40 41 42 44` — three decreases in ten
seconds. And in the platform, with the `through-the-balancer` job running
beside the real one for seven minutes (`status="200"`, step 5s):

```
job="through-the-balancer"  copy=load-balanced
  20 32 36 35 42 45 48 56 60 65 71 76 71 71      3 decreases of 18 steps

job="my-environments"       copy=0
  27 31 35 39 41 45 47 50 54 58 62 66 70 70      0
job="my-environments"       copy=1
  23 29 33 39 43 49 54 59 62 69 73 79 82 82      0
```

Note what the sum hides: `sum(app_requests_total{job="through-the-balancer"})`
over the same window had **no** decreases, because the aggregate happened to
rise between the instants that were sampled. The damage is in the series, and
`rate()` is computed on the series.

A counter that goes down is read as a process restart, and `rate()` reports a
spike where the scrape happened to move from the higher counter to the lower
one. Nothing about the first row is recoverable by querying better.

```bash
docker compose down -v
```
