Title: Make the workflow token read-only
license: https://www.apache.org/licenses/LICENSE-2.0

Every workflow run gets a `GITHUB_TOKEN`, a credential for the repository that runs it. This page explains how to make that token read-only by default and give write access only to the jobs that need it. It also covers two related changes: keeping the token out of the working copy that `actions/checkout` leaves behind, and stopping GitHub Actions from creating and approving pull requests.

A token with write access can push commits, change releases, comment and label. If a step runs code you did not expect (a compromised action, a build script changed in a pull request, a dependency that runs code when it is installed), that code can use the token. A read-only token stops such code from changing the repository, its releases, issues and pull requests through the token.

This is one of the changes listed in [Hardening your GitHub repositories](github-hardening.html).

<h2 id="why-safe">1. Why this is safe<a class="headerlink" href="#why-safe" title="Permanent link">&para;</a></h2>

After the change:

* A job that builds or tests code gets a token that can only read the repository. A malicious pull request, or a compromised action in that job, cannot push to a branch, create a tag or release, or change issues and pull requests with it.
* The token is not stored for `git` after the checkout, so a later step cannot use it, and it cannot end up in a cache or an uploaded artifact.
* GitHub Actions cannot approve a pull request. A workflow that holds a write token cannot use it to supply the approval that your branch rules require before a merge.
* A new workflow that someone adds without a `permissions:` block gets a read-only token, not a write token.

Nothing stops working as long as every job declares the scopes it uses (step 2) and step 4 found no workflow that opens pull requests with `GITHUB_TOKEN`. Each job still gets every scope it declares: a job that comments on pull requests keeps `pull-requests: write`, a job that publishes keeps `contents: write` or `packages: write`. Pull requests from forks already get a read-only token, so they behave as before. The change makes each write scope visible in the workflow file, next to the job that uses it, where reviewers can see it.

What it does not protect against: a job that is granted a write scope can still misuse it if it runs untrusted code, and secrets passed to a job are not affected by the token permissions at all. Keep write scopes in small jobs that run only reviewed code, and see [Hardening your GitHub repositories](github-hardening.html) for the changes that protect secrets.

<h2 id="steps">2. Steps<a class="headerlink" href="#steps" title="Permanent link">&para;</a></h2>

Who does what:

| Step | Done by | How |
| --- | --- | --- |
| 1. Set `permissions: {}` at the top of each workflow | Project | Pull request |
| 2. Grant each job only the scopes it uses | Project | Pull request |
| 3. Add `persist-credentials: false` to every checkout | Project | Pull request |
| 4. Find workflows that open or approve pull requests | Project | Search the workflows |
| 5. Make the repository default read-only and stop Actions approving pull requests | ASF Infra | INFRA Jira ticket |

Steps 1 to 3 can go in one pull request.

1. **Project:** At the top level of every workflow file, set the token to no permissions at all:

    ```yaml
    permissions: {}
    ```

    `permissions: {}` at the top gives every job a token with no scopes unless the job asks for some. If most of your jobs only check out the repository, `contents: read` under a top-level `permissions:` (`permissions: {contents: read}`) is also fine; it is what <a href="https://github.com/apache/airflow-client-python/blob/main/.github/workflows/ci.yml" target="_blank">apache/airflow-client-python</a> uses.

2. **Project:** Give each job a `permissions:` block that lists only the scopes it uses, with a comment saying why:

    ```yaml
    name: "CI"
    on:
      # Runs only on main, so every job runs reviewed code.
      push:
        branches: [main]
    permissions: {}
    jobs:
      build:
        runs-on: ubuntu-latest
        permissions:
          contents: read          # check out the repository
        steps:
          - uses: actions/checkout@<sha>  # vX.Y.Z
            with:
              persist-credentials: false
          - run: ./scripts/build.sh

      label:
        runs-on: ubuntu-latest
        permissions:
          contents: read          # read .github/labeler.yml
          pull-requests: write    # label the pull requests merged by this push
          issues: write           # add the same labels to the linked issues
        steps:
          - uses: actions/checkout@<sha>  # vX.Y.Z
            with:
              persist-credentials: false
          - run: ./scripts/label.sh
            env:
              GH_TOKEN: ${{ github.token }}
    ```

    A job that lists `permissions:` gets exactly those scopes and nothing else, so a job that only checks out a public repository needs `contents: read` at most. Common scopes are `contents`, `pull-requests`, `issues`, `packages`, `actions`, `checks`, `statuses` and `id-token` (for [OIDC](github-hardening-oidc.html)). Keep jobs that need write scopes small, and do not run code from the pull request in them.

3. **Project:** Add `persist-credentials: false` to every `actions/checkout` step:

    ```yaml
    - uses: actions/checkout@<sha>  # vX.Y.Z
      with:
        persist-credentials: false
    ```

    By default `actions/checkout` stores the token for `git` to use: in `.git/config` before version 6, and from version 6 on in a file under the runner's temporary directory. Either way, every later step in the job can use it. With `persist-credentials: false` the token is not stored, and `git fetch` of a public repository still works. A job that has to push needs credentials; prefer creating the commit through the GitHub API with `gh api`, as the <a href="https://github.com/apache/magpie/blob/main/.github/workflows/bump-dev-version.yml" target="_blank">bump-dev-version.yml</a> workflow in Apache Magpie does, so the token is never stored on disk. Pin every action as described in [Pin actions, images and downloaded tools](github-hardening-pinning.html).

4. **Project:** Before asking Infra for step 5, check whether any workflow opens or approves pull requests with `GITHUB_TOKEN`:

    ```bash
    git grep -n -E 'gh pr (create|review)|/pulls([^a-z]|$)|pulls\.(create|createReview)|create-pull-request' .github/
    ```

    Also check the scripts that these workflows run, if they live outside `.github/`.

    GitHub has one setting for both creating and approving pull requests. If a workflow creates pull requests with `GITHUB_TOKEN` (an automated version bump, for example), turning the setting off stops it. Either change that workflow to push a branch and let a committer open the pull request, or ask Infra in step 5 to change only the default token permission and leave this setting on. Dependabot is not affected: it opens its pull requests with its own identity.

5. **ASF Infra:** Make the repository's default token read-only and stop GitHub Actions from creating and approving pull requests. These are repository settings under *Settings > Actions > General > Workflow permissions*. ASF projects do not have admin access to their repositories, and `.asf.yaml` has no key for these settings (see the <a href="https://github.com/apache/infrastructure-asfyaml" target="_blank">.asf.yaml documentation</a>), so open an INFRA Jira ticket with this text:

    > Please change the GitHub Actions workflow permissions of the repository apache/&lt;repo&gt;:
    >
    > * Set "Workflow permissions" to "Read repository contents and packages permissions" (`default_workflow_permissions: read`).
    > * Turn off "Allow GitHub Actions to create and approve pull requests" (`can_approve_pull_request_reviews: false`).
    >
    > Every workflow in the repository declares the permissions each job needs, so no workflow depends on the default. No workflow creates or approves pull requests with `GITHUB_TOKEN`.

    Leave out the second bullet and the last sentence if step 4 found a workflow you want to keep that creates pull requests.

<h2 id="check">3. Check that it worked<a class="headerlink" href="#check" title="Permanent link">&para;</a></h2>

Read the repository settings with the GitHub CLI:

```bash
gh api repos/apache/<repo>/actions/permissions/workflow
```

After Infra's change, the answer is:

```json
{"default_workflow_permissions":"read","can_approve_pull_request_reviews":false}
```

If `can_approve_pull_request_reviews` is still `true` because a workflow needs to create pull requests, that was your choice in step 4. If the call returns 403 or 404, your token cannot read the Actions settings of the repository; ask Infra to confirm the values in the ticket. The endpoint is described in the <a href="https://docs.github.com/rest/actions/permissions#get-default-workflow-permissions-for-a-repository" target="_blank">GitHub REST API documentation</a>.

To check the workflow files:

* Every file under `.github/workflows/` has a top-level `permissions:` key, and every job that needs to write has its own `permissions:` block.
* Every `actions/checkout` step has `persist-credentials: false`, except in a job that has to push with `git`.
* In the log of a run, the "Set up job" step lists the `GITHUB_TOKEN Permissions` the job received. A build job shows only `Contents: read` and `Metadata: read` (or only `Metadata: read`).

[Check workflows with zizmor](github-hardening-zizmor.html) finds the gaps for you: its `excessive-permissions` audit reports workflows and jobs that use the default permissions or grant broad ones, and its `artipacked` audit reports checkouts that keep the token.

<h2 id="examples">4. Examples<a class="headerlink" href="#examples" title="Permanent link">&para;</a></h2>

* <a href="https://github.com/apache/airflow-client-python/pull/164" target="_blank">apache/airflow-client-python#164</a> set `contents: read` under the top-level `permissions:` for the workflow token and added `persist-credentials: false` to the checkouts, in <a href="https://github.com/apache/airflow-client-python/blob/main/.github/workflows/ci.yml" target="_blank">ci.yml</a>.
* <a href="https://github.com/apache/magpie/blob/main/.github/workflows/labeler.yml" target="_blank">labeler.yml</a> in Apache Magpie: `permissions: {}` at the top level, and one job that lists `contents: read`, `pull-requests: write` and `issues: write`, each with a comment saying why.
* <a href="https://github.com/apache/magpie/blob/main/.github/workflows/bump-dev-version.yml" target="_blank">bump-dev-version.yml</a> in Apache Magpie: a job with `contents: write` that creates its commit through the GitHub API, so its checkout still uses `persist-credentials: false`. It also opens a pull request with `GITHUB_TOKEN`, so it needs "Allow GitHub Actions to create and approve pull requests" left on: the case described in step 4.
* <a href="https://github.com/apache/airflow-ci-infra/blob/main/.github/workflows/prek.yml" target="_blank">prek.yml</a> and <a href="https://github.com/apache/airflow-ci-infra/blob/main/.github/workflows/terraform-runs-on-flex.yml" target="_blank">terraform-runs-on-flex.yml</a> in apache/airflow-ci-infra: `permissions: {}` at the top level, `contents: read` per job, and `id-token: write` only on the jobs that log in to the cloud account.
