# 2 · Pushed

Same application. Same storage. The sender opens the connection.

```bash
docker compose up
open http://localhost:8429/vmui/        # course / not-a-real-secret
```

## What changed, and it is only one thing

Which side dials. Everything below follows from that, and nothing below is a design choice anyone
made separately.

**A credential now exists.** `platform` runs with `-httpAuth.username` and `-httpAuth.password`,
because it accepts writes and an endpoint that accepts writes has to know who is writing. The sender
carries the matching pair. In this example it is in plaintext in `compose.yaml`; in anything real it
is a secret, in a secret store, with a rotation you own. That is the cost of push, paid once per
sender.

**An unauthenticated write endpoint is worse than it sounds.** Try it:

```bash
curl -X POST 'http://localhost:8429/api/v1/import/prometheus' \
  --data-binary 'app_requests_total{status="200",env="prod"} 999999'
```

`401`. Remove the two `-httpAuth` flags, restart, and the same call succeeds — and now your
production error rate is whatever a stranger said it was, under whatever labels they chose. There is
no way to tell it from real data afterwards.

**The sender needs a buffer.** `-remoteWrite.tmpDataPath` is a disk queue, because the sender decides
when to send and the platform might be down at that moment. Pull has no equivalent and needs none: a
failed fetch is a failed fetch, and the next one is in five seconds.

**A silent sender is invisible.** Stop it:

```bash
docker compose stop sender
```

The series stop. Nothing in the platform says why — there is no `up` for a sender, because the
platform never asked anyone anything. A sender that crashed, a sender that was misconfigured, and a
sender that was never deployed produce the same observation: no data. The usual fix is for every
sender to push a heartbeat and for the platform to alert on its absence, which is a thing you have to
remember to build; pull gives it to you for free and calls it `up`.

## And yet push is what you will mostly meet

Because it crosses a firewall in one direction, it needs no inbound address per application, and it
is the only option for anything short-lived — a batch job that exists for forty seconds cannot be
scraped on a thirty-second interval, because the thing is gone before the second scrape.

**Logs have no choice at all.** A metric is a number you can ask for at any moment, so it can wait
to be asked. A log line happened once, at a moment nobody was asking. Nothing can fetch it later
because there is nowhere to fetch it from, so it is pushed or it is lost — which is why Loki,
VictoriaLogs and every other log store takes writes and does not scrape.
