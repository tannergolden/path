<!--
title: '🛡️ SECURITY POLICY'
description: 'The private vulnerability reporting process, response targets, and baseline protections for this repository.'
type: guide
keywords: [vulnerability-reporting, responsible-disclosure]
-->

<div align="center">

# 🛡️ SECURITY POLICY

<a name="top"></a>

**A transparent, responsible process for finding and fixing vulnerabilities.**

_Report privately. Patch quickly. Disclose responsibly._

</div>

---

## 💡 Overview

Security is treated as a shared responsibility: this repository ships hardened defaults, and its
maintainers remain responsible for its security posture.

> [!IMPORTANT]
> If you believe you have found a security vulnerability, please follow the process below.
> **Do not open a public issue.** A public report discloses the vulnerability to everyone,
> including people who would exploit it, before a fix exists.

---

## ✅ Supported Versions

Fixes land on the **default branch** first. Where this repository publishes releases, **only the
latest release receives security patches** unless it states otherwise, and older tags and branches
are provided as-is.

| Version              | Security fixes                                  |
| :------------------- | :---------------------------------------------- |
| **Latest release**   | ✅ Yes                                          |
| **Earlier releases** | ❌ No: upgrade to the latest release to get one |

A release stops receiving security fixes the day the next one is published. If this project
supports more than the latest release, list each supported line here, with the date its support
ends.

---

## 🛡️ Reporting a Vulnerability

### 1. Submit the Report

Use **GitHub's private vulnerability reporting**: open this repository's **Security** tab and click
**Report a vulnerability**. This keeps the report private between you and the maintainers, and no
email is required.

If there is no **Report a vulnerability** button, private reporting has not been switched on yet.
Do not describe the problem anywhere public. Either contact a maintainer through the private
contact [GOVERNANCE.md](GOVERNANCE.md#-maintainers) lists for them, or open a
🔒 Security Contact Request issue, which asks for nothing but a confirmation, and a maintainer will
open a private advisory and invite you to it.

On a **private** repository, where issues are already closed to the public, the
🛡️ Vulnerability Report issue form is the intake instead.

### 2. Required Information

Please provide a factual summary to assist triage:

- A description of the vulnerability and the component it affects.
- Steps to reproduce, ideally from a clean clone.
- The potential impact, and any known mitigations or workarounds.
- The versions or commits you tested.

If the vulnerability is an exposed credential, say where it is, never what it is: no token, key, or
password goes into a report, even a private one. A finding an AI agent surfaces is reported by the
person it works for, through this same private channel.

### 3. Response Timeline

| Step                       | Our aim                                                                                          |
| :------------------------- | :----------------------------------------------------------------------------------------------- |
| **Acknowledgement**        | Within **7 days** of your report                                                                 |
| **Assessment**             | Within **14 days**: whether we can reproduce it, how severe it is, and what happens next         |
| **Fix**                    | Within **30 days** for critical and high severity, **60 days** for medium, **90 days** for low   |
| **Disclosure**             | When the fix is released, or after **90 days**, whichever is first, unless we agree another date |
| **Updates while you wait** | At least every **14 days** until the report is closed                                            |

These are targets for a best-effort maintained project, not a contractual SLA.

> [!NOTE]
> **For maintainers:** these are the times the golden path template ships. Set ones you can keep,
> because a promise you break costs more trust than a slower one you keep.

### 4. Credit for Reporters

We **credit every reporter** who responsibly discloses a valid vulnerability. Unless you ask to
remain anonymous, your name or handle is acknowledged in the security advisory, and in the release
notes for the fix where the repository publishes them. Recognition is the least we owe the people who
keep the community safe, so tell us how you would like to be credited when you report.

---

## 📢 How Fixes Are Published

- The fix is developed in a private **GitHub security advisory**, with you invited to it if you
  wish.
- When it ships, the advisory is published, and a **CVE** is requested through GitHub where the
  vulnerability warrants one, so dependency tools such as Dependabot can tell everyone affected.
- The release notes list it under **🔒 Security**, and they are kept: release pages are this
  repository's changelog and are never deleted on their own.

---

## 🧭 Scope

**In scope:** the code and configuration in this repository, its workflows, and the artifacts its
releases publish.

**Out of scope:**

- Vulnerabilities in a dependency, unless this project uses it in a way that makes it exploitable.
  Report those to the dependency's maintainers.
- Findings from automated scanners with no demonstrated impact.
- Social engineering, physical attacks, and denial of service against GitHub or any other host.

---

## 🚫 Please Do Not

- Open a public issue, discussion, or pull request describing the vulnerability, or let an AI agent
  open one for you.
- Test against infrastructure you do not own, or in ways that degrade service for others.
- Access, modify, or exfiltrate data that is not yours.

Good-faith researchers who follow this policy will not face legal action or referral to law
enforcement.

---

## ⚙️ Baseline Protections

This repository enables these, configured by its own files or by 🎯 Apply Standards:

- **Secret scanning**: Gitleaks scans every pull request, every push to the default branch and,
  weekly, the whole history, and is a required check under the shipped rulesets. GitHub's own
  secret scanning and push protection are switched on with the settings.
- **Dependency updates**: Dependabot keeps the workflow actions, the development container, and the
  repository scripts' requirements current, waits three days before proposing a new version, and
  opens security updates at once.
- **Static analysis**: CodeQL analyzes the code and the GitHub Actions workflows, weekly and on
  every pull request (public repositories).
- **Dependency review**: flags vulnerable packages introduced by a pull request (public
  repositories).
- **Supply-chain score**: OpenSSF Scorecard rates the repository weekly and files its findings
  under code scanning (public repositories).
- **Hardened runners**: every job starts by auditing its network egress.
- **Release integrity**: every release carries a CycloneDX SBOM, and on a public repository its
  build archive also carries a build provenance attestation. How to check them is in the project's
  Release Verification document, seeded from `docs/templates/distribution/Release-Verification.md`.

Check the repository's Security tab for what is active here.

---

<div align="center">

**Proactive security. Responsible disclosure.**

[↑ Back to Top](#top)

<br />

Built with ❤️ by [@tannergolden](https://github.com/tannergolden).

</div>
