# Checks

Six, in order. Each fails for one reason. Check 3 cannot pass while 2 fails.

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
curl -s -o /dev/null -w 'scraper  %{http_code}\n' localhost:8080/prod/metrics
curl -s -o /dev/null -w 'browser  %{http_code}\n' \
  -H 'X-Forwarded-For: 203.0.113.7' localhost:8080/prod/metrics
```

`scraper 200`, `browser 403`. Then re-run check 4: still hundreds. If it went to
zero, you refused the scraper too.

```bash
docker compose down -v
```
