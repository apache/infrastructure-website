Title: Group dependency updates and add a cooldown
license: https://www.apache.org/licenses/LICENSE-2.0

This page explains how to set up Dependabot so that it proposes one grouped pull request per ecosystem, waits several days after a release before proposing it, and batches security updates the same way. It also covers the GitHub Actions ecosystem, which keeps pinned actions current, and turning on Dependabot alerts.

Many compromised package releases are found and withdrawn within days of being published. An update that is proposed the moment a version appears can bring such a release into your repository before anyone has noticed it. A cooldown leaves that time to the rest of the ecosystem. Grouping keeps the number of pull requests, and of CI runs, small enough that each one gets a real review. This is one of the changes listed in [Hardening your GitHub repositories](github-hardening.html).

The [Dependabot](dependabot.html) page explains the configuration itself: [ecosystems](dependabot.html#ecosystems), [schedules and groups](dependabot.html#update-schedule), [grouped security updates](dependabot.html#group-security-updates), [cooldown](dependabot.html#cooldown) and [a full example](dependabot.html#full-example). This page adds what makes it a hardening and how to check it.

<h2 id="why-safe">1. Why this is safe<a class="headerlink" href="#why-safe" title="Permanent link">&para;</a></h2>

After the change:

* A version published a few hours ago is never proposed. Dependabot proposes it only after the cooldown, by which time a compromised release has often been found and withdrawn.
* Each ecosystem produces one version update pull request per schedule, instead of one per dependency. Reviewers see one change to read, and the shared GitHub Actions runners see one CI run.
* Security updates are batched into one pull request per ecosystem, so a burst of advisories does not turn into dozens of pull requests and CI runs.
* Pinned actions (see [Pin actions, images and downloaded tools](github-hardening-pinning.html)) are kept current by the `github-actions` ecosystem, which updates the commit SHA and the version comment together.

What still works as before:

* Security updates are not delayed: the cooldown applies to version updates only.
* Dependabot pull requests are reviewed and merged like any other, and run the same CI.
* You can still update a dependency by hand at any time, or leave a dependency out of a group to review it on its own.

What it does not protect against: a compromised release that nobody notices during the cooldown, and a dependency added or updated by hand in a pull request. Review dependency changes in pull requests as well (see the optional step 4 below).

<h2 id="who">2. Who does what<a class="headerlink" href="#who" title="Permanent link">&para;</a></h2>

The Dependabot configuration, the workflows and `.asf.yaml` are in your repository, so every step is a pull request. No Infra ticket is needed unless the `.asf.yaml` settings do not apply.

| Step | Done by | How |
| --- | --- | --- |
| 1. List the ecosystems the repository uses | Project | Look at the manifest and lock files |
| 2. Group updates and add a cooldown | Project | Pull request to `.github/dependabot.yml` |
| 3. Turn on Dependabot alerts and security updates | Project | Pull request to `.asf.yaml` |
| 4. Optionally review dependency changes in pull requests | Project | Pull request adding a workflow |
| 5. Check the result | Project | **Insights → Dependency graph** and `gh api` calls below |
| 6. Fix settings that do not apply | ASF Infra | INFRA Jira ticket, only if needed |

<h2 id="steps">3. Set it up step by step<a class="headerlink" href="#steps" title="Permanent link">&para;</a></h2>

1. **Project:** List the ecosystems the repository uses, using the [table on the Dependabot page](dependabot.html#ecosystems). Always include `github-actions` when the repository has workflows: the [GitHub Actions Policy](github-actions-policy.html#dependencies) requires automatic updates for actions (Dependabot's `github-actions` ecosystem, or Renovate). Include `docker` for `Dockerfile`s, `pre-commit` for `.pre-commit-config.yaml` (not in that table; the value is `pre-commit`), and every language ecosystem with a lock file.

2. **Project:** In `.github/dependabot.yml`, give each ecosystem a `cooldown`, one group for version updates and one group with `applies-to: security-updates`:

    ```yaml
    version: 2
    updates:
      - package-ecosystem: "github-actions"
        directory: "/"
        schedule:
          interval: "weekly"
        cooldown:
          default-days: 7
        groups:
          github-actions-updates:
            patterns:
              - "*"
          github-actions-security-updates:
            applies-to: security-updates
            patterns:
              - "*"

      - package-ecosystem: "uv"
        directory: "/"
        schedule:
          interval: "weekly"
        cooldown:
          default-days: 7
          semver-major-days: 14
          # Packages your own project publishes: no reason to wait for them.
          exclude:
            - "apache-<project>*"
        groups:
          uv-dependency-updates:
            patterns:
              - "*"
          uv-security-updates:
            applies-to: security-updates
            patterns:
              - "*"
    ```

    About the `cooldown` keys:

    * `default-days` is the number of days Dependabot waits after a release before it proposes it. Use at least four days, or seven if you run zizmor with its default settings. Without a `cooldown`, Dependabot waits three days by default; set it explicitly so the value is visible and reviewed. `zizmor`'s `dependabot-cooldown` audit (see [Check workflows with zizmor](github-hardening-zizmor.html)) flags values below seven days; to accept four, set `rules.dependabot-cooldown.config.days: 4` in your `zizmor.yml`.
    * `semver-major-days`, `semver-minor-days` and `semver-patch-days` set a different wait per kind of update. They work only for ecosystems with semantic versions, such as `npm`, `pip`, `uv`, `maven`, `gradle`, `gomod` and `cargo`. Do not use them for `github-actions`, `docker`, `pre-commit` or `terraform`: they do not apply there, and an entry Dependabot cannot accept produces no updates at all (see section 4 for where such errors show).
    * `include` and `exclude` take lists of dependency names, with `*` wildcards, to apply the cooldown to only some dependencies or to leave some out. `exclude` wins over `include`.

    Dependabot raises security updates only against the default branch. An entry with `target-branch` for a release branch therefore needs no security group.

3. **Project:** Turn on Dependabot alerts and Dependabot security updates in `.asf.yaml`. Grouped security updates need both:

    ```yaml
    github:
      dependabot_alerts: true
      dependabot_updates: true
    ```

    `dependabot_updates` turns on the automatic security update pull requests. Version updates are controlled by `.github/dependabot.yml` alone. After the merge, check the commits mailing list for a message with the subject "Error while running github feature from main:.asf.yaml".

4. **Project (optional):** Review the dependency changes of every pull request, including changes made by hand, with `actions/dependency-review-action`. It compares the dependency graph of the pull request with its base, and fails when the pull request adds a dependency, or changes one to a version, with a known vulnerability at or above the severity you set:

    ```yaml
    name: Dependency review
    on:
      pull_request:
    permissions: {}
    jobs:
      dependency-review:
        runs-on: ubuntu-slim
        permissions:
          contents: read
        steps:
          - name: Review dependency changes
            uses: actions/dependency-review-action@bbc44d14a204704ccc493733616cd1e93a0321ec  # v5.0.1
            with:
              fail-on-severity: high
    ```

    The action reads the pull request's manifests through the GitHub API, so it does not need a checkout.

5. **Project:** Check the result as described in the next section.

6. **ASF Infra (only if needed):** If Dependabot alerts or security updates stay off after the `.asf.yaml` change is merged, open an <a href="https://issues.apache.org/jira/browse/INFRA" target="_blank">INFRA Jira ticket</a>. For example:

    > `.asf.yaml` on the default branch of `apache/<repo>` sets `dependabot_alerts: true` and `dependabot_updates: true` since commit `<sha>`, but Dependabot alerts are still reported as disabled for the repository. Could you check why the setting was not applied, or turn on Dependabot alerts and Dependabot security updates for `apache/<repo>`?

<h2 id="check">4. Check that it worked<a class="headerlink" href="#check" title="Permanent link">&para;</a></h2>

Open **Insights → Dependency graph → Dependabot** in the repository. Each entry of `dependabot.yml` is listed with the time of its last check. An entry that Dependabot rejected shows an error there, and produces no pull requests at all, so look at it after every change to the file.

Check that Dependabot alerts are on. With alerts on, this call returns a list (possibly empty); with alerts off, it fails with a message that Dependabot alerts are disabled. People with write access can read the alerts:

```bash
gh api 'repos/apache/<repo>/dependabot/alerts?per_page=1'
```

List the open Dependabot pull requests. After a scheduled run you should see at most one version update pull request per entry in `dependabot.yml` (per ecosystem, directory and target branch):

```bash
gh pr list --repo apache/<repo> --author 'app/dependabot'
```

Run `zizmor` on the configuration to check the cooldown:

```bash
zizmor .github/dependabot.yml
```

<h2 id="examples">5. Examples<a class="headerlink" href="#examples" title="Permanent link">&para;</a></h2>

* <a href="https://github.com/apache/airflow-client-python/pull/165" target="_blank">apache/airflow-client-python#165</a> adds weekly version updates for GitHub Actions and the `uv` lock file, each in one group, grouped security updates, and a four-day cooldown. The result is the repository's <a href="https://github.com/apache/airflow-client-python/blob/main/.github/dependabot.yml" target="_blank">`.github/dependabot.yml`</a>.
* <a href="https://github.com/apache/airflow/blob/main/.github/dependabot.yml" target="_blank">apache/airflow `.github/dependabot.yml`</a> groups version and security updates for many ecosystems and directories, with a four-day cooldown, and adds entries with `target-branch` for a release branch.
* <a href="https://github.com/apache/magpie/blob/main/.github/dependabot.yml" target="_blank">apache/magpie `.github/dependabot.yml`</a> uses a seven-day cooldown, with the `semver-*` keys for `npm` and `uv` only, and keeps one dependency out of the main group so it gets a pull request of its own.
* <a href="https://github.com/apache/airflow/blob/main/.github/workflows/dependency-review.yml" target="_blank">apache/airflow `dependency-review.yml`</a> runs `actions/dependency-review-action` on pull requests that change a manifest or lock file.
