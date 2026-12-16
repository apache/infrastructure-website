Title: Services and Tools
license: https://www.apache.org/licenses/LICENSE-2.0

**Note**: If you cannot access one or more ASF repositories or services, your IP address may have been **blocked**. Before contacting Infra, review <a href="https://infra.apache.org/abc/" target="_blank">Abuse and Connectivity Issues at the ASF</a> (ABC). The page lists the common overuse (or abuse) issues that affect our site's work and cause an automatic IP address block, and recommends steps to get such a block removed. ABC also provides a channel to contact Infra if you need more information than the page provides.

Infra maintains a wide range of tools for PMCs, project committers, and the Apache Board and its committees to use. Parts of our toolkit are only available to people who have specific duties or roles. Others, like the monitoring tools that show the status of various parts of the Apache infrastructure, are available to everyone.

- <a href="#tlps">Services for Top-Level Projects (TLPs)</a>
  - <a href="#web-sites">Websites</a>
  - <a href="#email">Email</a>
  - <a href="#self-serve">ASF self-service platform</a>
  - <a href="#account-mgmt">ASF account management</a>
  - <a href="#notices">Getting notices of infrastructure events</a>
  - <a href="#ldap">LDAP-enabled services</a>
- <a href="#podlings">Services for incubating projects (podlings)</a>
- <a href="#tools">Tools for ASF projects</a>
  - <a href="#source-repository">Version control</a>
  - <a href="#issue-tracking">Issue tracking and feature requests</a>
  - <a href="#repository-to-issue-tracker-integrations">Integrating your repository with Jira tickets</a>
  - <a href="#source-repository-publishersubscriber-services">Source repository publisher/subscriber services</a>
  - <a href="#build">Build services</a>
  - <a href="#github-actions">GitHub Actions</a>
  - <a href="#product-naming">Product naming</a>
  - <a href="#code-signing">Code signing</a>
  - <a href="#qa">Code quality</a>
  - <a href="#code-dist">Code distribution</a>
  - <a href="#virtual-servers">Virtual servers</a>
  - <a href="#voting">Online voting</a>
  - **Visual Studio**: The ASF has a presence in the <a href="https://marketplace.visualstudio.com/publishers/ASF" target="_blank">Visual Studio Marketplace</a>. Several projects have posted extensions there to make it easier for their developers to work in VS on their product's code. Projects that would like to add their extensions to the Marketplace should make the request to Infra in a Jira ticket.
- <a href="#other">Other tools</a>
  - <a href="#dns">DNS</a>
  - <a href="#url-shortener">URL shortener</a>
  - <a href="#machines">Machine list</a>

<hr/>
<h2 id="tlps">Services for Top-Level Projects (TLPs)<a class="headerlink" href="#tlps" title="Permanent link">&para;</a></h2>

<h3 id="web-sites">Websites<a class="headerlink" href="#web-sites" title="Permanent link">&para;</a></h3>

- <a href="https://apache.org">`www.apache.org`</a> is the main ASF website.
- <a href="https://apache.org/dev/#web" target="_blank">ASF project websites</a>.
- <a href="https://infra-reports.apache.org/site-source/">ASF project website sources</a>
- An index of <a href="https://projects.apache.org/projects.html?name" target="_blank">all ASF projects</a> (if they have set up a DOAP).
- Any ASF project can use the [ASF-Pelican template](asf-pelican.html) as the basis for their project website.
- Infra provides project website analytics, such as number of visitors, using [Matomo](matomo.html). The analytics report is available at <a href="https://analytics.apache.org/index.php?module=MultiSites&action=index&idSite=1&period=day&date=yesterday" target="_blank">analytics.apache.org.</a>.
- Details about individual <a href="https://people.apache.org/" target="_blank">ASF Committers</a>.
- Notes about committers' <a href="/new-committers-guide.html#public_html" target="_blank">personal web spaces</a>.
- The <a href="https://whimsy.apache.org/site/" target="_blank">Apache Project Website Checker</a> periodically reviews all TLP websites and reports whether they comply with Apache's <a href="https://www.apache.org/foundation/marks/pmcs#navigation" target="_blank">policies for TLP websites</a>.
  
<h3 id="email">Email<a class="headerlink" href="#email" title="Permanent link">&para;</a></h3>
  
- Watch out for [phishing](phishing.html)
- [Emailing tips](contrib-email-tips.html)
- All requests for new email lists should go through the <a href="https://selfserve.apache.org/mailinglist-new.html" target="_blank">self-serve system</a>. Remember not to mark a list as private if you want it publicly archived.
- Email server - QMail/QSMTPD
- <a href="https://www.apache.org/foundation/mailinglists.html" target="_blank">email lists</a> - EZMLM
- Searchable <a href="https://lists.apache.org/" target="_blank">email list archives</a>. ASF Members have full access to private emails; PMC members have access to their PMC's archives only.
  - Review [details about searching and creating emails](email_lists.html) in `lists.apache.org`.
- Spam control - Spamfilter + SpamAssassin
- Email forwarding: See <a href="https://id.apache.org" target="_blank">id.apache.org</a>
- Infra maintains and uses a series of <a href="https://infra.apache.org/infra-mail.html" target="_blank">email lists</a>, some of which are open to committers.

<h3 id="self-serve">ASF self-service platform<a class="headerlink" href="#self-serve" title="Permanent link">&para;</a></h3>

One of Infra's goals is to empower ASF members, PMCs, and committers to do much of what they need to do without having to request help from Infra. The <a href="https://selfserve.apache.org" target="_blank">Self-Service Platform</a>, for example, provides a number of handy tools that **people who have an Apache email address** (basically, project committers, PMC members, and ASF Members) can use to:

- Create a Jira or Confluence project, Git repository, or email list (PMC Chairs and Infra members).
- Edit your ASF identity or update your ASF password. If you are updating your password, you need access to the email account associated with your Apache account. A reset key is only valid for 15 minutes, so be sure to use it as soon as it arrives.
- Synchronize Git repositories.
- Use the OTP Calculator to generate one-time passwords for the OTP or S/Key one-time-password systems (generally, PMC members).
- Archive a Confluence Wiki space and make it read-only.

People who are not part of the ASF community but wish to file a Jira ticket about an ASF project's product can use the platform to <a href="https://infra.apache.org/jira-guidelines.html#who" target="_blank">request a Jira account</a>.
  
<h3 id="account-mgmt">ASF account management<a class="headerlink" href="#account-mgmt" title="Permanent link">&para;</a></h3>

[ASF account management](account-mgmt.html) provides guidance if you want to update your account details, or have lost access to your account.
  
<h3 id="notices">Getting notices of infrastructure events<a class="headerlink" href="#notices" title="Permanent link">&para;</a></h3>

You can subscribe to notices of infrastructure events that you want to know about, ranging from Subversion commits to emails to specific lists. [Learn more here](pypubsub.html).

<h3 id="ldap">LDAP-enabled services<a class="headerlink" href="#ldap" title="Permanent link">&para;</a></h3>

Infra supports many ASF <a href="https://cwiki.apache.org/confluence/display/INFRA/LDAP+enabled+services+at+the+ASF" target="_blank">LDAP-enabled services</a>. You can log in to them with your LDAP credentials.
<hr/>
<h2 id="podlings">Services for incubating projects (podlings)<a class="headerlink" href="#podlings" title="Permanent link">&para;</a></h2>

Infra supports incubating projects, or podlings.

- An introduction to [Infra and the Incubator](infra-incubator.html), showing the steps for setting up a new podling.
- Guidance for [selecting a project or product name](project-names.html)

<hr/>  
<h2 id="tools">Tools for ASF projects<a class="headerlink" href="#tools" title="Permanent link">&para;</a></h2>

Infra supports an array of tools and services to help projects develop and support both their applications and their community, including:

- Every project can use a dedicated space on the [Confluence wiki](cwiki.html).
  - How to <a href="https://cwiki.apache.org/confluence/display/INFRA/Managing+permissions+on+your+project%27s+Confluence+Space" target="_blank">manage user permissions</a> in your project's wiki space.
  - How to <a href="https://cwiki.apache.org/confluence/display/INFRA/Giving+a+user+edit+access+to+Confluence" target="_blank">give a user edit access</a> to the wiki space.
- <a href="https://reporter.apache.org/" target="_blank">Reporter</a> provides activity statistics and other information about your project, and editing tools to help you write and submit your project's quarterly Board reports.
- You can create and run a [project blog](project-blogs.html).
- You can establish a [Slack channel](slack.html) for real-time team discussions. Once you have your Slack channel, Infra can set up a _Slack-Jira bridge_ so that you get notices in your channel of new or updated Jira tickets. Open a Jira ticket for INFRA to get this feature for your TLP's Slack channel.
- Teams can conduct and record meetings through Internet Relay Chat (IRC) using [ASFBot](asfbot.html). However, you must conduct formal votes on decisions in the appropriate project email list, following the <a href="https://www.apache.org/foundation/voting.html" target="_blank">Apache voting process</a>.
- [Localization tools](localization.html).
- The Apache <a href="https://creadur.apache.org/rat/" target="_blank">Release Audit Tool (RAT)</a> can help you confirm that your proposed product release complies with all ASF requirements.
- The ASF <a href="https://oauth.apache.org/api.html" target="_blank">OAuth</a> system provides a focal point for services wishing to make use of authentication without security implications around storing sensitive user data. Many Apache services use it to validate that the user requesting access is a committer within the project and has lawful access to the systems in question. <a href="https://cwiki.apache.org/confluence/display/INFRA/ASF+OAuth+Service" target="_blank">Read more about Apache OAuth</a>.

<h3 id="source-repository">Version control<a class="headerlink" href="#source-repository" title="Permanent link">&para;</a></h3>

Apache provides, and Infra maintains, [code repositories](version-control.html) that Apache projects can use to keep their project code safe, accessible to team members, and under version control.

- Information about [using Git](git-primer.html)
  - [Read-only Git mirrors of SVN codebases](git.html)
  - [Writable Git repositories](project-repo-policy.html)
  - [Apache and GitHub](apache-github.html)
  - [Access roles for GitHub repositories](github-roles.html)
  - [Hardening your project's GitHub repositories](github-hardening.html)
  - [Optimizing GitHub Actions workflows)](github-actions-optimization.html)  
- Information about [using Subversion](svn-basics.html)
  - <a href="https://svn.apache.org/repos/asf/" target="_blank">Subversion (SVN) repositories</a>
  - <a href="https://svn.apache.org/viewvc/" target="_blank">ViewVC (Browser interface to the main SVN repository)</a>
  
<h3 id="issue-tracking">Issue tracking and feature requests<a class="headerlink" href="#issue-tracking" title="Permanent link">&para;</a></h3>

The ASF supports these options for tracking issues and feature requests:

- <a href="https://issues.apache.org/jira" target="_blank">Jira</a> (Note: [qbot](qbot.html) is a tool that can integrate Jira notifications with a project's channel in the `the-asf` [Slack](slack.html) workspace.)
- The <a href="https://guides.github.com/features/issues/" target="_blank">GitHub issue tracking feature</a>

For historical reasons, some projects use <a href="https://bz.apache.org/bugzilla/" target="_blank">Bugzilla</a>. We continue to support Bugzilla, but will not set it up for projects that do not already use it.

<a href="https://allura.apache.org/" target="_blank">Apache Allura</a> is another issue-tracking option. If you feel it may meet your project's needs, consult directly with the Allura project through their `users@allura.apache.org` email list.

See <a href="https://issues.apache.org/" target="_blank">issues.apache.org</a> for a list of what each project uses.

Here is how to [request a bug and issue tracker for your project](request-bug-tracker.html).

Here are some guidelines for [writing a good bug report](bug-writing-guide.html).

<h3 id="repository-to-issue-tracker-integrations">Integrating your repository with Jira tickets<a class="headerlink" href="#repository-to-issue-tracker-integrations" title="Permanent link">&para;</a></h3>

Infra can activate a [Subversion and Git integration with Jira tickets](svngit2jira.html) for your project.

<h3 id="source-repository-publishersubscriber-services">Source repository publisher/subscriber services<a class="headerlink" href="#source-repository-publishersubscriber-services" title="Permanent link">&para;</a></h3>

- [PyPubSub](pypubsub.html)

<h3 id="build">Build services<a class="headerlink" href="#build" title="Permanent link">&para;</a></h3>

Apache supports and models continuous integration and continuous deployment, or _CI/CD_. The [ASF build and supported services](build-supported-services.html) page provides information about, and links to, the CI services the ASF provides and/or supports.

Infra also has a <a href="http://ci-metrics.apache.org/" target="_blank">CI-metrics dashboard</a>. It provides information on project resource use and may expose patterns that indicate when resources are likely to be more available

Other tools to consider:

- <a href="https://travis-ci.org/" target="_blank">Travis CI</a>
- <a href="https://www.appveyor.com" target="_blank">AppVeyor</a>

<h3 id="github-actions">GitHub Actions<a class="headerlink" href="#github-actions" title="Permanent link">&para;</a></h3>

GitHub Actions (GHA) runners are a **shared** resource: every ASF project draws on the same pool of GitHub-hosted runners. Queue time is therefore a community concern rather than a per-project one. See [GitHub Actions secrets](github-actions-secrets.html) for credential handling.

<h4 id="gha-policy">GitHub Actions Policy<a class="headerlink" href="#gha-policy" title="Permanent link">&para;</a></h4>

The [GitHub Actions Policy](github-actions-policy.html) sets out the rules every ASF workflow **must** follow, including job concurrency limits, weekly and five-day runner-minute budgets, pinning external actions to a specific git hash, avoiding the `pull_request_target` trigger where credentials are exposed, and the dependency management described below. Projects whose builds consistently cross the maximum use limits can lose access to GitHub Actions until they fix their build configurations.

<h4 id="gha-dependabot">Dependabot and dependency management<a class="headerlink" href="#gha-dependabot" title="Permanent link">&para;</a></h4>

[Dependabot](dependabot.html) automatically keeps your project's dependencies up to date and free of known vulnerabilities. It is **required** for the `github-actions` ecosystem (see the [GitHub Actions Policy](github-actions-policy.html)), and recommended for all other ecosystems your project uses.

<h4 id="gha-queues">Why queues build up<a class="headerlink" href="#gha-queues" title="Permanent link">&para;</a></h4>

Sometimes GitHub CI queues many workflows, leading to long wait times (with AI-generated contributions likely contributing significantly). In other cases, build misconfigurations or local spikes from cherry-picked or re-run jobs create noisy-neighbour issues for other projects.

Dependency updates are a growing share of that load. Every project repository is now scanned by GitHub's Dependabot alerts and by the scanners that downstream users and their employers run against ASF project releases, so we now see many more security updates than we used to. Projects rush to fix what the scanners report as quickly as they can.

That response has a cost: by default, a `groups` block applies only to **version** updates, so security updates open **one pull request per alert**, each with a full CI run behind it. This can add hundreds of builds into the [shared GitHub Actions queue](#github-actions).

<h4 id="gha-mitigations">How your project can help<a class="headerlink" href="#gha-mitigations" title="Permanent link">&para;</a></h4>

Here are ways you and your PMC can help mitigate this issue:

For worked examples of these and further optimizations, see [Optimizing GitHub Actions workflows](github-actions-optimization.html).

- **Optimize PR workflows**: Run full test suites periodically on main merges or via scheduled "canary" builds rather than on every PR. Use `paths:` filters in GitHub Actions YAML, write custom scripts to determine dynamic build matrix outputs, or utilize tools like <a href="https://yetus.apache.org/" target="_blank">Apache Yetus</a> or [Develocity](gradle.html) (<a href="https://develocity.apache.org/" target="_blank">develocity.apache.org</a>) for predictive test selection. See [Optimizing GitHub Actions workflows](github-actions-optimization.html) for worked examples of [running only the tests a change needs](github-actions-optimization.html#selective-tests) and [scheduled canary builds](github-actions-optimization.html#canary). Contact Infra via a Jira ticket or by email to `users@infra` for advice on the best approach for your project.
- **Review workflows for anomalies**: Check for deprecated labels like `macos-13`, which cause workers to hang in "waiting for runner" status and artificially inflate queue sizes. Also, review custom parallelism settings that might block valid jobs. The [GitHub Actions Policy](github-actions-policy.html) requires a job concurrency level of 20 or less per workflow, and recommends staying at or below 15.
- **Group your dependency updates**: An ungrouped Dependabot configuration opens one pull request and one full CI run per dependency. Combine them with `groups`, and add `applies-to: security-updates` so that security fixes are batched as well instead of arriving as a stream of single-dependency PRs. See [grouping security updates](dependabot.html#group-security-updates) for the configuration.
- **Pin first-party actions to a major version tag**: The [GitHub Actions Policy](github-actions-policy.html) requires a specific git hash only for **external** actions; actions in the `apache/*`, `github/*` and `actions/*` namespaces may be used without that restriction. Pinning those to a major version tag rather than to a hash lets a patch or minor release arrive without a pull request, which removes a large share of the Dependabot traffic a project sees. External actions still **MUST** be pinned to a specific git hash.
- **Reuse workflows across repositories**: A project with several repositories can keep its shared CI in <a href="https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows" target="_blank">reusable workflows</a> in one repository and call them from the rest. An action or dependency update is then reviewed and tested once rather than once per repository, which cuts both the number of Dependabot pull requests and the CI runs behind them.
- **Use lightweight runners**: For small, short jobs, consider using `runs-on: ubuntu-slim`. These provide 1 vCPU, 5GB RAM, no Docker engine, and a 15-minute hard limit. They churn much more quickly during peak times, allowing you to bypass the standard `ubuntu-latest` queue while freeing up capacity for others.
- **Explore self-hosted runners**: Speak with the Infra team about setting up project-specific [self-hosted runners](self-hosted-runners.html), particularly if you have targeted donations or cloud credits available. See [Self-hosted runners with RunsOn](github-actions-optimization.html#runs-on) for an example and the security measures it needs.

<h3 id="product-naming">Product naming<a class="headerlink" href="#product-naming" title="Permanent link">&para;</a></h3>

See [guidance for choosing a product name](project-names.html)

<h3 id="code-signing">Code signing<a class="headerlink" href="#code-signing" title="Permanent link">&para;</a></h3>

- Code signing service
  - Requesting access to the [code signing service](code-signing-access.html)
  - [Using the code signing service](code-signing-use.html)
- [Cryptography with OpenPGP](openpgp.html)
- For <a href="https://cwiki.apache.org/confluence/display/INFRA/Distribution+via+the+Apple+App+Store" target="_blank">distribution via the Apple App Store</a>

<h3 id="qa">Code quality<a class="headerlink" href="#qa" title="Permanent link">&para;</a></h3>

<a href="https://sonarcloud.io/" target="_blank">**SonarCloud**</a> is a code quality and security tool that is free to open-source projects. It permits continuous inspection of code quality so your project can perform automatic reviews with static analysis of code to detect bugs, code smells, and security vulnerabilities in 20+ programming languages.

You can <a href="https://sonarcloud.io/organizations/apache/projects" target="_blank">check the status of many Apache project repositories</a>.

Guidance for using SonarCloud with an ASF project is <a href="https://cwiki.apache.org/confluence/display/INFRA/SonarCloud+for+ASF+projects" target="_blank">here</a>.

<h3 id="code-dist">Code distribution<a class="headerlink" href="#code-dist" title="Permanent link">&para;</a></h3>

Use the ASF <a href="https://repository.apache.org/" target="_blank">Nexus Repository Manager</a> to browse for and review code distributions by ASF projects.

<h4 id="distributions">Distributions<a class="headerlink" href="#distributions" title="Permanent link">&para;</a></h4>

- <a href="https://www.apache.org/dyn/closer.lua" target="_blank">Current distributions</a>
- <a href="https://archive.apache.org" target="_blank">Historical distribution archives</a>
- [Rsync for distribution mirrors](how-to-mirror.html)
- <a href="https://repository.apache.org" target="_blank">Nexus</a>

<h3 id="virtual-servers">Virtual servers<a class="headerlink" href="#virtual-servers" title="Permanent link">&para;</a></h3>

Infra can provide Ubuntu virtual machines for projects. See:

- [Virtual machine policy](vm-policy.html)
- [Process for requesting a vm](vm-for-project.html)

<h3>Use of nightlies.a.o</h3>

nightlies, as implied by its name, is designed as a 'short term' storage solution. See the [nightlies use policy](nightlies.html).

<h3 id="voting">Online voting<a class="headerlink" href="#voting" title="Permanent link">&para;</a></h3>

Projects can use the <a href="https://steve.apache.org" target="_blank">Apache STeVe</a> voting system instance (offline when not in use). The tool name refers to the <a href="https://en.wikipedia.org/wiki/Single_transferable_vote" target="_blank">single transferable vote</a> system that is one of its voting options. Open a Jira ticket for Infra to provide assistance in preparing STeVe for your project's use.
<hr/>
<h2 id="other">Other tools<a class="headerlink" href="#other" title="Permanent link">&para;</a></h2>

<h3 id="dns">DNS<a class="headerlink" href="#dns" title="Permanent link">&para;</a></h3>

Infra manages the ASF DNS, which is registered with Namecheap.

<h3 id="url-shortener">URL shortener<a class="headerlink" href="#url-shortener" title="Permanent link">&para;</a></h3>

<a href="https://s.apache.org" target="_blank">URL shortener</a>

<h3 id="sharing">Infra Reporting Dashboard<a class="headerlink" href="#sharing" title="Permanent link">&para;</a></h3>

The <a href="https://infra.apache.org/infra-reports.html" target="_blank">ASF Infrastructure Reporting Dashboard</a> contains a collection of reports on the overall health and activity of the infrastructure at the ASF. Some reports are available only for ASF Members and Infra team members.

<h3 id="machines">Machine list<a class="headerlink" href="#machines" title="Permanent link">&para;</a></h3>

<a href="/machines.html" target="_blank">Host Keys and Fingerprints</a>
