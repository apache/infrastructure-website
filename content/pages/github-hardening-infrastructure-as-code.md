Title: Manage CI cloud resources as code
license: https://www.apache.org/licenses/LICENSE-2.0

This page explains how to keep the cloud resources your CI depends on (the trust between GitHub and the cloud, the roles workflows use, runners, storage, the infrastructure state itself) in Terraform or OpenTofu code in a repository. Every change is then a reviewed pull request, a plan shows what it will do before anything happens, and the live account can be compared with the code at any time.

A few words used below: Terraform, and OpenTofu, its open-source fork, read code that describes cloud resources. They show a *plan* of the changes they would make, then *apply* it. They record what they created in a *state* file, and download plugins called *providers* for each cloud. A *lock file* records the exact provider versions and their checksums.

The code is split in two layers. The access layer holds the trust and the roles; an administrator applies it by hand. The workload layer holds everything else; a workflow plans and applies it, with separate identities for plan and apply. This is one of the changes listed in [Hardening your GitHub repositories](github-hardening.html).

<h2 id="why-safe">1. Why this is safe<a class="headerlink" href="#why-safe" title="Permanent link">&para;</a></h2>

After this change:

* Nobody changes the CI's cloud resources by clicking in a console or running a command on their own machine without a review. A change is a pull request, and its plan is the review material.
* The workflow that applies the workload layer cannot widen its own permissions. Its role, the trust that lets it log in, and the limit on every role it creates live in the access layer, which the workflow never applies.
* A pull request's plan runs only after a reviewer approves it, and it uses a read-only role that cannot change the state or read secrets. An apply runs only on the default branch, after a second approval by someone other than the person who started the run. It applies exactly the plan saved earlier in the same run.
* Providers come from their registry and must match the checksums in the committed lock file, so a run uses the provider versions that were reviewed.
* The state is in a remote, encrypted, locked and versioned backend, so two applies cannot run at once and an earlier state can be restored.

What still works as before: maintainers make changes the way they make any other change, through pull requests. An administrator can still run the access layer from their own machine, and Terraform or OpenTofu works on Linux and macOS alike, because the lock files hold checksums for both.

This does not stop a reviewer from approving a plan or an apply they have not read. Approving the plan runs the pull request's code with cloud credentials, so read the whole diff first. It also does not cover cloud resources nobody has put in the code yet.

<h2 id="steps">2. Set it up<a class="headerlink" href="#steps" title="Permanent link">&para;</a></h2>

These steps assume the project has its own cloud account, as Apache Airflow does for its CI runners. If your cloud resources are in an account that ASF Infra runs, talk to Infra first through an INFRA Jira ticket.

<h3 id="who-does-what">Who does what<a class="headerlink" href="#who-does-what" title="Permanent link">&para;</a></h3>

| Step | Done by | How |
| --- | --- | --- |
| 1. Split the code into an access layer and a workload layer | Project | Pull request |
| 2. Pin providers and commit lock files for every platform | Project | Pull request, checked by prek hooks |
| 3. Keep the state in a remote backend | Project (the cloud account's administrators) | Backend configuration in the pull request, bucket created once |
| 4. Declare the plan and apply environments | Project | Pull request changing `.asf.yaml` |
| 5. Create the plan and apply identities | Project (the cloud account's administrators) | Access layer, applied by hand after review |
| 6. Add the plan and apply workflow | Project | Pull request |
| 7. Plan on a schedule to show drift | Project | Pull request (workflow, `.asf.yaml`, access layer) |

<h3 id="step-layers">Step 1. Split the code into two layers<a class="headerlink" href="#step-layers" title="Permanent link">&para;</a></h3>

**Project:** keep each layer in its own directory with its own state:

```text
terraform/
  access/      # OIDC trust, plan and apply roles, roles of other workflows; applied by an administrator
  workload/    # runners, storage, everything else CI uses; applied by the workflow
```

The access layer is small and changes rarely. Apply it before any workflow change that relies on it. How to write its trust policies is on [Use short-lived cloud credentials through OIDC](github-hardening-oidc.html).

<h3 id="step-lock">Step 2. Pin providers and commit lock files for every platform<a class="headerlink" href="#step-lock" title="Permanent link">&para;</a></h3>

**Project:** pin the tool and provider versions in each module:

```hcl
terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.45"
    }
  }
  # S3-native state locking (use_lockfile) needs 1.11 or later.
  required_version = ">= 1.11.0"
}
```

Commit each module's `.terraform.lock.hcl`. A plain `terraform init` records the full checksums of the platform it runs on only, so a lock file made on a Mac may be rejected on the Linux CI runners, and the other way round. Generate it for all of them whenever you add a module, add a provider or change a provider version:

```bash
cd terraform/<module>
terraform init -backend=false
terraform providers lock -platform=linux_amd64 -platform=darwin_arm64 -platform=darwin_amd64
```

The workflows run `terraform init -lockfile=readonly`, which refuses a provider that does not match the lock file. With OpenTofu use `tofu` for each command; one module uses one tool, because the two download providers from different registries.

Two prek or pre-commit hooks help reviewers:

* a hook that checks every lock file covers all three platforms, and regenerates it where `terraform` is installed;
* a hook that refuses providers outside an allowlist, and refuses configuration blocks such as `data "external"` and `provisioner`, which run any program during plan or apply.

Write down the lock-file rule in `AGENTS.md` or your contributor guide, so people and coding agents follow it.

To make Terraform install providers from the registry only, and never from a directory committed with a change, point `TF_CLI_CONFIG_FILE` in the workflow at a file with:

```hcl
provider_installation {
  direct {}
}
```

<h3 id="step-state">Step 3. Keep the state in a remote backend<a class="headerlink" href="#step-state" title="Permanent link">&para;</a></h3>

**Project:** the cloud account's administrators create a bucket for the state once, with versioning and encryption turned on and public access blocked. Each module gets its own key in it:

```hcl
terraform {
  backend "s3" {
    region       = "us-east-2"
    bucket       = "foo-ci-tfstate"
    key          = "tf-state/workload.tfstate"
    encrypt      = true
    use_lockfile = true
  }
}
```

`use_lockfile` makes Terraform take a lock object next to the state, so two applies cannot run at once. Only the apply role may write the state and its lock; the plan role may read its own module's state and nothing else in the bucket. With OpenTofu you can also turn on client-side state encryption.

<h3 id="step-environments">Step 4. Declare the plan and apply environments<a class="headerlink" href="#step-environments" title="Permanent link">&para;</a></h3>

**Project:** declare two environments in `.asf.yaml`. Each needs required reviewers, listed as `User` entries (never teams), and `prevent_self_review: true`, so the person who started a run cannot approve it. Only the apply environment is limited to the default branch, because pull requests plan from their own branches:

```yaml
github:
  environments:
    cloud-plan:
      required_reviewers:
        - id: <github-user-1>
          type: User
        - id: <github-user-2>
          type: User
      wait_timer: 0
      prevent_self_review: true
    cloud-apply:
      required_reviewers:
        - id: <github-user-1>
          type: User
        - id: <github-user-2>
          type: User
      wait_timer: 0
      prevent_self_review: true
      deployment_branch_policy:
        protected_branches: false
        policies:
          - name: main
            type: branch
```

Make the same people code owners of `terraform/`, `.github/`, `scripts/`, `.pre-commit-config.yaml` and `.asf.yaml`, and require a code owner's review in the default branch's ruleset (see [Protect the default branch with rulesets](github-hardening-branch-rulesets.html)). Otherwise any two committers could merge a change that removes the environments' reviewers, and the roles would then admit runs that nobody approved.

After the merge, check that both environments exist with their protection rules (`gh api repos/apache/foo/environments/cloud-plan`) before step 5. GitHub creates a missing environment, unprotected, the first time a run names it.

<h3 id="step-identities">Step 5. Create the plan and apply identities<a class="headerlink" href="#step-identities" title="Permanent link">&para;</a></h3>

**Project:** in the access layer, create two roles, and have an administrator apply the layer by hand after review:

* The **plan** role trusts only the `cloud-plan` environment. It gets read-only access, with denies on top that keep secret values, other state files and instance user data out of reach. It cannot write the state or take the lock.
* The **apply** role trusts only the `cloud-apply` environment. It may write the resource types of the workload layer and the workload state, and nothing in the access layer: not its own role or trust, not other states.
* If the workload layer creates IAM roles, as runner stacks usually do, the apply role may create them only with a permissions boundary that the access layer defines, and may not remove or change that boundary. Otherwise it could create a role with more rights than its own and hand that role to a service it starts.

Both trust policies pin the audience, the environment's subject and the numeric owner and repository IDs; see [Use short-lived cloud credentials through OIDC](github-hardening-oidc.html#step-trust). Neither trusts a branch or `pull_request` subject: anyone who can push a branch controls the workflow that branch runs.

<h3 id="step-workflow">Step 6. Add the plan and apply workflow<a class="headerlink" href="#step-workflow" title="Permanent link">&para;</a></h3>

**Project:** add a workflow that checks the code without credentials, plans in `cloud-plan`, and on the default branch applies the saved plan in `cloud-apply`:

```yaml
name: Terraform (workload)

on:  # yamllint disable-line rule:truthy
  pull_request:
    paths:
      - "terraform/workload/**"
      - "scripts/terraform_*.py"
      - ".github/workflows/terraform-workload.yml"
      - ".github/terraform.tfrc"
  push:
    branches: [main]
    paths:
      - "terraform/workload/**"
      - "scripts/terraform_*.py"
      - ".github/workflows/terraform-workload.yml"
      - ".github/terraform.tfrc"

permissions: {}

concurrency:
  group: terraform-workload-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

env:
  TF_IN_AUTOMATION: "true"
  TF_INPUT: "false"
  TF_CLI_CONFIG_FILE: ${{ github.workspace }}/.github/terraform.tfrc
  # No AWS config files: a credential_process line in one runs any program.
  AWS_CONFIG_FILE: /dev/null
  AWS_SHARED_CREDENTIALS_FILE: /dev/null

jobs:
  check:
    # Never from a fork.
    if: >-
      github.repository == 'apache/foo' && (
        github.event_name != 'pull_request' ||
        github.event.pull_request.head.repo.full_name == github.repository)
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1  # v7.0.1
        with:
          persist-credentials: false
      - uses: hashicorp/setup-terraform@dfe3c3f87815947d99a8997f908cb6525fc44e9e  # v4.0.1
        with:
          terraform_version: 1.16.2
          terraform_wrapper: false
      # Your provider allowlist check, for example the script linked under Examples.
      - run: python3 scripts/terraform_provider_allowlist.py --terraform terraform/workload/main.tf

  plan:
    needs: check
    # Never from a fork (a pull request from one gets no OIDC token anyway).
    if: >-
      github.repository == 'apache/foo' && (
        github.event_name != 'pull_request' ||
        github.event.pull_request.head.repo.full_name == github.repository)
    runs-on: ubuntu-latest
    # Required reviewers; the plan role trusts this environment only.
    environment: cloud-plan
    permissions:
      contents: read
      id-token: write
    defaults:
      run:
        working-directory: terraform/workload
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1  # v7.0.1
        with:
          persist-credentials: false
      - uses: aws-actions/configure-aws-credentials@dc15517bef6b1d2dbba9c6871a971c61ecfbc08e  # v6.3.2
        with:
          role-to-assume: arn:aws:iam::123456789012:role/foo-terraform-plan
          role-session-name: terraform-plan-${{ github.run_id }}-${{ github.run_attempt }}
          aws-region: us-east-2
      - uses: hashicorp/setup-terraform@dfe3c3f87815947d99a8997f908cb6525fc44e9e  # v4.0.1
        with:
          terraform_version: 1.16.2
          terraform_wrapper: false
      - run: rm -rf .terraform terraform.d && terraform init -lockfile=readonly
      # The plan role cannot write the lock; apply takes it and refuses a stale plan.
      - run: terraform plan -lock=false -out=workload.tfplan
      - if: github.event_name == 'push'
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9  # v7.0.2
        with:
          name: workload-tfplan
          path: terraform/workload/workload.tfplan
          retention-days: 7

  apply:
    needs: plan
    if: github.repository == 'apache/foo' && github.event_name == 'push'
    runs-on: ubuntu-latest
    # Main only, required reviewers, self-review prevented; the apply role trusts this environment only.
    environment: cloud-apply
    permissions:
      contents: read
      id-token: write
    defaults:
      run:
        working-directory: terraform/workload
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1  # v7.0.1
        with:
          persist-credentials: false
      - uses: aws-actions/configure-aws-credentials@dc15517bef6b1d2dbba9c6871a971c61ecfbc08e  # v6.3.2
        with:
          role-to-assume: arn:aws:iam::123456789012:role/foo-terraform-apply
          role-session-name: terraform-apply-${{ github.run_id }}-${{ github.run_attempt }}
          aws-region: us-east-2
      - uses: hashicorp/setup-terraform@dfe3c3f87815947d99a8997f908cb6525fc44e9e  # v4.0.1
        with:
          terraform_version: 1.16.2
          terraform_wrapper: false
      - run: rm -rf .terraform terraform.d && terraform init -lockfile=readonly
      - uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333  # v8.0.2
        with:
          name: workload-tfplan
          path: terraform/workload
      - run: terraform apply workload.tfplan
```

* The `check` job runs the provider allowlist with no credentials and no environment, so its result is on the pull request before anyone approves the plan. It runs the pull request's own copy of the script and the workflow, so a pull request can change what it checks. The check is only as trustworthy as the code-owner review of `scripts/`, `.github/` and `.pre-commit-config.yaml`; it helps a reviewer, and is not a gate on its own.
* Before approving `cloud-plan`, check that the run is for the pull request's current head commit and read the whole diff, not only `terraform/`: the plan runs that commit's code with the plan role.
* The apply job downloads the plan saved by the plan job of the same run and applies exactly that. If the state changed in between, `terraform apply` refuses the stale plan.
* A saved plan file can hold sensitive values in clear text, and anyone who can see the repository can download a run's artifacts; for a public repository, that is anyone. Keep secret values out of the workload layer, and keep `retention-days` short.

<h3 id="step-drift">Step 7. Plan on a schedule to show drift<a class="headerlink" href="#step-drift" title="Permanent link">&para;</a></h3>

**Project:** add a scheduled job that runs a read-only plan of the default branch and fails when the live account differs from the code. A scheduled run has nobody to approve it, so give it its own environment, `cloud-drift`. Declare it in `.asf.yaml` like `cloud-apply` (limited to `main`) but without `required_reviewers`, and in the access layer add `...:environment:cloud-drift` to the subjects the read-only plan role trusts. Then add the workflow:

```yaml
name: Terraform drift (workload)

on:  # yamllint disable-line rule:truthy
  schedule:
    - cron: "17 5 * * 1"
  workflow_dispatch:

permissions: {}

env:
  TF_IN_AUTOMATION: "true"
  TF_INPUT: "false"
  TF_CLI_CONFIG_FILE: ${{ github.workspace }}/.github/terraform.tfrc
  AWS_CONFIG_FILE: /dev/null
  AWS_SHARED_CREDENTIALS_FILE: /dev/null

jobs:
  drift:
    if: github.repository == 'apache/foo'
    runs-on: ubuntu-latest
    # Main only, no reviewers; trusted by the read-only plan role.
    environment: cloud-drift
    permissions:
      contents: read
      id-token: write
    defaults:
      run:
        working-directory: terraform/workload
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1  # v7.0.1
        with:
          persist-credentials: false
      - uses: aws-actions/configure-aws-credentials@dc15517bef6b1d2dbba9c6871a971c61ecfbc08e  # v6.3.2
        with:
          role-to-assume: arn:aws:iam::123456789012:role/foo-terraform-plan
          role-session-name: terraform-drift-${{ github.run_id }}-${{ github.run_attempt }}
          aws-region: us-east-2
      - uses: hashicorp/setup-terraform@dfe3c3f87815947d99a8997f908cb6525fc44e9e  # v4.0.1
        with:
          terraform_version: 1.16.2
          terraform_wrapper: false
      - run: rm -rf .terraform terraform.d && terraform init -lockfile=readonly
      - run: terraform plan -lock=false -detailed-exitcode
```

`-detailed-exitcode` exits with 2 when there are changes, so the run fails and shows them. It applies nothing.

<h2 id="check">3. Check that it works<a class="headerlink" href="#check" title="Permanent link">&para;</a></h2>

* Each lock file holds one `h1:` checksum per platform for each provider: `grep -c 'h1:' terraform/*/.terraform.lock.hcl` shows, for each file, three times the number of providers (3 for a module that uses only `hashicorp/aws`).
* `prek run --all-files` passes, with the lock-file and provider allowlist hooks among the hooks it runs.
* Both environments have their rules: `gh api repos/apache/foo/environments/cloud-apply --jq '{rules: .protection_rules, policy: .deployment_branch_policy}'` shows a `required_reviewers` rule with `prevent_self_review: true` and a custom branch policy; `gh api repos/apache/foo/environments/cloud-apply/deployment-branch-policies --jq '[.branch_policies[].name]'` shows only `main`.
* A pull request that changes the workload layer gets a plan run that waits for approval, and after approval prints the plan. A push to `main` gets a plan that waits for approval, and then an apply that waits for a second approval.
* The state bucket has versioning turned on: `aws s3api get-bucket-versioning --bucket foo-ci-tfstate` shows `"Status": "Enabled"`.
* The scheduled drift run is green when nobody has changed the account by hand.

<h2 id="examples">4. Examples<a class="headerlink" href="#examples" title="Permanent link">&para;</a></h2>

Apache Airflow runs its CI runners on AWS from the CI infrastructure repository:

* <a href="https://github.com/apache/airflow-ci-infra/tree/main/terraform/runs-on-access" target="_blank">terraform/runs-on-access</a>: the access layer, with the plan and apply roles and their guardrails, applied by hand by an account administrator from its own state key
* <a href="https://github.com/apache/airflow-ci-infra/tree/main/terraform/runs-on-flex" target="_blank">terraform/runs-on-flex</a>: the workload layer, applied by the workflow, with its S3 backend in <a href="https://github.com/apache/airflow-ci-infra/blob/main/terraform/runs-on-flex/state.tf" target="_blank">state.tf</a> and its <a href="https://github.com/apache/airflow-ci-infra/blob/main/terraform/runs-on-flex/.terraform.lock.hcl" target="_blank">lock file</a>
* <a href="https://github.com/apache/airflow-ci-infra/blob/main/.github/workflows/terraform-runs-on-flex.yml" target="_blank">.github/workflows/terraform-runs-on-flex.yml</a>: the check, plan and apply jobs, in the `runs-on-plan` and `runs-on-prod` environments
* <a href="https://github.com/apache/airflow-ci-infra/blob/main/.asf.yaml" target="_blank">.asf.yaml</a>: the two environments and the ruleset that requires a code owner's review
* <a href="https://github.com/apache/airflow-ci-infra/blob/main/AGENTS.md" target="_blank">AGENTS.md</a>: the lock-file rule, and <a href="https://github.com/apache/airflow-ci-infra/blob/main/.pre-commit-config.yaml" target="_blank">.pre-commit-config.yaml</a> with the hooks <a href="https://github.com/apache/airflow-ci-infra/blob/main/scripts/terraform_lock_platforms.py" target="_blank">terraform_lock_platforms.py</a> and <a href="https://github.com/apache/airflow-ci-infra/blob/main/scripts/terraform_provider_allowlist.py" target="_blank">terraform_provider_allowlist.py</a>
* <a href="https://github.com/apache/airflow-ci-infra/blob/main/.github/terraform.tfrc" target="_blank">.github/terraform.tfrc</a>: providers from the registry only

The pull requests that introduced them:

* <a href="https://github.com/apache/airflow-ci-infra/pull/66" target="_blank">apache/airflow-ci-infra#66</a>: plan and apply from GitHub Actions
* <a href="https://github.com/apache/airflow-ci-infra/pull/82" target="_blank">apache/airflow-ci-infra#82</a>: the workload layer from RunsOn's Terraform module
* <a href="https://github.com/apache/airflow-ci-infra/pull/83" target="_blank">apache/airflow-ci-infra#83</a>: lock files for Linux and macOS, the lock-file hook and `AGENTS.md`
* <a href="https://github.com/apache/airflow-ci-infra/pull/101" target="_blank">apache/airflow-ci-infra#101</a>: plans behind a reviewed environment, the provider allowlist and registry-only installation

The Airflow repositories do not run a scheduled drift plan yet, so step 7 has no example there.
