# Catshop examples

| | |
|---|---|
| `.github/` | **the pipeline that really runs here** — and the shape to copy when you build your own |
| `app/` | **the thing being built**: Flask app, tests, Dockerfiles, Compose stacks |
| `pipeline/` | **the story** — one `ci.yml`, thirteen chapters, each caused by the pain of the one before |
| `topics/` | **one file per question** — triggers, cache, concurrency, retry, reuse, environments (including the one key a reusable-workflow job may not have), rollback, artifacts |
| `by-hand/` | the same actions with the action **removed**, written as the HTTP it is |
| `terraform/` | **deploying it** — the same stack three ways, and the two axes they differ on: who runs Terraform, and who keeps the state |
| `observability/` | **seeing it** — pull against push, the three mistakes that survive either (a label anyone can forge, a label nobody can bound, a gauge where a histogram belonged), and labs 5–6 running whole |

`docs/` is not an example — it is the site GitHub Pages serves, and the only reason it is
here is that `topics/triggers-docs-pages.yml` subscribes to `docs/**` while the pipeline
subscribes to `app/**`, so one push matches exactly one of them.

Every folder but `.github/` and `docs/` is reading material. **GitHub reads workflows from
`.github/workflows/` at the repository root and nowhere else**, so a `ci.yml` anywhere else
is a text file. To run one, copy it in:

```bash
cp topics/triggers-on-main.yml .github/workflows/
git commit -am "demo: on main" && git push
```

## The pipeline that runs

```
pull request   test ─> image (build, do not push) ─> qa
               terraform ──> plan, into the run summary. nothing is applied
push to main   test ─> publish (ghcr.io, by digest) ─> qa ─> deploy (that digest)
by hand        deploy a branch ──> its own state prefix, its own stack
```

| File | What it is |
|---|---|
| `pull-request.yml` | every pull request. A red suite cannot reach the build, nothing is published, and the terraform **plan lands in the run summary**. Nothing is applied from a pull request at all |
| `main.yml` | a merge is a different event on a different commit, and the only one allowed to publish and to deploy. Tagged with the sha, never `latest`, labelled `org.opencontainers.image.revision`, and QA pulls **by digest** so what was checked is what shipped. The `deploy` job then hands that same digest to `terraform/3-gcp-github-oidc` and applies automatically — the merge was the decision. No stored key; the token is minted per run |
| `_build-and-test.yml` | a reusable workflow. It lives here because one is **only callable from `.github/workflows/`** — nothing triggers it |
| `_terraform.yml` | the other reusable workflow: **one definition of plan-and-maybe-apply**, called three times. The pull request passes `apply: false`, main passes `apply: true`, a branch passes its own `state-prefix` so it cannot write over production's state |
| `deploy-branch.yml` | `workflow_dispatch` and nothing else. **No pull request can apply anything** — not even a job waiting for approval, because a job that waits is still a job that started by itself |
| `actions/install-and-test` · `actions/qa` | composite actions: your own steps behind one `uses:`, on the caller's runner |

**It caches nothing, on purpose.** Get it correct, watch how long it takes, then read
`topics/cache-*` and `pipeline/10-cache-deps` and make it fast.

**No chapter before `pipeline/10` caches anything either**, so the nine minutes chapter 10
saves are a number you can watch happen rather than a claim.
