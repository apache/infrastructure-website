Title: Remove unused secrets and narrow the rest
license: https://www.apache.org/licenses/LICENSE-2.0

This page explains how to review the secrets your GitHub Actions workflows can read, delete the ones nothing uses any more, and give each remaining job the narrowest credential that does its work. It also gives a short checklist for rotating a credential.

Secrets tend to outlive the jobs that needed them. A service the project stopped using can still hold a token, and a job that only downloads images can still hold a token that can push them. Each of these is a credential that can do more than the project needs. This is one of the changes listed in [Hardening your GitHub repositories](github-hardening.html).

<h2 id="why-safe">1. Why this is safe<a class="headerlink" href="#why-safe" title="Permanent link">&para;</a></h2>

After the review:

* A deleted secret cannot be read by any workflow, on any branch. A service that no longer receives a token cannot act for the project.
* A job with a read-only credential cannot publish, overwrite or delete anything with it, even if the job runs code it should not.
* A secret passed only to the step that uses it is not in the environment of the other steps and jobs, so it is not shown or passed on by accident. Steps of one job share the runner, so a separate job is the stronger isolation for a credential that matters.
* Every remaining secret has a known purpose and owner, so it can be rotated quickly when needed.

What still works as before: every job that uses a secret keeps it, under the same name. Only secrets that no workflow references are deleted, and a read-only token replaces a write token only in jobs that never write.

What it does not protect against: a job still has full use of the credentials it keeps. Keep those in [deployment environments](github-hardening-environments.html), so that only reviewed branches can reach them.

<h2 id="who">2. Who does what<a class="headerlink" href="#who" title="Permanent link">&para;</a></h2>

Projects cannot create, change or delete GitHub secrets themselves, and organization secrets are managed by Infra. The workflows are in your repository, so you change them in pull requests.

| Step | Done by | How |
| --- | --- | --- |
| 1. List the secrets the repository can see | Project | `gh api` calls below |
| 2. Find where each secret is used | Project | Search the workflow files |
| 3. Remove unused services and their steps | Project | Pull request to the workflows |
| 4. Delete unused secrets | ASF Infra | INFRA Jira ticket |
| 5. Read secrets only in the steps that use them | Project | Pull request to the workflows |
| 6. Give read-only jobs a read-only credential | ASF Infra, then Project | INFRA Jira ticket, then a pull request |
| 7. Record what each secret is for | Project | Pull request to the documentation |

<h2 id="steps">3. Review the secrets step by step<a class="headerlink" href="#steps" title="Permanent link">&para;</a></h2>

1. **Project:** List the secrets the repository can see. Only the names are returned, never the values:

    ```bash
    gh api repos/<owner>/<repo>/actions/secrets --jq '.secrets[].name'
    gh api repos/<owner>/<repo>/actions/organization-secrets --jq '.secrets[].name'
    gh api repos/<owner>/<repo>/environments --jq '.environments[].name'
    gh api repos/<owner>/<repo>/environments/<environment>/secrets --jq '.secrets[].name'
    ```

    Repository and environment secrets are set for your repository alone. Organization secrets are shared with other repositories; Infra decides which repositories can see each one. `GITHUB_TOKEN` is not a stored secret and is not listed. Dependabot secrets are kept separately and are not listed either; ask Infra if you need them reviewed. The `gh api` calls may need more access than a committer has; if they return 403, ask Infra for the list.

2. **Project:** Find where each secret is used, in the workflows and in local actions:

    ```bash
    grep -rhoE 'secrets\.[A-Za-z0-9_]+' .github/ | sort -u
    grep -rn 'secrets: inherit' .github/
    grep -rnE 'secrets\[|toJSON\(secrets\)' .github/
    ```

    The first search finds the usual `secrets.NAME`. The last one finds secrets read by a computed name or all at once, which the first misses. A secret that the API lists, that none of these searches finds on any active branch, and that is not passed on with `secrets: inherit`, is unused. Check the release branches too, not only the default branch.

    `secrets: inherit` passes every secret to a reusable workflow. Replace it with the secrets that workflow uses, so the review stays complete. The exception is a reusable workflow that reads environment secrets: it may need `secrets: inherit` (see [Move secrets into deployment environments](github-hardening-environments.html)).

    Also look at each third-party action or service that receives a token (a coverage service, a registry, a chat service). Check that the project still uses what it sends there, for example that the service still shows recent uploads.

3. **Project:** Remove the steps, actions and configuration of each service the project no longer uses, in a pull request. After it is merged, nothing references the secret any more.

4. **ASF Infra:** Open an <a href="https://issues.apache.org/jira/browse/INFRA" target="_blank">INFRA Jira ticket</a> to delete the unused secrets. For example:

    > Please delete the GitHub Actions secret `CODECOV_TOKEN` of `apache/<repo>`; no workflow uses it since `<link to the merged pull request>`. Please also remove `apache/<repo>` from the organization secret `<NAME>`, which none of our workflows use.

    Ask the service to revoke the token too, or revoke it yourself if the project manages the account there.

5. **Project:** Read each remaining secret only in the step that needs it. A secret in the top-level `env:` of a workflow is visible to every step of every job in it; pass it in the step's `with:` or `env:` instead. (The `environment:` line is explained in [Move secrets into deployment environments](github-hardening-environments.html).)

    ```yaml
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

6. **ASF Infra:** Give a read-only credential to each job that only reads. A job that mirrors images from Docker Hub to another registry only pulls from Docker Hub, so it needs a token with the read-only scope, not the read and write token the release job pushes with. Open an INFRA Jira ticket, for example:

    > Please create a read-only (pull-only) Docker Hub access token for the account `apache/<repo>` uses, and store it as `DOCKERHUB_READ_TOKEN` in the `dockerhub-mirror` environment of `apache/<repo>`. It is used by the `mirror` job of `.github/workflows/<workflow>.yml`, which only pulls images.

    If your project manages the account at the service itself, create the token there and send the value to Infra as described in the [policy on sharing sensitive information with Infra](sensitive_info.html); never put it in the ticket.

    **Project:** Then switch the job to the new secret in a pull request:

    ```yaml
    permissions: {}
    jobs:
      mirror:
        runs-on: ubuntu-latest
        environment: dockerhub-mirror
        permissions:
          contents: read
          packages: write   # push the mirrored images to ghcr.io
        steps:
          - name: "Log in to Docker Hub with a read-only token"
            env:
              DOCKERHUB_USER: ${{ secrets.DOCKERHUB_USER }}
              DOCKERHUB_READ_TOKEN: ${{ secrets.DOCKERHUB_READ_TOKEN }}
            run: echo "${DOCKERHUB_READ_TOKEN}" | docker login -u "${DOCKERHUB_USER}" --password-stdin
    ```

    When no job uses the write token from that environment any more, ask Infra to delete it there.

7. **Project:** Record each secret in the project's documentation: its name, the service, what it can do (read, write, publish), the jobs that use it, and who manages the account at the service. Add a line whenever a workflow starts using a new secret or service, and remove it with the secret.

<h2 id="rotation">4. Rotate a credential<a class="headerlink" href="#rotation" title="Permanent link">&para;</a></h2>

Rotate a credential on a schedule, when someone who had access to it leaves, or whenever it may have been seen by someone who should not have it:

1. **Project:** create a new credential at the service. For an account that Infra manages, ask Infra to do it in the ticket of the next step.
2. **ASF Infra:** store the new value under the same secret name, then revoke the old credential. Open an INFRA Jira ticket such as "Please replace the value of the GitHub Actions secret `<NAME>` in the `<environment>` environment of `apache/<repo>` with a new credential, and revoke the old one at `<service>`", and send the new value as described in the [policy on sharing sensitive information with Infra](sensitive_info.html). If the project manages the account, revoke the old credential yourself once the new one is stored.
3. **Project:** review the service's access or audit log for use of the old credential between the time it was issued and the time it was revoked. For credentials that act on GitHub, ask Infra to review the organization audit log.
4. **Project:** delete the workflow run logs and artifacts that may contain the credential. Do this after the review, so the logs are still there if the review needs them. GitHub masks secret values in logs, but not a value that a step encoded or split. Delete a run with `gh run delete <run-id>`.
5. **Project:** confirm that the old credential no longer works: make one request with it and check that the service rejects it.

<h2 id="check">5. Check that it worked<a class="headerlink" href="#check" title="Permanent link">&para;</a></h2>

Run the commands of step 1 again. Every secret listed is referenced by a workflow and recorded in the documentation, and no deleted secret appears. For an environment, compare its secrets with the jobs that name it:

```bash
gh api repos/<owner>/<repo>/environments/<environment>/secrets --jq '.secrets[].name'
grep -rnE 'environment:|name: <environment>' .github/workflows/
```

Check each match: a job can name its environment on one line (`environment: <environment>`) or on two (`environment:` followed by `name: <environment>`).

Then run each changed workflow once, for example with `workflow_dispatch` on the default branch if the workflow has that trigger, and check that the jobs with read-only credentials still pass.

<h2 id="examples">6. Examples<a class="headerlink" href="#examples" title="Permanent link">&para;</a></h2>

* <a href="https://github.com/apache/airflow/pull/78658" target="_blank">apache/airflow#78658</a>: removes an upload to a coverage service that had stopped receiving data, together with the step that passed it a token and the service's configuration
* <a href="https://github.com/apache/airflow/pull/78659" target="_blank">apache/airflow#78659</a>: reads the Slack token in the steps that post, instead of in the top-level `env:` of six workflows

For moving the remaining secrets into environments, see [Move secrets into deployment environments](github-hardening-environments.html).
