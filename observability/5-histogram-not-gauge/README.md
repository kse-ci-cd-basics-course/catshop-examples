# 5 · A histogram, not a gauge

The application reports its latency twice, from the same measurements:

```
app_request_seconds_bucket{le="..."}    a histogram
app_last_request_seconds                a gauge of the most recent request
```

One in five requests is deliberately slow. Find it.

```bash
docker compose up
open http://localhost:8432/vmui/
```

## The gauge

```promql
app_last_request_seconds
```

It jitters between fast and slow. At any instant it is the duration of **one** request — the one
that happened to finish most recently, which nobody cared about. It cannot tell you:

- how many requests were slow
- how slow the slow ones were
- whether anything changed after a deploy

and it is actively misleading, because the scraper samples it every five seconds and sees whichever
request landed last. Four hundred requests happened between two scrapes; you have two of them, chosen
at random. A spike lasting ten seconds may not appear at all.

## The histogram

```promql
histogram_quantile(0.95, sum by (le) (rate(app_request_seconds_bucket[1m])))
```

Every request is counted, in a bucket. Nothing is sampled away. Read the expression inside out:

| | |
|---|---|
| `rate(..._bucket[1m])` | how fast each bucket is filling, per second |
| `sum by (le)` | collapse everything except the boundary — if you drop `le`, this breaks |
| `histogram_quantile(0.95, …)` | the boundary below which 95% of requests fall |

And an average, for contrast:

```promql
rate(app_request_seconds_sum[1m]) / rate(app_request_seconds_count[1m])
```

Run both. The mean sits near the fast requests because four in five are fast; p95 sits out in the
tail. **An average cannot find a tail** — that is the whole reason the histogram exists. If one
request in twenty takes two seconds and the rest take five milliseconds, the mean is ~105 ms, which
is a number no user ever experienced.

## Why the buckets are chosen, not inherited

`app.py` uses:

```python
BUCKETS = [0.005, 0.01, 0.025, 0.05, 0.1, 0.2, 0.5, 1.0]
```

The common library default is `.005 .01 .025 .05 .075 .1 .25 .5 .75 1 2.5 5 7.5 10` — fourteen
boundaries, of which this service will never use the top five, and only one between 100 ms and
250 ms, which is where every interesting answer about this service lives.

**That matters because `histogram_quantile` interpolates inside the bucket it lands in.** The width
of that bucket is the width of your error bar. A p95 that lands in `le="0.25"` with `le="0.1"` below
it tells you "somewhere between 100 and 250 ms" — and no amount of querying makes it more precise,
because the information was never recorded.

So: choose boundaries around the latency you care about and the SLO you have promised. If you promise
200 ms, you want a boundary *at* 200 ms, or you cannot say whether you kept the promise.

## The cost, stated honestly

One series per bucket, per label combination, plus `_sum` and `_count`. Eight buckets is ten series
where a gauge was one. That is the trade, and it is almost always worth it — but it is also why
adding a label to a histogram multiplies by the label's cardinality, and why example 4 matters more
for histograms than for anything else.
