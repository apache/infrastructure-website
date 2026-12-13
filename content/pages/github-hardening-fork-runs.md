Title: Keep fork code out of privileged runs
license: https://www.apache.org/licenses/LICENSE-2.0

Code from a fork must never reach a job that holds credentials or runs on a self-hosted or cloud runner. This page shows three measures that keep it out: a check in each such job, a scheduled workflow that stops fork runs in repositories that never run CI for forks, and the setting that makes fork runs wait for a maintainer's approval.

A pull request from a fork can change any workflow file it runs, including the `if:` that should skip a job. The measures on this page work together so that such a change still never reaches a credential or a privileged runner. This is one of the changes listed in [Hardening your GitHub repositories](github-hardening.html).

The [GitHub Actions Policy](github-actions-policy.html) **MUST** be followed. In particular, you **MUST NOT** use `pull_request_target`. For pull requests from forks that need to comment, label or publish something, see [Replacing pull_request_target with workflow_run](github-actions-workflow-run.html).

<h2 id="why-safe">1. Why this is safe<a class="headerlink" href="#why-safe" title="Permanent link">&para;</a></h2>

After this change:

* A pull request from a fork never runs a job that logs in to a cloud account, reads a secret or runs on a self-hosted or cloud runner. The job-level `if:` skips it. GitHub already gives such a run no secrets and no OpenID Connect token; the guard also keeps it off privileged runners, which GitHub does not do for you.
* A pull request from a fork that edits a workflow to remove the guard still does not run at once. Its run waits for a maintainer's approval, because every contributor outside the apache GitHub organization needs one. In a repository that never runs CI for forks, a scheduled workflow removes that waiting run within minutes, so it does not wait for someone to approve it by mistake.
* A fork's own copy of the repository does not try to run your scheduled or push jobs, which would fail there without your credentials. The `github.repository` check skips them.
* Pull requests from forks are never closed automatically. The scheduled workflow only cancels or deletes workflow runs; deleting a run removes the run, not the pull request. It does not comment, label or close anything, and it never checks out or runs the fork's code.

What still works as before:

* Contributors still open pull requests from forks, and maintainers review and merge them as usual.
* Jobs that need no credentials can keep running for forks, on GitHub-hosted runners.
* Committers open pull requests from branches of the repository itself, and those get the full CI. To run the full CI on a contribution from a fork, a committer reviews the change and pushes it to a branch of the repository.

A job skipped by an `if:` counts as passed for a required status check, so a pull request from a fork can satisfy a required check without CI having run. Read the change before you merge it, or push it to a branch of the repository to get a full run. This change also does not protect against a maintainer who approves or re-runs a fork run on purpose, against code that a committer pushes to a branch of the repository, or against a pull request from an ASF committer's fork. ASF committers of any project are members of the apache GitHub organization, so their fork runs start without approval. The scheduled workflow cancels them within minutes, but they may already have run for those minutes.

<h2 id="steps">2. Set it up<a class="headerlink" href="#steps" title="Permanent link">&para;</a></h2>

First decide which kind of repository you have:

* **A repository that runs only its own branches.** Every job holds credentials or runs on a privileged runner, so nothing should run for forks at all. Infrastructure and publishing repositories are usually like this. Do every step below.
* **A repository that accepts CI runs for forks.** Most code repositories are like this. Do steps 1, 2 and 4, and guard only the jobs that hold credentials or run on self-hosted or cloud runners. Skip step 3: it would cancel the CI of every pull request from a fork.

<h3 id="who-does-what">Who does what<a class="headerlink" href="#who-does-what" title="Permanent link">&para;</a></h3>

| Step | Done by | How |
| --- | --- | --- |
| 1. Guard each privileged job | Project | Pull request changing the workflows |
| 2. Choose the runner for each job | Project | Pull request changing the workflows |
| 3. Cancel fork runs on a schedule | Project | Pull request adding one workflow |
| 4. Require approval for all external contributors | ASF Infra | INFRA Jira ticket, only if the repository does not use this setting already |

<h3 id="step-guard">Step 1. Guard each privileged job<a class="headerlink" href="#step-guard" title="Permanent link">&para;</a></h3>

**Project:** add a job-level `if:` to every job that holds credentials or runs on a self-hosted or cloud runner. GitHub has no workflow-level `if:`, so each job needs its own. Replace `apache/foo` with your repository:

```yaml
jobs:
  publish:
    # Never from a fork: neither in a fork's own repository nor for a pull request from one.
    if: >-
      github.repository == 'apache/foo' && (
        !github.event.pull_request ||
        github.event.pull_request.head.repo.full_name == github.repository)
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@<sha>  # vX.Y.Z
        with:
          persist-credentials: false
```

* `github.repository == 'apache/foo'` skips the job when the workflow runs in a fork's own repository, for example on a push or a schedule there.
* `github.event.pull_request.head.repo.full_name == github.repository` skips the job for a pull request whose branch lives in a fork. Checking `github.event.pull_request` instead of the event name also covers the other pull request events, such as `pull_request_review`.

A job that starts from `workflow_run` checks the run that triggered it instead:

```yaml
    if: >-
      github.repository == 'apache/foo' &&
      github.event.workflow_run.head_repository.full_name == github.repository
```

The guard is not the boundary on its own: a pull request from a fork can edit it away. Steps 3 and 4 cover that case.

<h3 id="step-runners">Step 2. Choose the runner for each job<a class="headerlink" href="#step-runners" title="Permanent link">&para;</a></h3>

**Project:** run every job that runs the code of a pull request before anyone has reviewed it on a GitHub-hosted runner. Use a self-hosted or cloud runner only for branches of the repository itself, or for jobs that wait for a review or an environment approval first. Write the reason next to `runs-on:`, so the next person who edits the job keeps the choice:

```yaml
  tests:
    # Runs the pull request's code, so a cloud runner only for branches of apache/foo;
    # pull requests from forks use a GitHub-hosted runner.
    runs-on: >-
      ${{ (!github.event.pull_request ||
      github.event.pull_request.head.repo.full_name == github.repository)
      && '<your self-hosted runner label>' || 'ubuntu-latest' }}
```

A self-hosted or cloud runner can keep files between jobs, and often has network access or cloud permissions that a GitHub-hosted runner does not. Code from a fork that runs there can reach them. ASF projects need Infra to set up self-hosted runners; see [Self-hosted runners](self-hosted-runners.html).

<h3 id="step-cancel">Step 3. Cancel fork runs on a schedule<a class="headerlink" href="#step-cancel" title="Permanent link">&para;</a></h3>

**Project:** in a repository that runs only its own branches, add this workflow as `.github/workflows/cancel-fork-runs.yml`, with your repository's name in the `if:`. A scheduled workflow always runs from the default branch, so a pull request cannot change what it does.

```yaml
# Cancels every unfinished workflow run whose code does not come from this repository: the runs
# of pull requests from forks. A run that waits for approval and cannot be cancelled is deleted
# instead. It only cancels or deletes runs; it never touches the pull requests themselves, and it
# never runs a fork's code.
name: Cancel fork runs

on:  # yamllint disable-line rule:truthy
  schedule:
    - cron: "*/5 * * * *"
  workflow_dispatch:

permissions: {}

concurrency:
  group: cancel-fork-runs

jobs:
  cancel:
    if: github.repository == 'apache/foo'
    runs-on: ubuntu-slim
    permissions:
      actions: write
    steps:
      - name: Cancel the unfinished runs from forks
        env:
          GH_TOKEN: ${{ github.token }}
          GH_REPO: ${{ github.repository }}
        run: |
          # Every state a run passes through before it completes, waiting for approval included.
          # A run whose head repository is gone (a deleted fork) has none, and is handled too.
          for status in action_required requested pending waiting queued in_progress; do
            gh api --paginate "repos/${GH_REPO}/actions/runs?status=${status}&per_page=100" \
              --jq ".workflow_runs[]
                | select(.head_repository.full_name != \"${GH_REPO}\")
                | [.id, \"${status}\", .event, (.head_repository.full_name // \"(deleted)\")] | @tsv"
          done | sort -u | while IFS=$'\t' read -r id status event head; do
            echo "Cancelling run ${id} (${status}, ${event} from ${head})"
            if gh run cancel "${id}"; then
              continue
            fi
            # GitHub reports a run waiting for approval as completed, so it may not be cancellable:
            # delete it, so nobody can approve it later. Such a run never started, so no log is
            # lost. Any other run that cannot be cancelled has finished since the listing: keep it
            # and its logs. The conclusion is read again, in case the run was approved and
            # finished in the meantime.
            if [[ "${status}" == "action_required" ]] \
              && [[ "$(gh api "repos/${GH_REPO}/actions/runs/${id}" --jq .conclusion)" == "action_required" ]]; then
              gh run delete "${id}" || echo "::warning::Could not cancel or delete run ${id}"
            else
              echo "::warning::Could not cancel run ${id}"
            fi
          done
```

GitHub reports a run waiting for approval as completed, so it may not be possible to cancel it; the workflow then deletes it. Such a run never started, so deleting it loses no log. A run that really ran is never deleted, so its log stays for you to read. Deleting a run removes the run, not the pull request: the contributor and the maintainers still see the pull request as before. The job has only `actions: write`, which it needs to cancel and delete runs. It reads run metadata from the API and checks out nothing. It runs on `ubuntu-slim` and takes seconds.

GitHub can start scheduled workflows late when it is busy, and turns them off in a public repository with no activity for 60 days. Check now and then that the workflow still runs (see section 3).

<h3 id="step-approval">Step 4. Require approval for all external contributors<a class="headerlink" href="#step-approval" title="Permanent link">&para;</a></h3>

**ASF Infra:** the setting under Settings, Actions, General, "Approval for running fork pull request workflows from contributors", must be "Require approval for all external contributors" (older GitHub pages call it "all outside collaborators"). It is the ASF default (see [Non-committer contributors and GitHub Actions](github-actions-policy.html#non-committers)), so most repositories already have it. Only repository administrators can see or change it, so if you are not sure, or if your project once asked for the "first-time contributors" option, open an INFRA Jira ticket:

> Please set "Approval for running fork pull request workflows from contributors" to "Require approval for all external contributors" for the repository apache/foo (Settings, Actions, General), or confirm that it is already set. The PMC wants every workflow run from an external contributor's fork to wait for a maintainer's approval.

<h2 id="check">3. Check that it works<a class="headerlink" href="#check" title="Permanent link">&para;</a></h2>

* On a pull request from a fork, the guarded jobs show as skipped, and the jobs that stay on GitHub-hosted runners run as before.
* In a repository with the scheduled workflow, no run from a fork stays unfinished for more than a few minutes. This lists the unfinished runs from forks, and should print nothing:

    ```bash
    for status in action_required requested pending waiting queued in_progress; do
      gh api "repos/apache/foo/actions/runs?status=${status}&per_page=100" \
        --jq '.workflow_runs[] | select(.head_repository.full_name != "apache/foo") | [.id, .event] | @tsv'
    done
    ```

* The scheduled workflow runs every few minutes and succeeds: `gh run list --repo apache/foo --workflow cancel-fork-runs.yml --limit 5`.
* A pull request from a fork by someone outside the apache GitHub organization (not an ASF committer) who has had pull requests merged before still shows "Approve and run workflows". If the runs start without approval, ask Infra to check step 4.

<h2 id="examples">4. Examples<a class="headerlink" href="#examples" title="Permanent link">&para;</a></h2>

Apache Airflow's CI infrastructure repository runs only its own branches:

* <a href="https://github.com/apache/airflow-ci-infra/blob/main/.github/workflows/cancel-fork-runs.yml" target="_blank">cancel-fork-runs.yml</a>: the scheduled workflow that cancels fork runs
* <a href="https://github.com/apache/airflow-ci-infra/blob/main/.github/workflows/terraform-runs-on-flex.yml" target="_blank">terraform-runs-on-flex.yml</a> and <a href="https://github.com/apache/airflow-ci-infra/blob/main/.github/workflows/prek.yml" target="_blank">prek.yml</a>: the job-level guards on repository and head repository
* <a href="https://github.com/apache/airflow-ci-infra/pull/112" target="_blank">apache/airflow-ci-infra#112</a>: the pull request that added both

Apache Airflow accepts CI runs for forks and chooses the runner per job:

* <a href="https://github.com/apache/airflow/blob/main/.github/workflows/codeql-analysis.yml" target="_blank">codeql-analysis.yml</a>: the `analyze` job runs on a cloud runner for branches of apache/airflow and on a GitHub-hosted runner for pull requests from forks, with the reason in a comment
