# Security policy

## Reporting a vulnerability

Please **don't** open a public issue for security problems. Use GitHub's
[private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability)
on this repository, or email **hitakshijoshi2007.2911@gmail.com**. We reply within 7 days.

## What we care about most

- **Bot execution.** The engine runs bot programs. Only bots merged through review run on hosted servers. Anything that
  lets a bot escape its process, read other bots' files, or affect the host is in scope.
- **Uploads.** The avatar studio accepts images. Anything that crashes the server, writes outside the upload folder,
  or serves something other than a PNG is in scope.
- **The API.** Path traversal, injection, or denial of service through crafted requests.

## Supported versions

Only the latest release on `main` gets security fixes.
