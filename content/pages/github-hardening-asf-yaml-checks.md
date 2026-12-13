Title: Avoid .asf.yaml settings that fail silently
license: https://www.apache.org/licenses/LICENSE-2.0

This page explains how to avoid `.asf.yaml` settings that are merged without any error but are never applied, or are applied only in part. The `.asf.yaml` tooling applies your GitHub settings after the change is merged, and reports errors by mail, not on the pull request. A setting that fails can leave a branch without the ruleset you meant to add, and nothing on GitHub tells you.

Three habits close this gap: a hook refuses the settings known to fail before they are merged, required check names are written to match the workflow jobs, and after each merge you check the mail and read the live settings back. This is one of the changes listed in [Hardening your GitHub repositories](github-hardening.html). For what `.asf.yaml` can do, see [Working with .asf.yaml](asf-yaml.html).

<h2 id="why-safe">1. Why this is safe<a class="headerlink" href="#why-safe" title="Permanent link">&para;</a></h2>

The settings below fail in ways that are easy to miss:

* **A team name.** The tooling cannot read secret teams. A `bypass_teams` entry in a ruleset, or an environment reviewer of type `Team`, fails with a 403 when the tooling looks the team up. That ends the run: no ruleset in the file is applied, nor any setting the tooling applies after it. A raw `bypass_actors` entry of type `Team` is passed to GitHub without a lookup, and is no safer. Name no teams at all.
* **`github.oidc_subject`.** At the time of writing, GitHub refuses the tooling's token (403) when it sets the OIDC subject claim template. The setting is never applied. Because the run then fails, the tooling does not record the file as applied, so every later push to the default branch runs it again and mails the same error. The settings applied before it, rulesets and environments included, still take effect.
* **A required status check that no job reports.** Check names are not validated. A misspelt name makes every pull request wait for a check that never comes. On the default branch, when the ruleset has no bypass, it also blocks the pull request that would fix `.asf.yaml`.

What changes:

* A teams entry is refused by a hook on the contributor's machine and in CI, before review.
* Rulesets bypass through the Write repository role, which the tooling can always apply. For an ASF repository these are the committers, the people the team would have named.
* After each merge, a missing ruleset or environment is noticed within minutes, not months later.

What still works as before: every ruleset, environment and setting you declare is applied, in the same order. Step 1 can widen who may bypass a ruleset: the Write role covers every committer, not only the members of a team. A ruleset that should bind everyone, such as one requiring a reviewed pull request or blocking force-pushes, uses no bypass at all. Nothing else in this page changes who can merge.

What it does not protect against: the hook only knows the settings listed here. Other mistakes still show only in the error mail and in the live settings, which is why step 5 below matters.

<h2 id="who">2. Who does what<a class="headerlink" href="#who" title="Permanent link">&para;</a></h2>

| Step | Done by | How |
| --- | --- | --- |
| 1. Bypass rulesets through the Write role | Project | Pull request to `.asf.yaml` |
| 2. Add the hook that refuses teams | Project | Pull request adding a script and a prek or pre-commit hook |
| 3. Leave `github.oidc_subject` unset | Project | Pull request to `.asf.yaml`, if it is set |
| 4. Match required check names to job names | Project | Pull request to `.asf.yaml` or the workflows |
| 5. After each merge, check the mail and the live settings | Project | commits@ list and `gh api` |
| 6. Fix what `.asf.yaml` cannot | ASF Infra | INFRA Jira ticket, only when needed |

<h2 id="steps">3. Steps<a class="headerlink" href="#steps" title="Permanent link">&para;</a></h2>

1. **Project:** Bypass rulesets through the Write repository role, never a team. The convenience syntax can only name teams as bypass actors, so write the ruleset as a raw payload with `actor_type: RepositoryRole` and `actor_id: 4` (Write: the people with write access). GitHub rulesets cannot name individual users as bypass actors. Environment reviewers are `User` entries:

    ```yaml
    github:
      rulesets:
        # Nobody may force-push or delete these branches, so no bypass at all.
        - name: "Protect main and release branches"
          target: branch
          enforcement: active
          conditions:
            ref_name:
              include:
                - "~DEFAULT_BRANCH"
                - "refs/heads/release/*"
              exclude: []
          bypass_actors: []
          rules:
            - type: deletion
            - type: non_fast_forward
        # Committers may merge when CI is broken for a reason the pull request does not cause.
        - name: "Require prek on main"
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
                  - context: "prek"
      environments:
        release:
          required_reviewers:
            - id: <github-username>
              type: User
          prevent_self_review: true
          wait_timer: 0
    ```

    A ruleset that nobody may bypass, such as the first one above or one requiring a reviewed pull request, uses `bypass_actors: []`. See [Protect the default branch with rulesets](github-hardening-branch-rulesets.html) for the full set.

2. **Project:** Add a hook that refuses teams in `.asf.yaml`. Copy the <a href="https://github.com/apache/airflow-ci-infra/blob/main/scripts/check_asf_yaml_no_teams.py" target="_blank">`check_asf_yaml_no_teams.py`</a> script into your repository's `scripts/` directory, make it executable, and add it to `.pre-commit-config.yaml` (prek reads the same file):

    ```yaml
    repos:
      - repo: local
        hooks:
          - id: check-asf-yaml-no-teams
            name: Refuse teams in .asf.yaml (the tooling cannot read secret teams)
            entry: scripts/check_asf_yaml_no_teams.py
            language: python
            additional_dependencies: ["pyyaml==6.0.3"]
            files: ^\.asf\.yaml$
            pass_filenames: false
    ```

    The script fails on `bypass_teams`, on a `Team` bypass actor and on a `Team` environment reviewer, and prints which ruleset or environment to fix. Run the hooks in CI as well, so a contributor without the hook installed is caught too. If your project has an `AGENTS.md` or contributor guide, record the rule there.

3. **Project:** Leave `github.oidc_subject` out of `.asf.yaml`. Cloud trust policies can match the default subject claim; pin the repository by its numeric owner and repository IDs in the trust policy instead (see [Use short-lived cloud credentials through OIDC](github-hardening-oidc.html#step-trust)). If the setting is already in your file, remove it in a pull request.

4. **Project:** Make every required status check name equal the name GitHub shows for the job that reports it. That is the job's `name:`, or its ID when it has no `name:`. A job in a matrix adds the matrix values in parentheses, for example `test (3.12, ubuntu-latest)`, and a job in a reusable workflow is shown as `<calling job> / <job>`. A job that reports the check:

    ```yaml
    jobs:
      prek:
        runs-on: ubuntu-slim
        permissions:
          contents: read
        steps:
          - uses: actions/checkout@<sha>
            with:
              persist-credentials: false
          # ... run the hooks ...
    ```

    and the ruleset that requires it:

    ```yaml
    rules:
      - type: required_status_checks
        parameters:
          strict_required_status_checks_policy: false
          required_status_checks:
            - context: "prek"
    ```

    Before you merge a new required check, open a pull request and copy the name from its checks list, or read it with `gh pr checks <number>`. When you rename a job, change the required check in the same pull request. If you can, first add the required check to a ruleset that targets a test branch, open a pull request against that branch, and confirm that the check is reported and passes.

5. **Project:** After each merge that changes `.asf.yaml`, check that it was applied. The tooling mails errors to the committer and to the project's commits list, with a subject such as "Error while running github feature from main:.asf.yaml". Look for that mail a few minutes after the merge, then read the live settings back (see section 4) and compare them with the file.

6. **ASF Infra:** Ask Infra only for what `.asf.yaml` cannot fix by itself. Open an <a href="https://issues.apache.org/jira/browse/INFRA" target="_blank">INFRA Jira ticket</a>:

    * A required check on the default branch blocks the change that would fix it: "The required status check `<name>` on `main` of `apache/<repo>` is not reported by any job, and it blocks our change to `.asf.yaml`. Please remove it from the branch protection of `main`; the corrected `.asf.yaml` follows in `<link to the pull request>`."
    * The error mail continues after you removed `oidc_subject`: "The github feature of `.asf.yaml` in `apache/<repo>` keeps failing on the OIDC subject claim, although `github.oidc_subject` is no longer in the file since `<commit>`. Please check why the error continues, and leave the repository on the default subject claim template."

<h2 id="check">4. Check that it worked<a class="headerlink" href="#check" title="Permanent link">&para;</a></h2>

Run the hook on the current file; it passes:

```bash
prek run check-asf-yaml-no-teams --all-files
```

After a merge, no "Error while running github feature" mail arrives for it, and the API shows what the file declares:

```bash
gh api repos/<owner>/<repo>/rulesets --jq '.[] | {id, name, enforcement}'
gh api repos/<owner>/<repo>/rules/branches/main \
  --jq '.[] | select(.type == "required_status_checks") | .parameters.required_status_checks[].context'
gh api repos/<owner>/<repo>/environments --jq '.environments[].name'
```

Every ruleset in `.asf.yaml` is listed by name, with `enforcement` set to `active`. The required checks on `main` are exactly the ones in the file, and each one appears among the checks of a recent pull request. Every environment in the file exists. `bypass_actors` is only shown to repository administrators; a committer can read `current_user_can_bypass` from `gh api repos/<owner>/<repo>/rulesets/<id>` instead. The same settings are in **Settings → Rules → Rulesets** and **Settings → Environments** if you can open them.

<h2 id="examples">5. Examples<a class="headerlink" href="#examples" title="Permanent link">&para;</a></h2>

* <a href="https://github.com/apache/airflow-ci-infra/pull/102" target="_blank">apache/airflow-ci-infra#102</a>: moves the ruleset bypass from a team to the Write repository role, and adds the hook that refuses teams
* <a href="https://github.com/apache/airflow-ci-infra/pull/111" target="_blank">apache/airflow-ci-infra#111</a>: removes `oidc_subject` from `.asf.yaml`
* <a href="https://github.com/apache/airflow-ci-infra/blob/main/.asf.yaml" target="_blank">apache/airflow-ci-infra `.asf.yaml`</a>: raw rulesets with the Write role as bypass, a required `prek` check, and `User` environment reviewers
* <a href="https://github.com/apache/airflow-ci-infra/blob/main/scripts/check_asf_yaml_no_teams.py" target="_blank">`scripts/check_asf_yaml_no_teams.py`</a> and the `check-asf-yaml-no-teams` hook in <a href="https://github.com/apache/airflow-ci-infra/blob/main/.pre-commit-config.yaml" target="_blank">`.pre-commit-config.yaml`</a>
* <a href="https://github.com/apache/airflow-ci-infra/blob/main/.github/workflows/prek.yml" target="_blank">`.github/workflows/prek.yml`</a>: the `prek` job whose name the ruleset requires
* <a href="https://github.com/apache/airflow-ci-infra/blob/main/AGENTS.md" target="_blank">apache/airflow-ci-infra `AGENTS.md`</a>: the "No teams in .asf.yaml" rule, and the reminder to check the mail after a merge

The settings themselves are documented in the <a href="https://github.com/apache/infrastructure-asfyaml/blob/main/README.md" target="_blank">.asf.yaml README</a>.
