Title: GitHub Actions Policy
license: https://www.apache.org/licenses/LICENSE-2.0

This page documents the policies for using [GitHub Actions](github-actions-secrets.html) at the Apache Software Foundation.

For details on the use of requirement level terms, see the <a href="https://www.ietf.org/rfc/rfc2119.txt" target="_blank">requirements levels</a> standard.

Use this page as a checklist when adding or reviewing GitHub Actions:

1. [Set up dependency management](#dependencies).
2. [Check resource use](#resources).
3. [Review pull request safety](#pull-request-safety).
4. [Pin external actions](#actions).
5. [Review runners, publishing and contributor settings](#other-settings).

For additional advice on using this feature safely, see <a href="https://cwiki.apache.org/confluence/display/BUILDS/GitHub+Actions+Security" target="_blank">GitHub Actions Security</a>. For changes that go further than this policy, see [Hardening your GitHub repositories](github-hardening.html).

<h2 id="dependencies">1. Set up dependency management<a class="headerlink" href="#dependencies" title="Permanent link">&para;</a></h2>

All repositories using GitHub Actions **must** have automatic dependency management in place using one of these tools:

* <a href="https://docs.github.com/en/code-security/tutorials/secure-your-dependencies/dependabot-quickstart-guide" target="_blank">GitHub Dependabot</a> for the <a href="https://docs.github.com/en/code-security/reference/supply-chain-security/supported-ecosystems-and-repositories#github-actions" target="_blank">`github-actions` ecosystem</a>
* <a href="https://docs.renovatebot.com/getting-started/running/#forking-renovate-app" target="_blank">Forking Renovate</a> using the <a href="https://docs.renovatebot.com/modules/manager/github-actions/" target="_blank">GitHub actions manager</a>

See the [Dependabot](dependabot.html) page for how to configure it, including [grouping security updates](dependabot.html#group-security-updates) so that a burst of advisories does not turn into a burst of CI runs.

<h2 id="resources">2. Check resource use<a class="headerlink" href="#resources" title="Permanent link">&para;</a></h2>

Due to misconfigurations in their builds, some projects have been using unsupportable numbers of [GitHub Actions](github-actions-secrets.html). As part of fixing this situation, Infra has established these limits:

* All workflows **MUST** have a job concurrency level less than or equal to 20. This means a workflow cannot have more than 20 jobs running at the same time across all matrices.
* All workflows **SHOULD** have a job concurrency level less than or equal to 15. Just because 20 is the maximum does not mean you should strive for 20.
* The average number of minutes a project uses *per calendar week* **MUST NOT** exceed the equivalent of 25 full-time runners (250,000 minutes, or 4,200 hours).
* The average number of minutes a project uses *in any consecutive five-day period* **MUST NOT** exceed the equivalent of 30 full-time runners (216,000 minutes, or 3,600 hours).

Projects whose builds consistently cross the maximum use limits will lose their access to GitHub Actions until they fix their build configurations.

**Note**: Projects should review these recommended practices from Git: <a href="https://cwiki.apache.org/confluence/spaces/INFRA/pages/430408443/GitHub+Actions+Recommended+Practices" target="_blank">cwiki.apache.org/confluence/spaces/INFRA/pages/430408443/GitHub+Actions+Recommended+Practices</a>.

Runners are a shared resource, so a project can slow every other project down while staying inside these limits. For why queues build up and what your project can do to reduce its share of the load, see [GitHub Actions](services.html#github-actions) on the Services and Tools page.

<h2 id="pull-request-safety">3. Review pull request safety<a class="headerlink" href="#pull-request-safety" title="Permanent link">&para;</a></h2>

You **MUST NOT** use `pull_request_target` as a trigger on **ANY** action that exports **ANY** confidential credentials or tokens such as `GITHUB_TOKEN` or `NPM_TOKEN`. An <a href="https://cwiki.apache.org/confluence/display/INFRA/GHA-dangers+of+pull_request_target" target="_blank">explanation of the risks related to this trigger</a>, and the very limited circumstances in which it may be used, is available on the Apache wiki.

From November 2026, the `pull_request_target` trigger is disabled for ASF repositories. Projects still using it should follow the [three-workflow replacement for `pull_request_target`](github-actions-workflow-run.html).

<h2 id="actions">4. Pin external actions<a class="headerlink" href="#actions" title="Permanent link">&para;</a></h2>

You **MAY** use all actions internal to the `apache/*`, `github/*` and `actions/*` namespaces without restrictions.

You **MUST** pin all external actions to the specific git hash (SHA1) of the action that has been reviewed for use by the project. For instance, you **MUST** pin `foobar/baz-action@8843d7f92416211de9ebb963ff4ce28125932878`.

<h2 id="other-settings">5. Review runners, publishing and contributor settings<a class="headerlink" href="#other-settings" title="Permanent link">&para;</a></h2>

<h3 id="self-hosted-runners">Self-hosted runners<a class="headerlink" href="#self-hosted-runners" title="Permanent link">&para;</a></h3>

See this guidance on <a href="https://cwiki.apache.org/confluence/display/INFRA/GitHub+-+self-hosted+runners" target="_blank">GitHub - self-hosted runners</a>.

<h3 id="pushing-commits">Pushing commits to repositories<a class="headerlink" href="#pushing-commits" title="Permanent link">&para;</a></h3>

In general, only committers **MAY** push commits to repositories.

Automated services such as GitHub Actions (and Jenkins, BuildBot, etc.) **MAY** work on website content and other non-released data such as documentation and convenience binaries.
Automated services **MUST NOT** push data to a repository or branch that is subject to official release as a software package by the project, **unless** the project secures specific prior authorization of the workflow from Infrastructure.

<h3 id="non-committers">Non-committer contributors and GitHub Actions<a class="headerlink" href="#non-committers" title="Permanent link">&para;</a></h3>

GitHub provides an option to allow a non-committer contributor to use GitHub Actions if a previous pull request by that person has been approved. This raises security concerns, and could cause issues with overall use of GitHub Actions.

The default for this option is to “always require approval for external contributors”.

Projects that have a strong desire to use the “only require approval first time” option should open a Jira ticket with Infra and provide the following information:

* The name(s) of the repo(s) concerned.
* A link to a mailing list discussion showing a consensus vote by the PMC noting that they affirm they will actively monitor their workflows for abuse, and that they will act accordingly if and when abuse is detected. Failure to carry out such monitoring and addressing of abuse may result in the workflow settings being switched back to “always require approval for external contributors”.

<h3 id="action-approval">Details on submitting a GitHub Action for approval<a class="headerlink" href="#action-approval" title="Permanent link">&para;</a></h3>

The README file at <a href="https://github.com/apache/infrastructure-actions" target="_blank">github.com/apache/infrastructure-actions</a> has a detailed guide for how to add or update a GitHub Action.
