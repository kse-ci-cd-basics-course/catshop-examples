# 4 · Cardinality

One label. Unbounded values. Watch it.

```bash
docker compose up
```

Then, every few seconds:

```bash
curl -s 'http://localhost:8431/api/v1/status/tsdb?topN=5' \
  | python3 -m json.tool | head -30
```

Or in `vmui`:

```promql
app_bad_cardinality
```

## What you see

`seriesCountByMetricName` for `app_bad_cardinality` climbs and never comes down. One new time series
per request, permanently, because a time series **is** a metric name plus its exact set of label
values — and `request_id="4f3a…"` has never been seen before and will never be seen again.

Measured on the course platform with a stub emitting one such label at a 30-second scrape interval:
**8 series, then 15 seventy seconds later.** One per scrape, per environment, forever. That is
~8 600 series a day from a single student's single label, and the shape of the growth is a straight
line, not a curve that flattens.

## Why it is not "a bit more storage"

Every series carries an index entry, an in-memory reference while it is active, and a column in
every query that touches the metric. The cost is not the samples — a counter at 1 is eight bytes. It
is that the *index* grows without bound, so:

- a query over the metric gets slower every day, not with load but with age
- the platform's memory grows with the number of distinct series, which nothing is bounding
- it never recovers, because retention deletes old *samples* and the series lingers until its
  retention window closes entirely

A platform that dies this way dies slowly, during someone else's incident, and the cause is a line of
code committed weeks earlier by someone who was trying to be helpful.

## The rule, and the reason it is a rule

**A label's values must come from a set you can name.** `status` — a few. `env` — three. `method` —
nine. `request_id`, `user_id`, `session`, `url` with an id in it, `error_message` — no.

The test is not "is it useful to filter by". It is "can I write down the complete list". If you
cannot, it is not a label.

## Where it does belong

Inside the log line, where it costs one string on one line and is still searchable:

```json
{"level":"error","msg":"request finished","request_id":"4f3a…","status":500}
```

That is the division of labour: **metrics for how many and how slow, logs for which one.** You find
the spike in the metric, then take the timestamp into the logs and find the request. The id is the
join key between the two systems, which is why it has to be in one of them and must not be in the
other.

## Fixing it

Set `BAD_CARDINALITY: "0"` and restart. The old series stay until retention expires them — which is
the other lesson. You cannot take a label back.
