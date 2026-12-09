# 1 · Pulled

The platform has a list of addresses and fetches `/metrics` from each on a timer.

```bash
docker compose up
open http://localhost:8428/vmui/
```

## What to notice

**The application has no monitoring configuration.** Look at `compose.yaml`: `app` has an image, a
port and two environment variables about its own behaviour. Nothing about Prometheus, no endpoint to
send to, no token. It answers `/metrics` to whoever asks, and the list of who asks lives in
`scrape.yml`, on the other side.

**That means the credential does not exist.** Not "is stored securely" — does not exist. There is
nothing to rotate, nothing to leak, and nothing to put in a repository by mistake. Compare
`2-pushed`, where the same two processes need one.

**A dead application is observably dead.** Stop it and watch:

```bash
docker compose stop app
```

```promql
up{job="the-app"}
```

It goes to `0`, within one scrape interval, and stays there. The platform tried and failed, and that
failure is itself a data point. In `2-pushed`, an application that stops sending and an application
that was never configured look exactly the same: no data.

## The trap

**`up == 1` does not mean metrics arrived.** It means something answered with HTTP 200 and the body
parsed. An *empty* body parses — it is a valid response with zero metrics — so a proxy returning
200 and an HTML page, or a route that reaches the wrong container, reports healthy and delivers
nothing.

```promql
scrape_samples_scraped{job="the-app"}
```

That is the number that answers "did anything arrive". It is the first thing to look at when the
platform says you are up and your queries return nothing, and it is the assertion to write in a
pipeline — never `up == 1`.

## The other trap: your data is there and the query cannot see it yet

Start this example and query `up{job="the-app"}` immediately. It is **absent** — not zero, absent —
for the first half a minute, and then appears as `1`. Measured here: nothing, nothing, nothing, then
`up=1` at **t+35s** with a 5-second scrape interval. Stop the app and the same thing happens in
reverse: `up` stays at `1` for 30 seconds after the container is gone, then flips to `0`.

Neither is a slow scrape. It is **`-search.latencyOffset`, which defaults to 30 seconds**:
VictoriaMetrics withholds the most recent 30 seconds from instant queries, so a scrape still in
flight is never shown as a dip to zero. Prometheus does the same thing by a different name.

The rule is `latencyOffset >= scrape_interval`, because the point is to not read a half-finished
interval. These examples set both to `5s`, which is why they feel immediate. **The course platform
scrapes every 30s and offsets by 30s**, so between deploying something and being able to query it
there is up to a minute of honest, expected silence — and any pipeline that deploys and then asks
the platform whether it worked has to wait that long before it is allowed to conclude anything.

"I deployed and the platform shows nothing" is almost always this, and almost never a broken scrape.
Check `/api/v1/targets` instead: it reflects the scraper's own state with no offset at all.

## Why pull is normal inside a network and rare across the internet

The platform must be able to open a connection to every target. Inside one network that is free.
Across the internet it means every application needs a reachable address and something in front of
it deciding who may scrape — which is more moving parts than handing the application a token and
letting it dial out. That, and nothing else, is why SaaS monitoring is push and your cluster's is
pull.
