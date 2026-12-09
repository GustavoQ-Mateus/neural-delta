# Security policy

## Supported versions
Only the latest version on the `main` branch receives security fixes. Releases are tagged as `vX.Y.Z`.

## Reporting a vulnerability
Please report vulnerabilities privately through GitHub: open the **Security** tab of this repository and choose **Report a vulnerability**. Do not open a public issue, pull request or discussion about it.

Include what you found, how to reproduce it, which commit or version you tested and the impact you expect.

## What to expect
- A first answer within 14 days.
- If the report is confirmed, a fix or mitigation agreed with you before anything is disclosed, and credit in the advisory if you want it.
- If the report is declined, an explanation of why.

This is a personal open source project maintained by one person, without a bug bounty.

## Out of scope
- Vulnerabilities in third-party dependencies. Report them to the upstream project. Dependency updates here are handled by Renovate.
- Public data downloaded by script at run time, such as telemetry and track boundaries. It is never stored in this repository.
- The local development environment started by `docker compose`, which binds only to `127.0.0.1` and is not meant to be exposed.
