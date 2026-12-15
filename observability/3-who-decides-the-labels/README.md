# 3 · Who decides the labels

The application emits a label claiming to be something it is not:

```
app_claimed_env{env="whatever-i-want"} 1
```

Two jobs scrape it. One believes it, one does not.

```bash
docker compose up
open http://localhost:8430/vmui/
```

```promql
app_claimed_env
```

## What you get

| job | `env` | `exported_env` |
|---|---|---|
| `scraper-decides` (`honor_labels: false`) | `dev` | `whatever-i-want` |
| `target-decides` (`honor_labels: true`) | `whatever-i-want` | — |

The first one kept its own answer and filed the target's claim under a prefix, so nothing was thrown
away and nothing was believed. The second one took dictation.

## Why this is the argument for pull, not a footnote about a flag

A **pushed** label is a claim. The sender chose it, the platform has no independent idea what the
truth is, and `honor_labels` has no meaning because there is no second opinion to prefer. If
`student="anna"` arrives, what the platform knows is that *something* sent that string.

A **scraped** label is an observation. The platform wrote the target list itself, so `student="anna"`
means *the platform fetched the address it has recorded for Anna*. The target cannot change it,
because it never had it.

That is not a security feature bolted on. It is a consequence of which side holds the list.

## Where it bites in practice

Two services deployed from the same chart, one of them with the wrong `env` baked into its
configuration. Pushed, both are `prod` because both say so, and your production dashboard quietly
includes a staging box — there is nothing to compare the claim against. Pulled, the staging box
arrives labelled `env="staging"` from the staging target list whatever its own config says, and the
mismatch shows up in `exported_env` if you go looking.

This is also exactly why the course platform pulls. `student` and `env` come from `roster.json`, so
nobody can emit metrics as a classmate even by accident — and a label nobody can forge is a label
nobody has to be careful with.
