Title: Replacing pull_request_target with workflow_run
license: https://www.apache.org/licenses/LICENSE-2.0

This page explains how to replace `pull_request_target` when a pull request workflow needs to comment, label or publish something, especially for pull requests from forks.

The [GitHub Actions Policy](github-actions-policy.html#pull-request-safety) **MUST** be followed. In particular, you **MUST NOT** use `pull_request_target` as a trigger on any action that exports confidential credentials or tokens.

From November 2026, the `pull_request_target` trigger is disabled for ASF repositories. Use the three-workflow pattern below instead.

<h2 id="workflow-choice">1. Choose the workflow pattern<a class="headerlink" href="#workflow-choice" title="Permanent link">&para;</a></h2>

The safe replacement depends on whether the job needs credentials or writes back to GitHub:

![GitHub Actions pull request workflow choices](../images/github-actions-workflow-run.svg)

The editable Graphviz source is [`github-actions-workflow-run.dot`](https://github.com/apache/infrastructure-website/blob/main/tools/diagrams/github-actions-workflow-run.dot). Regenerate the SVG from the repository root with `tools/diagrams/generate-github-actions-workflow-run.sh`.

<h3 id="signal-flow">How the signal pattern runs<a class="headerlink" href="#signal-flow" title="Permanent link">&para;</a></h3>

The build and signal workflows both end by notifying the privileged `workflow_run` workflow. Only the build produces artifacts, and the privileged workflow treats those artifacts as untrusted data.

![GitHub Actions signal workflow](../images/github-actions-workflow-signal.svg)

The editable Graphviz source for this chart is [`github-actions-workflow-signal.dot`](https://github.com/apache/infrastructure-website/blob/main/tools/diagrams/github-actions-workflow-signal.dot).

<h2 id="migration">2. Migrate in three steps<a class="headerlink" href="#migration" title="Permanent link">&para;</a></h2>

Projects have used `pull_request_target` for jobs that need write access in response to a pull request from a fork: commenting on the pull request, labelling it, or publishing something built from it. Do all of these without `pull_request_target` by splitting the work across three workflows so that no privileged job ever runs, or even sees, code from the pull request.

1. **Build in `pull_request`, and only produce artifacts.** The existing CI workflow runs on `pull_request`. It runs the pull request's code with a read-only token and no secrets, and uploads whatever the privileged step needs (a built site, a report, a JSON summary) with `actions/upload-artifact`. It does nothing else.
2. **Add a signal workflow for events that do not start a build.** If the privileged step must also react to events such as a label being added or a pull request being closed, add a small `pull_request` workflow that does nothing. It has `permissions: {}`, checks nothing out and runs one `echo`. Its only purpose is to complete, which tells the privileged workflow that something happened to a pull request.
3. **Do the privileged work in `workflow_run`.** This starts when the build workflow or the signal workflow completes. GitHub always runs `workflow_run` from the default branch, so its code is your reviewed code, never the contributor's. This workflow may hold a write token. It downloads the artifacts produced by the build and comments, labels or publishes.

The signal workflow:

```yaml
name: "PR signal"
on:
  pull_request:
    types: [opened, reopened, labeled, unlabeled, closed]
permissions: {}
jobs:
  signal:
    runs-on: ubuntu-slim
    steps:
      - run: echo "pr-privileged.yml runs when this workflow completes"
```

The privileged workflow:

```yaml
name: "PR privileged actions"
on:
  workflow_run:
    workflows: ["CI", "PR signal"]   # name the workflows explicitly
    types: [completed]
permissions: {}
jobs:
  act:
    if: github.event.workflow_run.event == 'pull_request'
    runs-on: ubuntu-latest
    permissions:
      actions: read          # download the build's artifacts
      pull-requests: write   # comment on and label pull requests
    steps:
      - uses: actions/checkout@<sha>   # the default branch, never the PR
        with:
          persist-credentials: false
      - name: Find the pull request
        id: pr
        env:
          GH_TOKEN: ${{ github.token }}
          REPO: ${{ github.repository }}
          HEAD_SHA: ${{ github.event.workflow_run.head_sha }}
        run: |
          [[ "$HEAD_SHA" =~ ^[0-9a-f]{40}$ ]] || { echo "::error::bad head sha"; exit 1; }
          PR=$(gh pr list -R "$REPO" --state open --search "$HEAD_SHA" \
                 --json number,headRefOid \
                 --jq ".[] | select(.headRefOid == \"$HEAD_SHA\") | .number" | head -n1)
          echo "number=$PR" >> "$GITHUB_OUTPUT"
      - if: steps.pr.outputs.number != ''
        run: ./scripts/pr-privileged.sh   # from the default branch
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          PR_NUMBER: ${{ steps.pr.outputs.number }}
          RUN_ID: ${{ github.event.workflow_run.id }}
```

The privileged job stays on a standard runner because it checks out reviewed code and may download artifacts or run a publishing script. Use `ubuntu-slim` for the signal job because it only runs one command and does not need a VM or Docker.

<h2 id="workflow-run-rules">3. Secure the privileged workflow<a class="headerlink" href="#workflow-run-rules" title="Permanent link">&para;</a></h2>

The pattern is safer because the privileged workflow never relies on the code of the pull request. It receives no checkout, no scripts and no build steps from it; only data. You never need to review the build workflow, which may be large and changes in every pull request, to know what the privileged job will do; you only need to review a small workflow and script on the default branch.

When using this pattern you **MUST** follow these rules:

* Never check out, build or execute code from the pull request in the `workflow_run` workflow. Check out the default branch only.
* Treat the downloaded artifacts as untrusted data, not code. Never execute them, `source` them or install them. Validate their contents (expected files, sizes, formats) before using them, and extract them outside the workspace so they cannot overwrite your scripts.
* Never interpolate values from the triggering event, such as `${{ github.event.workflow_run.head_branch }}`, a pull request title or a comment body, into a `run:` block. Pass only IDs (the run ID, the head commit SHA, a pull request number) through `env:`, and derive everything else from the GitHub API.
* List the triggering workflows explicitly in `workflows:` and check `github.event.workflow_run.event == 'pull_request'`.
* Set `permissions: {}` at the top level and grant each job only the scopes it needs.

A complete example that publishes website previews of pull requests, including from forks, is in the Apache Magpie website repository:

* <a href="https://github.com/apache/magpie-site/blob/main/.github/workflows/build.yml" target="_blank">build.yml</a>: builds the site and uploads it as an artifact
* <a href="https://github.com/apache/magpie-site/blob/main/.github/workflows/preview-signal.yml" target="_blank">preview-signal.yml</a>: the signal workflow
* <a href="https://github.com/apache/magpie-site/blob/main/.github/workflows/preview-publish.yml" target="_blank">preview-publish.yml</a>: the privileged workflow that publishes the preview

<h2 id="finding-pr-number">4. Find the pull request number<a class="headerlink" href="#finding-pr-number" title="Permanent link">&para;</a></h2>

The `workflow_run` event gives you the build's run ID directly, as `github.event.workflow_run.id`, but not a usable pull request number. The event's `pull_requests` array is empty when the pull request comes from a fork, which is the case this pattern exists for. Find the pull request from the commit that was built instead, as the "Find the pull request" step in the privileged workflow above does:

* `github.event.workflow_run.head_sha` is the commit the triggering workflow ran on. GitHub sets it, so the pull request cannot forge it. Pass it to the step through `env:`, never inline in the `run:` block, and check that it is 40 hexadecimal characters before using it.
* `gh pr list --search <sha>` finds pull requests from forks as well as from branches of the repository. The `select(.headRefOid == …)` filter keeps only a pull request whose current head is exactly that commit, because the search also matches pull requests that only contain the commit somewhere in their history.
* An empty result is normal: it usually means the author pushed again after this build started, and the newer push triggers its own run. Skip the privileged step, as the example's `if:` does.
* A merged or closed pull request is no longer open, so for `closed` events use `--state all` instead of `--state open`.

If your script only has a run ID, for example from a manual re-run, look up the commit first with `gh run view "$RUN_ID" --json headSha --jq .headSha` and then search for the pull request in the same way.
