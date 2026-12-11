# Seeing it

Six examples, and the first five differ along exactly two axes: **who starts the transfer**, and **what the
data is**.

| | | who starts it | credential on the sender | what it can carry |
|---|---|---|---|---|
| **1** | `1-pulled` | **the platform** | none | metrics |
| **2** | `2-pushed` | **the sender** | **a token** | metrics *or* logs |
| **3** | `3-who-decides-the-labels` | both, side by side | — | the difference |
| **4** | `4-cardinality` | either | — | the mistake |
| **5** | `5-histogram-not-gauge` | either | — | the shape of the data |
| **6** | `6-two-environments` | **the platform** | none | labs 5 and 6, complete: two environments, two copies each, four targets |

One and two are the same application and the same storage. The *only* difference is which side
opens the connection — and that one difference decides whether a credential exists, whether a label
can be forged, and whether a dead sender is distinguishable from a silent one.

Three, four and five are not about transport at all. They are the three mistakes that survive any
transport, and the ones a green pipeline cannot see.

---

## The one-paragraph version

**Pull**: the platform has a list of addresses and fetches `/metrics` from each on a timer. Nothing
on the sender needs to know the platform exists. A sender that is down is *observably* down, because
the fetch failed. The platform must be able to reach the sender, which is why pull is the normal
arrangement inside one network and rare across the internet.

**Push**: the sender has the platform's address and a credential, and sends when it chooses. It works
through any firewall in one direction. Nobody can tell a sender that stopped from a sender that was
never there. Every label is whatever the sender said it was.

**Logs are almost always pushed**, and it is not fashion: a metric is a number you can ask for at
any moment, so it can wait to be asked. A log line happened once, at a moment nobody was asking, and
if nothing carries it off the machine it is gone when the container is. That asymmetry is why every
stack you meet has a scraper for one and a shipper for the other.

## How the course uses this

The course platform **pulls**. `grizik.tech/obs/` is a VictoriaMetrics that scrapes every student's
**four targets** over loopback — two environments, two copies inside each — because every space
already publishes on `127.0.0.1:<port>`, so the targets were already on the scraper's own interface.
Pull cost nothing and deleted a credential per student and a collector container per space.

**Four, and not two, because a scrape target is a process rather than a service.** Each copy of the
application counts its own requests in its own memory. One address per environment would be scraped
through the student's load balancer, so consecutive scrapes read copy 0's counters, then copy 1's,
then copy 0's again — and a counter that goes down is read as a restart. Kubernetes scrapes pods and
not Services for the same reason. `6-two-environments` runs that mistake on purpose, in a second
job, so the sawtooth is something you look at rather than something you are told about.

Logs stay on the machine, read from the container's stdout by the pipeline, for exactly the reason
above: there is no endpoint to GET a log stream from.

## Six is the course box in miniature

`6-two-environments/` is labs 5 and 6 complete and running: two environments,
two copies inside each, one published port, one proxy outside both, and a
platform that scrapes four paths. The routing is the part you write in the lab;
`scrape.yml` is the part the course generates from the roster, included so the
scrape is not magic. `CHECKS.md` has seven checks for your own stack, and
number seven is the one where you watch a counter go backwards.

## Running them

Each directory is a `docker compose up` and a browser. Nothing reaches the course server and nothing
needs a token.

```bash
cd 1-pulled && docker compose up
open http://localhost:8428/vmui/      # the platform
open http://localhost:8000/metrics    # the application
```
