# 6 · Two environments, one port, four scrape targets

Lab 5's shape and lab 6's scrape, complete and running. The course box in miniature.

```bash
docker compose up
open http://localhost:8428/vmui/
```

| | |
|---|---|
| `compose.yaml` | two environments, **two copies each**, one proxy, a platform |
| `nginx.conf` | the routing — **this is the part you write in the lab** |
| `nginx.conf.tftpl` | the same file as Terraform renders it, from a loop over env names |
| `scrape.yml` | the platform's side: four targets, plus the wrong way running beside them. **Generated from the roster; you never write it** |
| `CHECKS.md` | six checks for your own stack, in order |

## The four constraints

**One published port.** The roster gives you one, and Caddy routes
`/<your-login>/*` to it. Two environments behind one port means one proxy
decides which is which, by path.

**One proxy, outside both environments.** It is the only container that must
reach `integration` *and* `prod`, so it cannot belong to either one's
Terraform. Not a style preference — it is what one port forces, and it is the
architectural claim lab 5 asks you to defend.

**Two environments that are genuinely two.** Same variable names, different
values, so `/ready` returns two different hashes. Two paths returning the same
hash are one environment with two names.

**Two copies inside each, and a scrape route per copy.** Ordinary traffic is
load balanced across them — that is what the copies are for. The scrape must
not be: each copy counts in its own memory, so one address for both is a
counter that appears to go backwards. `scrape.yml` runs that mistake on purpose
in a second job, and `CHECKS.md` check 7 is where you watch it.

> A scrape target is a **process**, not a service. Kubernetes scrapes pods and
> not Services for this reason, and so does the course platform: four targets
> per student, `copy` assigned by the scraper from the address it chose.

## What you configure, and what you do not

| | who |
|---|---|
| route `/integration/` and `/prod/` to the right container | **you** |
| route `/metrics/<copy>` to that copy, generated from the same list as the upstream | **you** |
| refuse `/metrics` to the internet, serve it to the scraper | **you** |
| the scrape targets, paths and labels | **the course**, from `roster.json` |
| the platform itself | **the course** |

`scrape.yml` is here so the scrape is not magic, not because you will write
one. On the box, `catshop-vm-targets` writes one file per student from the
roster — which is why `student` and `env` are labels you cannot influence, and
why they are worth more than labels you could.

## Differences from the course box

| | here | the box |
|---|---|---|
| scrape address | `proxy:80` | `127.0.0.1:<your port>` |
| interval / latency offset | 5s / 5s | 30s / 30s — queries lag up to a minute |
| who plays the browser | `load`, setting `X-Forwarded-For` | Caddy, on every outside request |
| applies | one `docker compose up` | **three** — the proxy first, then each environment |

That last row is what this cannot show you. Each environment is applied by a
job bound to its own GitHub Environment, and a job belongs to only one — so two
environments are two jobs, two applies, two states, with the proxy applied
**first and on its own**, because it belongs to neither and because each
environment joins the network it creates.

## Two traps, both silent

**`proxy_pass` with a variable ignores the trailing slash.** A variable defers
the DNS lookup, which you need; the trailing slash normally strips the location
prefix. Together, the second stops working with no error. The app receives
`/integration/ready`, has no such route, and answers from its catch-all — so
`/integration/` looks right while `/ready` is wrong. `rewrite ... break` is the
fix, and `CHECKS.md` check 3 is what catches it.

**`up == 1` is not evidence.** It means something answered and the body parsed,
and an empty body parses. `scrape_samples_scraped` is the number that answers
"did anything arrive".
