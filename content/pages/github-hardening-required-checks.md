Title: Require CI checks and use auto-merge safely
license: https://www.apache.org/licenses/LICENSE-2.0

This page explains how to make a CI check required for merging into the default branch, and how to turn on auto-merge once that check is in place. A pull request then cannot be merged while CI is failing or has not run, and a maintainer can approve a pull request and let GitHub merge it when CI passes, without coming back to press the button.

Auto-merge merges a pull request as soon as all required reviews and all required status checks pass. Without a required check, the only thing auto-merge waits for is the approval, so it merges the pull request the moment it is approved, before CI has finished or even started. The required check is what makes auto-merge wait for CI. This is one of the changes listed in [Hardening your GitHub repositories](github-hardening.html).

<h2 id="why-safe">1. Why this is safe<a class="headerlink" href="#why-safe" title="Permanent link">&para;</a></h2>

After the change:

* A pull request whose CI failed, was cancelled, or has not reported yet cannot be merged through auto-merge. It cannot be merged through the merge button either, unless a committer deliberately bypasses the rule, and GitHub records that bypass.
* A pull request that removes or renames the gate job does not get around it: the required check then never reports, and the pull request stays blocked. A pull request runs its own copy of the workflows, though, so it can change what the gate job checks, or add another job with the same name that always passes. The required check does not stop that; the review does. Read every change under `.github/workflows/` in the diff before you approve.
* Auto-merge does not let anyone merge something that was not approved. It still needs the approvals the branch rules require. When the rules dismiss stale approvals and require approval of the last push (see [Protect the default branch with rulesets](github-hardening-branch-rulesets.html)), a commit pushed after the approval needs a new approval before auto-merge can complete.

What still works as before:

* Committers merge by hand exactly as before when CI is green.
* When CI is broken for a reason the pull request does not cause, a committer can still merge: the required checks live in a ruleset that the Write role can bypass, and GitHub records each bypass.
* The pull request branch does not have to be up to date with the default branch before merging, so one merge does not force every open pull request to rebase.

What it does not protect against: a test suite that does not test the change, and a reviewer who approves without reading. Required checks also say nothing about what CI does with credentials; see [Keep fork code out of privileged runs](github-hardening-fork-runs.html).

<h2 id="auto-merge">2. How auto-merge treats new pushes<a class="headerlink" href="#auto-merge" title="Permanent link">&para;</a></h2>

Auto-merge is set on a pull request, not on a commit. GitHub turns it off when someone without write access pushes to the pull request branch or changes its base branch. A push from someone with write access, such as a committer who is the author of the pull request, leaves it on. What auto-merge then merges is the head commit at the moment all requirements are met, so the approval rules decide whether a new commit needs a new review:

* With `dismiss_stale_reviews_on_push` and `require_last_push_approval` in the default branch ruleset, a new push dismisses the approval and asks for a new one, from someone other than the person who pushed. Auto-merge waits for it. This is the setting to use.
* Without them, an approval given to an earlier commit still counts, and auto-merge merges the new commit as soon as CI passes on it.

When you turn on auto-merge from the command line, pin it to the commit you reviewed:

```bash
gh pr merge <number> --auto --squash --match-head-commit <reviewed-sha>
```

Use `--merge` or `--rebase` instead of `--squash` if that is the merge method your repository allows. If the head has moved since you reviewed it, the command fails instead of turning on auto-merge for a commit you did not read. It only checks the head when you run it. If you need to push to a pull request that has auto-merge on and your repository does not require approval of the last push, turn auto-merge off first, and turn it on again after the new commit is reviewed:

```bash
gh pr view <number> --json autoMergeRequest,headRefOid
gh pr merge <number> --disable-auto
```

<h2 id="who">3. Who does what<a class="headerlink" href="#who" title="Permanent link">&para;</a></h2>

The workflows and `.asf.yaml` are in your repository, so every step is a pull request. Infra is only needed if a required check without a bypass blocks changes to `.asf.yaml` itself.

| Step | Done by | How |
| --- | --- | --- |
| 1. Add one gate job that sums up CI | Project | Pull request to the workflow |
| 2. Find the exact name of the gate check | Project | Pull request checks list or `gh api` |
| 3. Add the "Require CI checks" ruleset and turn on auto-merge | Project | Pull request to `.asf.yaml` |
| 4. Check the result | Project | `gh api` calls below |
| 5. Remove a required check that blocks `.asf.yaml` | ASF Infra | INFRA Jira ticket, only if needed |

<h2 id="steps">4. Set it up step by step<a class="headerlink" href="#steps" title="Permanent link">&para;</a></h2>

1. **Project:** Add one final job to your CI workflow that depends on every other job and fails when any of them failed or was cancelled. Require only this job. When you add, remove or split a job later, or change a matrix, you change the `needs:` list in the same pull request, and `.asf.yaml` stays as it is.

    ```yaml
    name: CI
    on:
      pull_request:
      push:
        branches: [main]
    permissions: {}
    concurrency:
      group: ci-${{ github.event.pull_request.number || github.ref }}
      # Cancel older runs of a pull request, but let every run on main finish.
      cancel-in-progress: ${{ github.event_name == 'pull_request' }}
    jobs:
      build:
        runs-on: ubuntu-latest
        permissions:
          contents: read
        steps:
          - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1  # v7.0.1
            with:
              persist-credentials: false
          - run: ./scripts/build.sh
      tests:
        runs-on: ubuntu-latest
        permissions:
          contents: read
        strategy:
          fail-fast: false
          matrix:
            python: ["3.12", "3.13"]
        steps:
          - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1  # v7.0.1
            with:
              persist-credentials: false
          - run: ./scripts/test.sh
            env:
              PYTHON_VERSION: ${{ matrix.python }}
      # The only check the ruleset requires. It runs even when a job it needs failed, and fails
      # itself, because GitHub treats a skipped required check as passed.
      ci-passed:
        name: "CI passed"
        if: always()
        needs: [build, tests]
        runs-on: ubuntu-slim
        permissions: {}
        steps:
          - name: "Fail if any needed job failed or was cancelled"
            env:
              RESULTS: ${{ join(needs.*.result, ' ') }}
            run: |
              echo "Results of the needed jobs: ${RESULTS}"
              for result in ${RESULTS}; do
                case "${result}" in
                  success|skipped) ;;
                  *) echo "::error::A needed job ended with '${result}'"; exit 1 ;;
                esac
              done
    ```

    Why it is built this way:

    * `if: always()` makes the gate run, and fail, when a job it needs failed. Without it, the gate is skipped, and a skipped required check counts as passed.
    * `cancelled` fails the gate. A job cancelled by a timeout must not count as a pass. When a new push cancels the previous run, the cancelled result belongs to the old commit. GitHub only looks at the checks of the newest commit, so it does not block the pull request.
    * `skipped` passes, so a job that your workflow skips on purpose with an `if:` (for example, docs-only changes) does not block the merge. If none of your jobs are ever skipped on purpose, remove `skipped` from the list.
    * List every job of the workflow in `needs:`, not only the last ones (except the jobs in the next point). A job that is skipped because a job it needs failed reports `skipped`, and the gate would let it pass.
    * Leave out of `needs:` the jobs whose result depends on something outside the pull request: a call to an external service, a label, a schedule, or a job that only runs on some events. They can fail or stay pending for reasons the pull request does not cause. Run them in a separate workflow that is not required.
    * Do not require a job from a workflow that has `paths:` or `branches:` filters. When it does not run, its check never reports, and the pull request waits for it forever. Put the filter inside the workflow, as a job `if:` that the gate treats as skipped, instead.

2. **Project:** Find the exact name of the check. A required check is matched by name, exactly, and `.asf.yaml` does not validate it. The name is:

    * the job's `name:`, or the job's key when it has no `name:` (`build` above);
    * for a job in a reusable workflow, `<calling job> / <job>`, for example `tests / tests-ok`;
    * for a matrix job, the name followed by the matrix values, for example `tests (3.12)`. Do not require these; require the gate.

    Open a pull request and read the names in its checks list, or ask the API for the check runs of a commit that the workflow ran on:

    ```bash
    gh api --paginate repos/apache/<repo>/commits/<sha>/check-runs --jq '.check_runs[].name'
    ```

3. **Project:** Add a ruleset that requires the gate on the default branch, and turn on auto-merge, in one pull request to `.asf.yaml`. Use the raw payload syntax, so the bypass is the Write repository role (`actor_type: RepositoryRole`, `actor_id: 4`) and not a team. Never name a team in `.asf.yaml` (see [Avoid .asf.yaml settings that fail silently](github-hardening-asf-yaml-checks.html)).

    ```yaml
    github:
      pull_requests:
        # Auto-merge waits for the checks the "Require CI checks" ruleset requires. Without a
        # required check it would merge as soon as the pull request is approved.
        allow_auto_merge: true
        allow_update_branch: true
      rulesets:
        # Committers (Write role) can bypass it to merge when CI is broken for a reason the pull
        # request does not cause. GitHub records every bypass.
        - name: "Require CI checks"
          target: branch
          enforcement: active
          conditions:
            ref_name:
              include:
                - "~DEFAULT_BRANCH"
              exclude: []
          bypass_actors:
            - actor_id: 4
              actor_type: RepositoryRole
              bypass_mode: always
          rules:
            - type: required_status_checks
              parameters:
                strict_required_status_checks_policy: false
                required_status_checks:
                  - context: "CI passed"
    ```

    Do not add `integration_id` to this check. GitHub can accept a required check only from one app (GitHub Actions has the ID 15368), but the `.asf.yaml` tooling passes `integration_id` to GitHub as text in this form, GitHub refuses it, and that ruleset and the ones after it in the file are not applied. Limiting the app would not stop a job in the pull request itself anyway, because GitHub Actions reports that job too.

    Keep the review rules in a separate ruleset with no bypass, as described in [Protect the default branch with rulesets](github-hardening-branch-rulesets.html), so the Write role can skip a broken CI but never the review. `allow_auto_merge` is a repository-wide setting: if pull requests also target release branches, add a ruleset with a required check for those branches too.

    Make sure the gate job is already on the default branch, and reporting, before you merge this pull request. A required check that never reports blocks every pull request until a committer bypasses it, and auto-merge never completes.

4. **Project:** After the merge, check that the ruleset was applied, as described in the next section, and check the commits mailing list for a message with the subject "Error while running github feature from main:.asf.yaml".

5. **ASF Infra (only if needed):** If you required a check with the classic `protected_branches` syntax, or in a ruleset without a bypass, and the name is wrong, no pull request can be merged, including the one that fixes `.asf.yaml`. Open an <a href="https://issues.apache.org/jira/browse/INFRA" target="_blank">INFRA Jira ticket</a> to remove it. For example:

    > The required status check `<name>` on the default branch of `apache/<repo>` does not match any job in our workflows, so no pull request can be merged, including the fix to `.asf.yaml`. Please remove the required check `<name>` from `<the ruleset name, or classic branch protection on main>`. We will declare the correct check in `.asf.yaml` afterwards.

<h2 id="check">5. Check that it worked<a class="headerlink" href="#check" title="Permanent link">&para;</a></h2>

Show the rules that apply to the default branch (replace `<default-branch>` with its name, for example `main`). The output should list a `required_status_checks` rule whose `required_status_checks` contains exactly the name of your gate job:

```bash
gh api repos/apache/<repo>/rules/branches/<default-branch>
```

Check that auto-merge is allowed for the repository:

```bash
gh api repos/apache/<repo> --jq .allow_auto_merge
```

If this prints `null`, your token may not be allowed to see the setting; check instead that **Enable auto-merge** appears on an open pull request.

Then open a pull request and look at its checks list: the gate is marked **Required**. Before CI finishes, the merge box says that required checks are expected or in progress, and **Enable auto-merge** is offered. A check marked "Expected — Waiting for status to be reported" that never starts means the name in `.asf.yaml` does not match any job.

<h2 id="examples">6. Examples<a class="headerlink" href="#examples" title="Permanent link">&para;</a></h2>

* <a href="https://github.com/apache/airflow-client-python/pull/166" target="_blank">apache/airflow-client-python#166</a> turns on auto-merge and adds a "Require CI checks" ruleset on `main`, with the Write role as bypass. Its <a href="https://github.com/apache/airflow-client-python/blob/main/.asf.yaml" target="_blank">`.asf.yaml`</a> requires `build` and `Check workflows with zizmor`, the names of the two jobs in <a href="https://github.com/apache/airflow-client-python/blob/main/.github/workflows/ci.yml" target="_blank">`ci.yml`</a> (one by its key, one by its `name:`).
* <a href="https://github.com/apache/magpie/blob/main/.github/workflows/tests.yml" target="_blank">apache/magpie `tests.yml`</a> has a `tests-ok` gate over a pytest matrix, with `if: always()`, that accepts `skipped` only for a confirmed empty selection. Its <a href="https://github.com/apache/magpie/blob/main/.asf.yaml" target="_blank">`.asf.yaml`</a> requires it as `tests / tests-ok`, because `ci.yml` calls `tests.yml` as a reusable workflow.
* <a href="https://github.com/apache/airflow/blob/main/.github/workflows/ci-amd.yml" target="_blank">apache/airflow `ci-amd.yml`</a> has a `CI passed` job that needs every other job of a large CI workflow, and <a href="https://github.com/apache/airflow/blob/main/.asf.yaml" target="_blank">apache/airflow `.asf.yaml`</a> requires it on `main` and on the release branches.
* <a href="https://github.com/apache/airflow-ci-infra/blob/main/.asf.yaml" target="_blank">apache/airflow-ci-infra `.asf.yaml`</a> requires the `prek` job in a ruleset the Write role can bypass, next to a reviewed pull request ruleset with no bypass, and turns on auto-merge.
