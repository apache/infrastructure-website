Title: Move secrets into deployment environments
license: https://www.apache.org/licenses/LICENSE-2.0

This page explains how to keep the secrets your GitHub Actions workflows use in GitHub deployment environments instead of in repository or organization secrets. Each environment lists the branches that may use it. A job that runs on any other branch, or for a pull request, cannot read the environment's secrets at all.

A repository or organization secret is available to every workflow run in the repository, on any branch. Anyone who can push a branch can change a workflow on that branch and run it. An environment secret is only given to a job that names the environment and runs from a branch the environment allows. This is one of the changes listed in [Hardening your GitHub repositories](github-hardening.html).

<h2 id="why-safe">1. Why this is safe<a class="headerlink" href="#why-safe" title="Permanent link">&para;</a></h2>

After the move:

* A workflow changed on a feature branch, or in a pull request from a branch of the repository, cannot read the secret. Its job fails at the start with a message that the branch is not allowed to deploy to the environment.
* A job that does not name the environment does not get the secret, even on `main`. Only the jobs that need a credential see it, not every job of every workflow.
* A credential that publishes releases can need the approval of a named release manager before the job starts, and the person who started the run cannot approve it.
* Release branches that accept changes merged by their author alone can be left out of the publishing environment, so a credential is only reachable from branches where every change had a second review.

What still works as before:

* Scheduled runs, `workflow_run` runs and pushes to the allowed branches get the secret, under the same name. The steps that use it do not change.
* Pull requests from forks never received secrets, and still do not.
* Environments without required reviewers run unattended, so nightly jobs and notifications do not wait for anyone.

What it does not protect against: a change merged into an allowed branch runs with the secret, so the environment is only as strong as the review rules on those branches. See [Protect the default branch with rulesets](github-hardening-branch-rulesets.html). Environments also do not limit what a credential can do once a job has it; give each job the narrowest credential it needs, as described in [Remove unused secrets and narrow the rest](github-hardening-unused-secrets.html).

<h2 id="who">2. Who does what<a class="headerlink" href="#who" title="Permanent link">&para;</a></h2>

Projects cannot create, change or delete GitHub secrets themselves. The environments and the workflows are in your repository, so you change them in pull requests. Moving the secret is an Infra Jira ticket.

| Step | Done by | How |
| --- | --- | --- |
| 1. Find the jobs that use each secret | Project | Search the workflow files |
| 2. Declare the environment | Project | Pull request to `.asf.yaml` |
| 3. Run the jobs in the environment | Project | Pull request to the workflows |
| 4. Store the secret in the environment and delete the repository copy | ASF Infra | INFRA Jira ticket |
| 5. Check the result | Project | `gh api` calls below |

<h2 id="steps">3. Move a secret step by step<a class="headerlink" href="#steps" title="Permanent link">&para;</a></h2>

1. **Project:** Find the jobs that use the secret. List the secrets the repository can see, then search the workflows and local actions for each one:

    ```bash
    gh api repos/<owner>/<repo>/actions/secrets --jq '.secrets[].name'
    gh api repos/<owner>/<repo>/actions/organization-secrets --jq '.secrets[].name'
    grep -rn 'secrets\.SLACK_BOT_TOKEN' .github/
    ```

    The two `gh api` calls may need more access than a committer has. If they return 403, ask Infra for the list.

    Decide which branches each job needs to run from. A scheduled or `workflow_run` workflow always runs from the default branch. A release workflow usually runs from `main` and the release branches. A workflow started by pushing a tag runs from that tag, and a branch policy does not match a tag: add a policy with `type: tag` for it (for example `name: "v*"`). Group secrets that are used from the same branches into one environment, and keep publishing credentials in an environment of their own.

2. **Project:** Declare the environment in `.asf.yaml` on the default branch. List the allowed branches under `policies`, and set `wait_timer: 0` explicitly (the .asf.yaml README gives a different default than the tooling uses). Set `prevent_self_review: true` on every environment that has required reviewers. Required reviewers are `User` entries, at most six; never name a team (see [Avoid .asf.yaml settings that fail silently](github-hardening-asf-yaml-checks.html)). A notification environment that posts unattended, and a release environment that needs an approval:

    ```yaml
    github:
      environments:
        slack-notify:
          wait_timer: 0
          deployment_branch_policy:
            protected_branches: false
            policies:
              - name: main
                type: branch
              - name: "v*-stable"
                type: branch
        release:
          required_reviewers:
            - id: <github-username>
              type: User
            - id: <github-username>
              type: User
          prevent_self_review: true
          wait_timer: 0
          deployment_branch_policy:
            protected_branches: false
            policies:
              - name: main
                type: branch
              - name: "v*-stable"
                type: branch
    ```

    Only list branches whose changes need a reviewed pull request, with rules at least as strict as the default branch. If committers can merge their own pull requests to a branch, leave it out of an environment that publishes. Without a `deployment_branch_policy`, every branch can use the environment, so always set one. Merge the change and check that it was applied before going on (see section 4).

3. **Project:** Add `environment:` to each job that uses the secret, and read the secret only in the steps that need it, never in a top-level `env:` of the workflow:

    ```yaml
    name: "Nightly notification"
    on:
      schedule:
        - cron: "0 6 * * *"
      workflow_dispatch:
    permissions: {}
    jobs:
      notify:
        runs-on: ubuntu-latest
        environment: slack-notify
        permissions:
          contents: read
        steps:
          - name: "Post to Slack"
            uses: slackapi/slack-github-action@0bc3581177d9a0f8d555e07689384b376528e8fa  # v4.1.0
            with:
              method: chat.postMessage
              token: ${{ secrets.SLACK_BOT_TOKEN }}
              payload: |
                channel: "ci-notifications"
                text: "Nightly build finished"
    ```

    You can merge this before the secret moves, but only after step 2 is applied. A job that names an environment that does not exist yet can make GitHub create it, with no branch policy. Until the move, the job reads the repository secret; afterwards it reads the environment secret, which takes precedence over a repository or organization secret with the same name.

    A job that calls a reusable workflow cannot name an environment, so put `environment:` on the job inside the reusable workflow. Check that the secret actually arrives there after the move: the zizmor documentation reports that a reusable workflow may see an environment secret only when the caller passes `secrets: inherit`. If yours needs it, keep `secrets: inherit` on that one call and say why in a comment. If a job that also runs for pull requests or other branches posts or publishes something, move that step into a separate job that runs only on the allowed branches.

4. **ASF Infra:** Open an <a href="https://issues.apache.org/jira/browse/INFRA" target="_blank">INFRA Jira ticket</a> to store the secret in the environment and delete the repository copy. Infra adds the environment secret first and deletes the repository secret afterwards, so no run is left without it. For example:

    > Please move the GitHub Actions secret `SLACK_BOT_TOKEN` of `apache/<repo>` into the deployment environment `slack-notify`, which our `.asf.yaml` already declares: set it as an environment secret, then delete the repository secret. If `apache/<repo>` still has access to an organization secret it no longer uses (`<NAME>`), please remove the repository from that secret. Please also set `can_admins_bypass` to false on the environment, so its rules apply to administrators too.

    Never put a secret value in the ticket. If Infra does not already hold the value, send it by email as described in the [policy on sharing sensitive information with Infra](sensitive_info.html). A move is a good moment to rotate the credential, which gives Infra a new value at the same time.

5. **Project:** Check the result as described in the next section, and delete any step or input that still refers to a secret that was removed.

<h2 id="check">4. Check that it worked<a class="headerlink" href="#check" title="Permanent link">&para;</a></h2>

Read the environments and their branch policies back from the API, and compare them with `.asf.yaml`:

```bash
gh api repos/<owner>/<repo>/environments \
  --jq '.environments[] | {name, can_admins_bypass, rules: [.protection_rules[]?.type]}'
gh api repos/<owner>/<repo>/environments/slack-notify/deployment-branch-policies \
  --jq '.branch_policies[] | {name, type}'
```

In the first command's output, every environment that holds a secret lists `branch_policy` in its `rules`, and the second command lists only the branches you expect. A publishing environment also lists `required_reviewers`. `can_admins_bypass` is `false` where Infra set it; check it again after any later change to the environment in `.asf.yaml`, which may reset it, and ask Infra again if it is `true`. If an environment from `.asf.yaml` is missing, look for an "Error while running github feature" mail on your commits list.

Then check where the secret lives:

```bash
gh api repos/<owner>/<repo>/environments/slack-notify/secrets --jq '.secrets[].name'
gh api repos/<owner>/<repo>/actions/secrets --jq '.secrets[].name'
gh api repos/<owner>/<repo>/actions/organization-secrets --jq '.secrets[].name'
```

The secret is listed in the environment and no longer at the repository level. If these calls return 403, ask Infra to confirm. The same information is in **Settings → Environments** and **Settings → Secrets and variables → Actions** if you can open them. Finally, start the workflow with `workflow_dispatch` from a branch that is not allowed: the job stops before its first step.

<h2 id="examples">5. Examples<a class="headerlink" href="#examples" title="Permanent link">&para;</a></h2>

Apache Airflow moved its Slack and Docker Hub credentials into environments in a few small pull requests:

* <a href="https://github.com/apache/airflow/pull/78659" target="_blank">apache/airflow#78659</a>: reads the Slack token in the steps that post, instead of in the top-level `env:` of six workflows
* <a href="https://github.com/apache/airflow/pull/78660" target="_blank">apache/airflow#78660</a>: declares the `dockerhub-release`, `dockerhub-mirror` and `slack-notify` environments in `.asf.yaml`
* <a href="https://github.com/apache/airflow/pull/78661" target="_blank">apache/airflow#78661</a>: runs the jobs that post to Slack in the `slack-notify` environment, and moves posts out of jobs that also run for pull requests
* <a href="https://github.com/apache/airflow/pull/78707" target="_blank">apache/airflow#78707</a>: allows the release environment only on `main` and the `vX-Y-stable` branches, where every change needs a second committer
* <a href="https://github.com/apache/airflow/blob/main/.asf.yaml" target="_blank">apache/airflow `.asf.yaml`</a>: the environments, with a comment on each explaining its branches
* <a href="https://github.com/apache/airflow-ci-infra/blob/main/.asf.yaml" target="_blank">apache/airflow-ci-infra `.asf.yaml`</a>: environments with `User` reviewers and `prevent_self_review`

The `environments` settings are documented in the <a href="https://github.com/apache/infrastructure-asfyaml/blob/main/README.md#environments" target="_blank">.asf.yaml README</a>.
