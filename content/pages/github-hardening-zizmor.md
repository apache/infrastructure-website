Title: Check workflows with zizmor
license: https://www.apache.org/licenses/LICENSE-2.0

<a href="https://docs.zizmor.sh/" target="_blank">zizmor</a> is a static analysis tool for GitHub Actions workflows and actions. It finds the mistakes that make a workflow unsafe: values from an event interpolated into a shell script (template injection), tokens with more permissions than the job needs, checkouts that keep the token on disk, actions and images that are not pinned, and dangerous triggers. This page explains how to run it as a prek or pre-commit hook and as a required CI check, so that a workflow change with one of these problems cannot be merged.

The other workflow hardenings, such as [a read-only token](github-hardening-token-permissions.html) and [pinning](github-hardening-pinning.html), are easy to undo by accident in a later change. zizmor keeps them in place. This is one of the changes listed in [Hardening your GitHub repositories](github-hardening.html).

<h2 id="why-safe">1. Why this is safe<a class="headerlink" href="#why-safe" title="Permanent link">&para;</a></h2>

After the change:

* A pull request that adds an unpinned action, a `${{ github.event... }}` expression inside a `run:` block, a write permission at the top of a workflow, or a checkout without `persist-credentials: false` fails a required check (with zizmor's default settings, which fail on findings of any severity). It cannot be merged until the problem is fixed or a committer explicitly accepts it.
* Contributors see the same findings locally, from the hook, before they push.
* The check only reads the repository. It runs with a read-only token and no secrets, so it is safe to run on every pull request, including pull requests from forks.

Nothing a maintainer relies on stops working. zizmor does not change any file unless you ask it to (`--fix`). If a finding is a deliberate choice, you record that next to the line with an ignore comment that gives the reason, and the check passes.

What it does not protect against: zizmor reads workflow files, not the scripts and build tools they run, and it cannot tell whether a pinned action is trustworthy. It finds known patterns; a reviewer still has to read each workflow change.

<h2 id="steps">2. Steps<a class="headerlink" href="#steps" title="Permanent link">&para;</a></h2>

Who does what:

| Step | Done by | How |
| --- | --- | --- |
| 1. Run zizmor once and fix or accept the findings | Project | Locally, then a pull request |
| 2. Add the zizmor hook | Project | `.pre-commit-config.yaml` in a pull request |
| 3. Add a zizmor CI job | Project | Workflow in a pull request |
| 4. Make the job a required check | Project | `.asf.yaml` in a pull request |
| 5. Keep zizmor current | Project | Dependabot or `prek autoupdate` |

No step needs Infra.

1. **Project:** Run zizmor on the repository and deal with what it finds:

    ```bash
    uvx zizmor@1.33.1 .
    ```

    (or `pipx run --spec zizmor==1.33.1 zizmor .`). Fix what you can; the findings explain each problem and link to the <a href="https://docs.zizmor.sh/audits/" target="_blank">audit documentation</a>. Some findings have automatic fixes (`zizmor --fix .`; see <a href="https://docs.zizmor.sh/usage/#auto-fixing-results" target="_blank">auto-fixing results</a>). Where a finding is a deliberate choice, put an ignore comment with the reason on the line it reports:

    ```yaml
    on:
      workflow_run:  # zizmor: ignore[dangerous-triggers] runs default-branch code only, no PR input
    ```

    Use the comment rather than turning an audit off for the whole repository, so each exception is reviewed where it is. If you need repository-wide settings, put them in `.github/zizmor.yml`, where zizmor finds them on its own; see <a href="https://docs.zizmor.sh/configuration/" target="_blank">configuration</a>.

2. **Project:** Add the hook to `.pre-commit-config.yaml`, pinned to the commit of a release. It works with both <a href="https://github.com/j178/prek" target="_blank">prek</a> and pre-commit:

    ```yaml
    repos:
      - repo: https://github.com/zizmorcore/zizmor-pre-commit
        rev: c7d31dc612dffdd4d3b2f2b88b9660d3ab057ee8  # frozen: v1.33.1
        hooks:
          - id: zizmor
            files: ^\.github/(workflows|actions)/.*$
    ```

    `prek autoupdate --freeze` (or `pre-commit autoupdate --freeze`) writes a release's commit SHA with a `# frozen:` comment, as above. The `files:` line makes the hook run only when a workflow or action changes; without it, zizmor checks the whole repository on every commit.

3. **Project:** Add a workflow that runs zizmor on every pull request and on pushes to the default branch, with a read-only token:

    ```yaml
    name: "zizmor"
    on:
      push:
        branches: [main]
      pull_request:
    permissions: {}
    jobs:
      zizmor:
        name: "zizmor"
        runs-on: ubuntu-latest
        permissions:
          contents: read
        steps:
          - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1  # v7.0.1
            with:
              persist-credentials: false
          - name: "Run zizmor"
            run: pipx run --spec zizmor==1.33.1 zizmor --offline .
    ```

    Do not add `branches:` or `paths:` filters to `pull_request`. When a filter stops the workflow from starting, its required check never reports, and the pull request waits for it forever. A `paths:` filter does this to every pull request that does not touch a workflow.

    `--offline` skips the audits that call the GitHub API. (zizmor also runs offline when no `GH_TOKEN` is set, which is why the local hook needs no flag.) To run those audits too, such as `impostor-commit`, which checks that a pinned SHA really belongs to the action's repository, drop `--offline` and pass the token to the step. The job's `contents: read` is enough:

    ```yaml
          - name: "Run zizmor"
            env:
              GH_TOKEN: ${{ github.token }}
            run: pipx run --spec zizmor==1.33.1 zizmor .
    ```

    If the repository already runs its hooks in CI, as the `prek` workflow of apache/airflow-ci-infra does, the hook from step 2 already runs there and a separate job is optional.

    You can also use the <a href="https://github.com/zizmorcore/zizmor-action" target="_blank">zizmor action</a>, pinned to one of the commits on the ASF allow list. By default it uploads the results to code scanning, which needs `security-events: write`; set `advanced-security: false` to keep the job read-only and fail it on findings instead.

4. **Project:** Make the job a required status check on the default branch, so a pull request with findings cannot be merged. If your CI has a gate job that sums up the other jobs, add `zizmor` to the gate's `needs:`. If it has none, require the check by name: the job's `name:`, here `zizmor`. See [Require CI checks and use auto-merge safely](github-hardening-required-checks.html) for the `.asf.yaml` ruleset that requires it.

5. **Project:** Keep zizmor current. New releases add audits, so a newer version can report findings in workflows that passed before; update it in its own pull request. Dependabot's `pre-commit` ecosystem proposes new hook versions, as in apache/airflow-ci-infra, and `prek autoupdate --freeze` does the same by hand. Update the version in the CI job at the same time, so the hook and the check agree.

<h2 id="check">3. Check that it worked<a class="headerlink" href="#check" title="Permanent link">&para;</a></h2>

* Run the hook locally on every workflow: `prek run zizmor --all-files` (or `pre-commit run zizmor --all-files`). It passes on the default branch.
* Open a test pull request that adds `uses: actions/checkout@v4` to a workflow. The `zizmor` check fails with an `unpinned-uses` finding, and the merge button says that a required check has failed.
* In *Settings > Rules > Rulesets*, or with `gh api repos/<owner>/<repo>/rules/branches/main`, the default branch lists `zizmor` among its required status checks.

<h2 id="examples">4. Examples<a class="headerlink" href="#examples" title="Permanent link">&para;</a></h2>

* <a href="https://github.com/apache/airflow-client-python/pull/164" target="_blank">apache/airflow-client-python#164</a> added a `zizmor` job, pinned to an exact version and run offline, to <a href="https://github.com/apache/airflow-client-python/blob/main/.github/workflows/ci.yml" target="_blank">ci.yml</a>. The CI job in step 3 follows it.
* The <a href="https://github.com/apache/airflow/blob/main/.pre-commit-config.yaml" target="_blank">.pre-commit-config.yaml</a> of Apache Airflow runs the zizmor hook, pinned to a frozen SHA, on `.github/workflows` and `.github/actions`.
* <a href="https://github.com/apache/magpie/blob/main/.github/workflows/zizmor.yml" target="_blank">zizmor.yml</a> in Apache Magpie runs zizmor with online audits on every pull request, <a href="https://github.com/apache/magpie/blob/main/.github/workflows/labeler.yml" target="_blank">labeler.yml</a> shows an ignore comment with its reason, and its <a href="https://github.com/apache/magpie/blob/main/.asf.yaml" target="_blank">.asf.yaml</a> makes `zizmor` a required check.
* apache/airflow-ci-infra runs the hook from its <a href="https://github.com/apache/airflow-ci-infra/blob/main/.pre-commit-config.yaml" target="_blank">.pre-commit-config.yaml</a> in the <a href="https://github.com/apache/airflow-ci-infra/blob/main/.github/workflows/prek.yml" target="_blank">prek workflow</a>, which its <a href="https://github.com/apache/airflow-ci-infra/blob/main/.asf.yaml" target="_blank">.asf.yaml</a> requires on `main`.

Apache Magpie's <a href="https://github.com/apache/magpie/tree/main/plugins/magpie-repo-health/skills/workflow-security-audit" target="_blank">`workflow-security-audit`</a> skill runs zizmor on one repository, a list of repositories or a whole GitHub organization, and reports the findings grouped and prioritised, without changing anything.
