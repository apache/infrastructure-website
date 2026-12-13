Title: Use short-lived cloud credentials through OIDC
license: https://www.apache.org/licenses/LICENSE-2.0

This page explains how a GitHub Actions workflow can log in to a cloud account without a stored access key. For each job, GitHub can issue a signed OpenID Connect (OIDC) token that says which repository and which deployment environment the job runs in. The cloud checks that token and hands back temporary credentials that expire on their own after the job. The cloud accepts only tokens for your repository's chosen environment that were issued for it (the token's "audience"), so no other repository, branch or fork gets the credentials.

The examples use Amazon Web Services (AWS), which Apache Airflow uses. The same pattern works with Google Cloud and Azure; see [Other clouds](#other-clouds). This is one of the changes listed in [Hardening your GitHub repositories](github-hardening.html).

<h2 id="why-safe">1. Why this is safe<a class="headerlink" href="#why-safe" title="Permanent link">&para;</a></h2>

After this change:

* There is no long-lived cloud key in the repository's secrets, so there is nothing that a workflow, a log or a person could copy and use later.
* The credentials a job gets expire after the session duration you choose, an hour by default. They work only for what the role allows.
* A pull request from a fork gets no OIDC token at all, so it cannot request the credentials.
* A workflow on a branch that is not allowed to use the environment, a workflow in another repository, and a repository that is deleted and re-created under the same name all get a token the trust policy refuses.
* Each role does one job and can write only the resources that job writes, so credentials for one purpose cannot be used for another.

What still works as before: the workflow runs the same commands, and the cloud CLI and SDKs pick up the credentials from the environment as they did with stored keys. Nobody has to rotate a key any more.

This does not limit what a job can do with the credentials while they are valid: any step of a job that has `id-token: write` can request a token. Keep that job small, get the credentials only just before the steps that need them, and keep the role narrow.

<h2 id="steps">2. Set it up<a class="headerlink" href="#steps" title="Permanent link">&para;</a></h2>

<h3 id="who-does-what">Who does what<a class="headerlink" href="#who-does-what" title="Permanent link">&para;</a></h3>

These steps assume the project has its own cloud account, as Apache Airflow does. If your cloud resources are in an account that ASF Infra runs, talk to Infra first through an INFRA Jira ticket.

| Step | Done by | How |
| --- | --- | --- |
| 1. Declare a deployment environment | Project | Pull request changing `.asf.yaml` |
| 2. Check the environment before trusting it | Project | `gh api` |
| 3. Create the OIDC trust and the role | Project (the cloud account's administrators) | Terraform or OpenTofu, reviewed in a pull request, applied by an administrator |
| 4. Switch the workflow to the role | Project | Pull request changing the workflow |
| 5. Remove the stored keys | Project for the cloud key, ASF Infra for the GitHub secret | Cloud console or code; INFRA Jira ticket |

<h3 id="step-environment">Step 1. Declare a deployment environment<a class="headerlink" href="#step-environment" title="Permanent link">&para;</a></h3>

**Project:** declare one environment for each purpose in `.asf.yaml`, limited to the branch that holds reviewed code. The role will trust this environment and nothing else. Protect that branch with a ruleset that requires a reviewed pull request (see [Protect the default branch with rulesets](github-hardening-branch-rulesets.html)), because the role trusts whatever runs from it.

```yaml
github:
  environments:
    docs-live:
      wait_timer: 0
      deployment_branch_policy:
        protected_branches: false
        policies:
          - name: main
            type: branch
```

Add `required_reviewers` (as `User` entries, never teams) if each run should also wait for a person to approve it. A scheduled job that must run unattended cannot use an environment with required reviewers; it relies on the branch policy alone. See [Move secrets into deployment environments](github-hardening-environments.html) for more on environments.

<h3 id="step-check-environment">Step 2. Check the environment before trusting it<a class="headerlink" href="#step-check-environment" title="Permanent link">&para;</a></h3>

**Project:** after the `.asf.yaml` change is merged, check that the environment exists with its branch policy. GitHub creates an environment, with no protection, the first time any workflow run names it. If the role existed before the environment was protected, a pushed branch that names the environment would get the role.

```bash
gh api repos/apache/foo/environments/docs-live \
  --jq '{name: .name, rules: .protection_rules, policy: .deployment_branch_policy}'
gh api repos/apache/foo/environments/docs-live/deployment-branch-policies \
  --jq '[.branch_policies[].name]'
```

Expect `custom_branch_policies: true` and only `main`. Stop if either is missing.

<h3 id="step-trust">Step 3. Create the OIDC trust and the role<a class="headerlink" href="#step-trust" title="Permanent link">&para;</a></h3>

**Project:** the cloud account's administrators add the trust and the role as code (see [Manage CI cloud resources as code](github-hardening-infrastructure-as-code.html)), have the change reviewed, and apply it themselves, never from the workflow that will use the role. The account needs one OIDC identity provider for `https://token.actions.githubusercontent.com` with the audience `sts.amazonaws.com`; it is shared by every repository that uses the account. If the account has none yet, create it once, in the code that holds the account's shared resources:

```hcl
resource "aws_iam_openid_connect_provider" "github" {
  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
}
```

The example below only reads it.

The trust policy pins four things:

* the audience (`aud`), `sts.amazonaws.com`: the token was issued for AWS;
* the subject (`sub`), which names the repository and the environment the job runs in;
* the repository owner's numeric ID (`gh api orgs/apache --jq .id`, which is `47359`);
* the repository's numeric ID (`gh api repos/apache/foo --jq .id`).

The numeric IDs do not change when a repository is renamed, and a re-created repository gets a new one, so a different repository cannot match even if it takes the old name.

The subject comes in two forms. The default is `repo:apache/foo:environment:docs-live`. The immutable form, which repositories created after 15 July 2026 use and older ones can opt in to, also carries the IDs: `repo:apache@47359/foo@123456789:environment:docs-live`. See which one your repository emits with `gh api repos/apache/foo/actions/oidc/customization/sub`; the answer says whether the immutable form is in use. Trust both forms, as below, so the role keeps working if the format changes. Leave `github.oidc_subject` out of `.asf.yaml`: the tooling cannot set it at present and the failure repeats on every push; see [Avoid .asf.yaml settings that fail silently](github-hardening-asf-yaml-checks.html).

```hcl
locals {
  github_owner_id = "47359"
  repository_id   = "123456789" # gh api repos/apache/foo --jq .id
  subject_prefixes = [
    "repo:apache/foo",
    "repo:apache@${local.github_owner_id}/foo@${local.repository_id}",
  ]
}

# The account's GitHub OIDC provider, shared with other repositories, so only read here.
data "aws_iam_openid_connect_provider" "github" {
  url = "https://token.actions.githubusercontent.com"
}

data "aws_iam_policy_document" "docs_live_trust" {
  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [data.aws_iam_openid_connect_provider.github.arn]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:sub"
      values   = [for s in local.subject_prefixes : "${s}:environment:docs-live"]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:repository_owner_id"
      values   = [local.github_owner_id]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:repository_id"
      values   = [local.repository_id]
    }
  }
}

resource "aws_iam_role" "docs_live" {
  name               = "foo-docs-live"
  assume_role_policy = data.aws_iam_policy_document.docs_live_trust.json
  # Long enough for the longest job, and no longer. The workflow may not ask for more.
  max_session_duration = 3600
}

# Only what this job writes: list one prefix of one bucket, write objects under that prefix.
data "aws_iam_policy_document" "docs_live" {
  statement {
    actions   = ["s3:ListBucket"]
    resources = ["arn:aws:s3:::foo-docs-live"]
    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = ["docs/*"]
    }
  }
  statement {
    actions   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
    resources = ["arn:aws:s3:::foo-docs-live/docs/*"]
  }
}

resource "aws_iam_role_policy" "docs_live" {
  name   = "docs-sync"
  role   = aws_iam_role.docs_live.name
  policy = data.aws_iam_policy_document.docs_live.json
}
```

* Use `StringEquals` on the subject, not `StringLike` with a wildcard, so that exactly the named environment matches.
* Trust an environment, not a branch (`:ref:refs/heads/main`) or an event (`:pull_request`). Anyone who can push a branch controls the workflow file that branch runs; the environment's branch policy and reviewers are checked by GitHub, outside the repository's code.
* Create one role per purpose, each with the exact actions and resources it writes. Do not grant wildcard actions such as `s3:*` for writes.
* Set `max_session_duration` to cover the longest job. If a job needs more than an hour, raise it here first and apply it, then change the workflow in step 4: a workflow that asks for more than the role allows fails.

<h3 id="step-workflow">Step 4. Switch the workflow to the role<a class="headerlink" href="#step-workflow" title="Permanent link">&para;</a></h3>

**Project:** give `id-token: write` only to the job that logs in, run that job in the environment, and log in with the AWS action pinned to a full commit SHA. Put the login step just before the first step that uses the cloud, so that tool installs and checkouts run without credentials.

```yaml
permissions: {}

jobs:
  sync:
    if: github.repository == 'apache/foo'
    runs-on: ubuntu-latest
    # The role trusts only this environment, and the environment only main.
    environment: docs-live
    permissions:
      contents: read
      id-token: write   # assume the role through OIDC
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1  # v7.0.1
        with:
          persist-credentials: false
      # Install tools and prepare files here, before the job has any credentials.
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@dc15517bef6b1d2dbba9c6871a971c61ecfbc08e  # v6.3.2
        with:
          role-to-assume: arn:aws:iam::123456789012:role/foo-docs-live
          role-session-name: foo-docs-live-${{ github.run_id }}-${{ github.run_attempt }}
          aws-region: us-east-2
          # Must not exceed the role's max_session_duration.
          role-duration-seconds: 3600
      - run: aws s3 sync ./site/ s3://foo-docs-live/docs/ --delete
```

A session name with the run ID tells the runs apart in CloudTrail. Pull requests from forks get no OIDC token, and the environment's branch policy refuses their `refs/pull/...` ref. The `if:` only keeps the job from running in a fork's own copy of the repository: for a pull request, `github.repository` is still `apache/foo`. If the workflow also runs on `pull_request`, add `github.event.pull_request.head.repo.full_name == github.repository` to the `if:`, as described on [Keep fork code out of privileged runs](github-hardening-fork-runs.html).

<h3 id="step-remove-keys">Step 5. Remove the stored keys<a class="headerlink" href="#step-remove-keys" title="Permanent link">&para;</a></h3>

**Project:** once the workflow has run green with the role, delete the old access key of the cloud user the workflow used, and the user itself if nothing else uses it.

**ASF Infra:** projects cannot manage repository secrets themselves. Open an INFRA Jira ticket to remove the old secrets:

> Please delete the repository secrets AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY from apache/foo. The workflows now get short-lived AWS credentials through GitHub OIDC and no longer read these secrets. The access key behind them has already been deleted in AWS.

Use the secret names your repository actually has.

<h3 id="other-clouds">Other clouds<a class="headerlink" href="#other-clouds" title="Permanent link">&para;</a></h3>

The same steps apply elsewhere, with each provider's own objects:

* **Google Cloud:** a Workload Identity Federation pool with an OIDC provider for the same issuer, an `attribute_condition` on `assertion.repository_id` and `assertion.repository_owner_id`, and a service account that only the environment's subject may impersonate. Log in with `google-github-actions/auth`, pinned to a SHA.
* **Azure:** a federated identity credential on a user-assigned managed identity or an app registration, with the issuer, the exact subject and the audience `api://AzureADTokenExchange`. Log in with `azure/login`, pinned to a SHA.

<h2 id="check">3. Check that it works<a class="headerlink" href="#check" title="Permanent link">&para;</a></h2>

* The workflow run's "Configure AWS credentials" step succeeds, and the next steps reach the cloud.
* A run of the same workflow from another branch fails the job at once: GitHub reports that the branch is not allowed to deploy to the environment.
* A job that names the role but not the environment fails at the login step with "Not authorized to perform sts:AssumeRoleWithWebIdentity". That shows the trust policy refuses any subject but the environment's.
* The role's trust policy and session limit are what you expect:

    ```bash
    aws iam get-role --role-name foo-docs-live \
      --query 'Role.{trust: AssumeRolePolicyDocument, maxSession: MaxSessionDuration}'
    ```

* The cloud user the workflow used before has no access keys left: `aws iam list-access-keys --user-name <old CI user>` lists none.
* In CloudTrail, `AssumeRoleWithWebIdentity` events for the role carry your session names and nothing else.
* No workflow mentions the old secrets: `grep -rn 'AWS_SECRET_ACCESS_KEY' .github/` finds nothing.

<h2 id="examples">4. Examples<a class="headerlink" href="#examples" title="Permanent link">&para;</a></h2>

The roles of Apache Airflow's AWS account are kept in the CI infrastructure repository:

* <a href="https://github.com/apache/airflow-ci-infra/blob/main/terraform/runs-on-access/main.tf" target="_blank">terraform/runs-on-access/main.tf</a>: the shared trust policy, pinning audience, subject, owner ID and repository ID, and accepting both subject forms (its scheduled usage-report role, which only reads, trusts `ref:refs/heads/main` instead of an environment; prefer an environment, as in step 1)
* <a href="https://github.com/apache/airflow-ci-infra/blob/main/terraform/runs-on-access/airflow-site-archive.tf" target="_blank">terraform/runs-on-access/airflow-site-archive.tf</a>: one role per docs bucket, each trusting one environment of another repository, with a six-hour session limit
* <a href="https://github.com/apache/airflow-ci-infra/blob/main/terraform/runs-on-access/README.rst" target="_blank">terraform/runs-on-access/README.rst</a>: what each role may do, and the order in which environments and roles are created
* <a href="https://github.com/apache/airflow-ci-infra/blob/main/.github/workflows/terraform-runs-on-flex.yml" target="_blank">.github/workflows/terraform-runs-on-flex.yml</a>: `id-token: write` only on the jobs that log in, each in its own environment, with a SHA-pinned `aws-actions/configure-aws-credentials`
* <a href="https://github.com/apache/airflow-ci-infra/pull/105" target="_blank">apache/airflow-ci-infra#105</a> added the roles of the docs workflows, and <a href="https://github.com/apache/airflow-ci-infra/pull/110" target="_blank">apache/airflow-ci-infra#110</a> raised their session limit before the workflows asked for longer sessions

The workflows that use those roles:

* <a href="https://github.com/apache/airflow-site-archive/blob/main/.github/workflows/github-to-s3.yml" target="_blank">airflow-site-archive github-to-s3.yml</a>: gets the credentials just before the sync, in the bucket's environment
* <a href="https://github.com/apache/airflow-site-archive/pull/61" target="_blank">apache/airflow-site-archive#61</a> moved the login step after the tool installs and checkouts, and limited both docs environments to `main`; <a href="https://github.com/apache/airflow-site-archive/pull/62" target="_blank">apache/airflow-site-archive#62</a> set `role-duration-seconds` for long syncs
* <a href="https://github.com/apache/airflow/blob/main/.github/workflows/publish-artifacts-to-s3.yml" target="_blank">airflow publish-artifacts-to-s3.yml</a>: publishes documentation through the `airflow-docs-publish` role, in jobs that each run in an environment and alone hold `id-token: write`
