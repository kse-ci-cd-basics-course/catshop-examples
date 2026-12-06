# Four · three environments, three states

One module, three thin roots, and a fourth root for the half they share.

```
modules/app/        what an environment IS - written once
envs/dev/           backend · tfvars · one module call
envs/qa/            "
envs/prod/          "
infra/              network · volume · Postgres · the proxy
ci.yml              the same deploy job, three times
```

## Why folders and not one root with a loop

**Blast radius.** One root holding all three environments means **one state** holding all three,
and then a `terraform destroy` run in what somebody believed was dev takes production with it.

> What is not in the state cannot be destroyed by it.

A GitHub protection rule on `prod` does not help here — that is a gate on the door, and this is the
wall. Lecture 6 asked whether environments are folders or workspaces and left it open; this is the
answer, and the reason is three state files rather than a style preference.

## What goes where

| | holds | example |
|---|---|---|
| `modules/app/` | the **shape** | the container, its healthcheck, how it finds the database |
| `envs/<name>/` | the **differences** | the backend, `log_level`, which environment's secret |
| `infra/` | what **outlives** any one environment | the network, the volume, Postgres, the proxy |

The rule for deciding: **anything you had to write three times belongs in the module.** Three roots
that start identical and drift apart is the failure this layout exists to prevent, and it is also
the one it makes easy if you ignore the rule.

## The 502 that is not a bug

`infra/nginx.conf.tftpl` routes `/dev/`, `/qa/` and `/prod/` to container names that **this root
does not create**. They are created by the environment roots, in their own states. So an
environment nobody has deployed answers **502** through the proxy — the route exists, the thing
behind it does not. That is correct, and it is the first thing somebody will report as broken.

## The three jobs are one job

In `ci.yml` the three deploy jobs differ in exactly two things: the environment they claim, and
`-chdir=envs/<name>`. The steps are a YAML anchor, reused verbatim. If a change to `dev` does not
also change `qa` and `prod`, something has drifted.

And the digest is resolved **once**, by the `resolve` job, then handed to all three. No deploy job
builds anything. The same commit built twice is not the same image — a different base layer, a
different timestamp, a dependency that moved an hour ago — and then production is running bytes
nobody tested.

## Running it

Each root is its own workspace, so there are four:

```bash
terraform -chdir=infra     init && terraform -chdir=infra     apply
terraform -chdir=envs/dev  init && terraform -chdir=envs/dev  apply
terraform -chdir=envs/qa   init && terraform -chdir=envs/qa   apply
terraform -chdir=envs/prod init && terraform -chdir=envs/prod apply
```

Then prove the blast radius to yourself, which is the exercise:

```bash
terraform -chdir=envs/qa destroy      # qa goes, /qa/ starts answering 502
curl -fsS http://127.0.0.1:8080/prod/health   # prod never noticed
```
