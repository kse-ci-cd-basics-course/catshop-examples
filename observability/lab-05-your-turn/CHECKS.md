# Checks — run these before you push anything

Six checks, in order. Each one fails for exactly one reason, and the order
matters: check 3 cannot pass while check 2 fails, so do not skip ahead.

```bash
docker compose up -d
```

---

## 1 · The proxy is up at all

```bash
curl -s localhost:8080/health
```

**Expect** `proxy ok`.

Fails if `nginx.conf` does not parse. nginx exits rather than starting badly,
so read the reason rather than guessing:

```bash
docker compose logs proxy | tail -20
```

## 2 · Both environments answer

```bash
curl -s localhost:8080/integration/
curl -s localhost:8080/prod/
```

**Expect** `ok` from both.

| what you get | what it means |
|---|---|
| `catshop: no environment at this path` | your `location` block does not match. The catch-all caught it |
| `502` | the upstream name is wrong, or nginx resolved it at startup and the container was not up. Use a variable |
| `ok` | correct — but it is also what you get when the prefix is **not** stripped, so this check cannot tell. Check 3 can |

**Check 2 passing does not mean your routing is right.** `/integration/` returns
`ok` whether the app received `/` or `/integration/`, because its catch-all
answers both. Check 3 is what distinguishes them, which is why it is next.

## 3 · They are genuinely two environments

```bash
curl -s localhost:8080/integration/ready
curl -s localhost:8080/prod/ready
```

**Expect two different 12-character hashes**, like `8c3c00284be7`.

| what you get | what it means |
|---|---|
| two different hashes | correct |
| **`ok` from both** | **the prefix is not being stripped.** Your app is receiving `/integration/ready`, has no such route, and is answering from its catch-all. If `proxy_pass` contains a variable, the trailing slash does nothing — see nginx.conf TODO 1 |
| the same hash twice | both paths reach the same container, or you gave both environments the same configuration — in which case they *are* one environment with two names, and lab 5 is graded on exactly this |

The middle row is the one to expect, it fails silently, and check 2 cannot see
it. That is the whole reason this check is separate.

## 4 · Metrics arrive — and `up` is not the way to tell

```bash
curl -s 'localhost:8428/api/v1/query?query=up' | python3 -m json.tool
curl -s 'localhost:8428/api/v1/query?query=scrape_samples_scraped' | python3 -m json.tool
```

**Expect `scrape_samples_scraped` to be in the hundreds for both environments.**

**`up == 1` proves nothing.** It means something answered HTTP 200 and the body
parsed — and an empty body parses, as does a proxy's default page. On the
course box, a space reported healthy for weeks while serving 84 bytes of
`catshop is declared, not clicked.` from a catch-all.

| `up` | `scrape_samples_scraped` | what it means |
|---|---|---|
| 1 | > 0 | working |
| 1 | **0** | **the trap.** Something answered; it was not metrics. Your path reaches the wrong place |
| 0 | — | nothing answered. Wrong address, wrong port, or the container is down |
| absent | absent | the target does not exist. `scrape.yml` TODO 1 is not done |

When in doubt, ask the scraper what it actually did — it reports the exact URL
it fetched and the error verbatim, with no delay:

```bash
open http://localhost:8428/vmui/#/targets
```

## 5 · Your label won

```bash
curl -s 'localhost:8428/api/v1/query?query=app_claimed_env' | python3 -m json.tool
```

**Expect** `env` to be `integration` or `prod` — *your* values — and
`exported_env` to be `whatever-i-want`, the app's claim, kept but not believed.

If `env` is `whatever-i-want`, you have `honor_labels: true` somewhere, and you
have just reproduced what every push-based platform does by default.

## 6 · `/metrics` is closed to the world and open to the scraper

Both must be true at once.

```bash
# the scraper's view: a direct fetch, no X-Forwarded-For
curl -s -o /dev/null -w 'scraper  %{http_code}\n' localhost:8080/prod/metrics

# a browser's view: through a proxy, so the header is set
curl -s -o /dev/null -w 'browser  %{http_code}\n' \
  -H 'X-Forwarded-For: 203.0.113.7' localhost:8080/prod/metrics
```

**Expect `scraper 200` and `browser 403`.**

And confirm you did not break check 4 doing it:

```bash
curl -s 'localhost:8428/api/v1/query?query=scrape_samples_scraped' | python3 -m json.tool
```

Still hundreds. If it went to zero, you refused the scraper too.

---

## When all six pass

```bash
docker compose down -v
```

Then write the Terraform. `nginx.conf.tftpl` is the same configuration with the
two `location` blocks replaced by one loop — get the config right first, because
a loop over a configuration you have not proved is two problems at once.

**One thing this example cannot check for you.** Here, one `docker compose up`
brings up both environments together. In lab 5 they are **two separate applies
with two separate states**, because each one runs in a job bound to its own
GitHub Environment and a job belongs to only one. The proxy belongs to neither
and is applied on its own — which is the layout those facts force, and the
thing to explain in your pull request.
