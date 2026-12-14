Title: Hardening your GitHub repositories
license: https://www.apache.org/licenses/LICENSE-2.0

This page lists the changes a project can make to protect its GitHub repositories, its CI credentials and its releases. Each one limits what a mistake, a malicious pull request or a leaked credential can do. They are independent of each other: you can adopt them one at a time, in any order, and each one helps on its own.

Each hardening has its own page on the Infra wiki, under [Hardening your GitHub repositories](https://cwiki.apache.org/confluence/spaces/INFRA/pages/473399680/Hardening+your+GitHub+repositories), with examples, an explanation of why the change is safe, step-by-step instructions, and a link to a repository that already uses it, in Apache Airflow and its related repositories (such as airflow-ci-infra) or in Apache Magpie.

The [GitHub Actions Policy](github-actions-policy.html) **MUST** be followed in every case. The hardenings below go further than the policy: none of them is required, but each one closes a gap that the policy alone leaves open.

Each page marks every step as done either by the **project** (committers and the PMC, through a pull request or a change to `.asf.yaml`) or by **ASF Infra** (settings and secrets that only Infra can change). For an Infra step, the page tells you what to put in the INFRA Jira ticket.

<h2 id="branches">Branches and merging<a class="headerlink" href="#branches" title="Permanent link">&para;</a></h2>

<h3 id="branch-rulesets">Protect the default branch with rulesets<a class="headerlink" href="#branch-rulesets" title="Permanent link">&para;</a></h3>

**Done by:** the project, and ASF Infra only to repair a release tag or when a ruleset is not applied.

Changes reach the default branch only through an approved pull request. Stale approvals are dismissed, the last push needs an approval, force-pushes and deletions are blocked on the default branch and release branches, and release tags cannot be moved or deleted. Rulesets are declared in `.asf.yaml`, so the rules are reviewed like any other change.

Read the full page: [Protect the default branch with rulesets](https://cwiki.apache.org/confluence/spaces/INFRA/pages/473399681/Protect+the+default+branch+with+rulesets).

<h3 id="required-checks">Require CI checks and use auto-merge safely<a class="headerlink" href="#required-checks" title="Permanent link">&para;</a></h3>

**Done by:** the project, and ASF Infra only to remove a required check that blocks every pull request.

A required status check gates every merge, so a pull request cannot be merged while CI is failing or has not run. Auto-merge is then safe to enable: it waits for the required checks, and with the review rules above, a commit pushed after the approval needs a new approval before it is merged.

Read the full page: [Require CI checks and use auto-merge safely](https://cwiki.apache.org/confluence/spaces/INFRA/pages/473399683/Require+CI+checks+and+use+auto-merge+safely).

<h2 id="workflows">Workflows<a class="headerlink" href="#workflows" title="Permanent link">&para;</a></h2>

<h3 id="token-permissions">Make the workflow token read-only<a class="headerlink" href="#token-permissions" title="Permanent link">&para;</a></h3>

**Done by:** the project, and ASF Infra for the repository's default token setting.

Workflows start from `permissions: {}` or read-only permissions, and each job is granted only the write scopes it uses. `actions/checkout` does not leave the token in the working copy, and GitHub Actions cannot create or approve pull requests.

Read the full page: [Make the workflow token read-only](https://cwiki.apache.org/confluence/spaces/INFRA/pages/473399684/Make+the+workflow+token+read-only).

<h3 id="pinning">Pin actions, images and downloaded tools<a class="headerlink" href="#pinning" title="Permanent link">&para;</a></h3>

**Done by:** the project.

Every action is pinned to a full commit SHA with a version comment, container images are pinned by digest, and tools a workflow downloads are checked against a checksum. A workflow then runs the code that was reviewed, even if a tag or a download location changes later.

Read the full page: [Pin actions, images and downloaded tools](https://cwiki.apache.org/confluence/spaces/INFRA/pages/473399685/Pin+actions%2C+images+and+downloaded+tools).

<h3 id="zizmor">Check workflows with zizmor<a class="headerlink" href="#zizmor" title="Permanent link">&para;</a></h3>

**Done by:** the project.

`zizmor` finds template injection, excessive permissions, unpinned actions and dangerous triggers in workflow files. Running it as a pre-commit or prek hook and as a CI check catches these problems before a workflow change is merged.

Read the full page: [Check workflows with zizmor](https://cwiki.apache.org/confluence/spaces/INFRA/pages/473399686/Check+workflows+with+zizmor).

<h3 id="fork-runs">Keep fork code out of privileged runs<a class="headerlink" href="#fork-runs" title="Permanent link">&para;</a></h3>

**Done by:** the project, and ASF Infra for the fork approval setting.

A repository whose workflows hold credentials, or run on self-hosted or cloud runners, can refuse to run workflows from forks: every job checks that it runs in the repository itself, and a scheduled workflow cancels fork runs that wait for approval. For pull requests from forks that need to comment or publish, see [Replacing pull_request_target with workflow_run](github-actions-workflow-run.html).

Read the full page: [Keep fork code out of privileged runs](https://cwiki.apache.org/confluence/spaces/INFRA/pages/473399687/Keep+fork+code+out+of+privileged+runs).

<h2 id="secrets">Secrets and credentials<a class="headerlink" href="#secrets" title="Permanent link">&para;</a></h2>

<h3 id="environments">Move secrets into deployment environments<a class="headerlink" href="#environments" title="Permanent link">&para;</a></h3>

**Done by:** the project, and ASF Infra to move the secrets.

Secrets live in GitHub deployment environments instead of repository secrets. Each environment lists the branches that may use it, so a workflow on any other branch, or in a pull request, cannot read the secret at all.

Read the full page: [Move secrets into deployment environments](https://cwiki.apache.org/confluence/spaces/INFRA/pages/473399688/Move+secrets+into+deployment+environments).

<h3 id="unused-secrets">Remove unused secrets and narrow the rest<a class="headerlink" href="#unused-secrets" title="Permanent link">&para;</a></h3>

**Done by:** the project, and ASF Infra to delete, replace or rotate secrets.

Every secret and every third-party service that receives a token has a known purpose. The ones nothing uses any more are deleted, and jobs that only read get read-only credentials, such as a pull-only registry token.

Read the full page: [Remove unused secrets and narrow the rest](https://cwiki.apache.org/confluence/spaces/INFRA/pages/473399689/Remove+unused+secrets+and+narrow+the+rest).

<h3 id="oidc">Use short-lived cloud credentials through OIDC<a class="headerlink" href="#oidc" title="Permanent link">&para;</a></h3>

**Done by:** the project, and ASF Infra to delete the old access-key secrets.

Workflows reach cloud accounts through GitHub's OpenID Connect identity instead of stored access keys. The cloud trust policy names the repository, a deployment environment and the audience, so only jobs in that environment can assume the role, and the credentials it gets expire on their own.

Read the full page: [Use short-lived cloud credentials through OIDC](https://cwiki.apache.org/confluence/spaces/INFRA/pages/473399690/Use+short-lived+cloud+credentials+through+OIDC).

<h3 id="infrastructure-as-code">Manage CI cloud resources as code<a class="headerlink" href="#infrastructure-as-code" title="Permanent link">&para;</a></h3>

**Done by:** the project.

The cloud resources CI depends on are declared in Terraform or OpenTofu, with pinned providers and lock files. Changes are planned for review and applied from the default branch by separate identities, and the state is kept in a locked, versioned remote backend.

Read the full page: [Manage CI cloud resources as code](https://cwiki.apache.org/confluence/spaces/INFRA/pages/473399691/Manage+CI+cloud+resources+as+code).

<h2 id="dependencies">Dependencies<a class="headerlink" href="#dependencies" title="Permanent link">&para;</a></h2>

<h3 id="dependabot-cooldown">Group dependency updates and add a cooldown<a class="headerlink" href="#dependabot-cooldown" title="Permanent link">&para;</a></h3>

**Done by:** the project, and ASF Infra only if a setting is not applied.

Dependabot opens one grouped pull request per ecosystem, and waits several days after a release before proposing it. A compromised release is usually found and withdrawn within those days, before it reaches your repository.

Read the full page: [Group dependency updates and add a cooldown](https://cwiki.apache.org/confluence/spaces/INFRA/pages/473399692/Group+dependency+updates+and+add+a+cooldown).

<h2 id="asf-yaml">.asf.yaml<a class="headerlink" href="#asf-yaml" title="Permanent link">&para;</a></h2>

<h3 id="asf-yaml-checks">Avoid .asf.yaml settings that fail silently<a class="headerlink" href="#asf-yaml-checks" title="Permanent link">&para;</a></h3>

**Done by:** the project, and ASF Infra only for what `.asf.yaml` cannot fix.

Some `.asf.yaml` settings fail without any error on the pull request: a team name the tooling cannot read makes the whole rulesets update fail, so none of the rulesets in the file are applied, and errors are reported only by mail. A hook rejects the risky settings before they are merged, and after each merge you confirm that the live settings match the file.

Read the full page: [Avoid .asf.yaml settings that fail silently](https://cwiki.apache.org/confluence/spaces/INFRA/pages/473399693/Avoid+.asf.yaml+settings+that+fail+silently).

<h2 id="magpie">Check your repository with Apache Magpie<a class="headerlink" href="#magpie" title="Permanent link">&para;</a></h2>

<a href="https://magpie.apache.org/" target="_blank">Apache Magpie</a>'s repo-health skills include a read-only <a href="https://github.com/apache/magpie/tree/main/plugins/magpie-repo-health/skills/hardening-audit" target="_blank">`hardening-audit`</a> that checks a repository against these hardenings and reports which ones are in place, using the measures in its <a href="https://github.com/apache/magpie/blob/main/tools/repo-hardening/src/repo_hardening/catalogue.toml" target="_blank">catalogue</a>. Each wiki page names the catalogue measures it covers. The matching <a href="https://github.com/apache/magpie/tree/main/plugins/magpie-repo-health/skills/hardening-apply" target="_blank">`hardening-apply`</a> skill prepares the changes for the maintainers to review before anything is written.
