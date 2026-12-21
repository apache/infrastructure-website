title: Apache Software Foundation Security Notice
date: '2026-12-21'
permalink: security-notice-2026
layout: post

On 8 December 2026, the Apache Software Foundation identified unauthorized access to parts of its internal infrastructure. Our investigation traced the access to a publicly accessible Apache Syncope demo instance, which gave administrator credentials for testing. A component that Syncope includes by default allowed an administrator to execute commands on the server. This issue is addressed in Syncope 4.1.5 and 4.2.0; users of Syncope should see <a href="https://www.cve.org/CVERecord?id=CVE-2026-149407" target="_blank">CVE-2026-149407</a>.

The access included some internal systems and backups and credentials stored there. We have replaced credentials that may have been exposed. The demo instance has been taken offline, and the access paths used have been closed.

We do not believe any ASF project's source code or releases were affected.

We have contacted the projects and parties who need to take action and will contact any others if that changes.

Please direct any security-related questions to `security@apache.org`. Press inquiries should go to `press@apache.org`.
