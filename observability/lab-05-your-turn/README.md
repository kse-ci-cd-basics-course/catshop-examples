# Lab 5, your turn

The other five examples are worked answers. **This one is yours to finish.**

Two environments, one port, one proxy, one platform — the course box in
miniature. You write two files; everything else is given so that those two are
the only things that can be wrong.

```bash
docker compose up
open http://localhost:8428/vmui/
```

| | |
|---|---|
| `compose.yaml` | **given.** Two environments, each a full stack, plus one proxy and a platform |
| `../app.py` | **given.** Already exposes `/metrics`, `/health`, `/ready` and JSON logs |
| **`nginx.conf`** | **yours.** Four TODOs: route both environments, route `/metrics`, and close `/metrics` to the internet |
| **`scrape.yml`** | **yours.** Two TODOs: two targets at one address, and your own label |
| `nginx.conf.tftpl` | **yours, after the above works.** The same thing as a Terraform template with a loop |
| `CHECKS.md` | six checks, in order. Run them before you push anything |

## The three constraints, and they are the real ones

**One published port.** The roster gives you exactly one, and Caddy routes
`/<your-login>/*` to it. Two environments behind one port means one proxy
decides which is which, by path.

**One proxy, and it lives outside both environments.** It is the only container
that has to reach `integration` *and* `prod`, so it cannot belong to either
one's Terraform. That is not a style preference — it is what one port forces,
and it is the architectural claim lab 5 asks you to defend.

**Two environments that are genuinely two.** Same names, different values:
`ERROR_RATE`, `SLOW_RATE` and `DATABASE_URL` differ, so `/ready` returns two
different hashes. Two paths that return the same hash are one environment
wearing two names.

## What is different here from the course box

| | here | the course box |
|---|---|---|
| who writes `scrape.yml` | **you** | nobody — it is generated from `roster.json`, and you never see it |
| the scrape address | `proxy:80` | `127.0.0.1:<your port>` |
| scrape interval / latency offset | 5s / 5s | 30s / 30s, so queries lag up to a minute |
| who plays the browser | the `load` container, by setting `X-Forwarded-For` | Caddy, which sets it on every request from outside |
| how many applies | one `docker compose up` | **three** — `integration`, `prod`, and the proxy, in three states |

You write `scrape.yml` once, here, so that "the platform cannot see my metrics"
becomes something you can reason about rather than something you report.

That last row is the thing this example cannot show you. Each environment is
applied by a job bound to its own GitHub Environment — and a job belongs to
only one — so two environments are two jobs, two applies and two states, with
the proxy applied on its own because it belongs to neither. Those are the
mechanics; the layout they force is the answer.

## When you are stuck

Ask the scraper what it actually did. It reports the exact URL it fetched and
the error verbatim, and unlike a query it has no latency offset:

```
http://localhost:8428/vmui/#/targets
```

`CHECKS.md` has the failure table for each of the six checks. The two that
fail silently — a prefix that is not stripped, and a scrape that succeeds with
zero samples — are checks 3 and 4, and both exist because `up == 1` and a
`200` are not evidence of anything.
