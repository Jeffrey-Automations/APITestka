# Security policy

## Supported versions

Security fixes are provided for the latest release and the default
branch. Older releases are not supported. Upgrade before reporting
an issue that may already be fixed.

## Reporting a vulnerability

Do not open a public issue, pull request, or discussion for a suspected
vulnerability.

Use either private channel:

- **GitHub Security Advisories.** Open a private report from this
  repository's Security tab, **Report a vulnerability**. This is the
  preferred channel.
- **Email.** `jechenmailman@gmail.com`, with a subject line that begins
  with `[SECURITY]`.

Include the affected version, platform, impact, and steps to reproduce.
Do not attach credentials, tokens, or unredacted logs.

The maintainers aim to acknowledge a report within 5 business days, and
to coordinate a fix and disclosure within 90 days. There is no bug-bounty
promise.

## Operational notes

The log, under the home directory or at ``APITESTKA_LOG_FILE``, names commands,
methods, URLs and errors. Header values, bodies and variables are left out and
credentials in URLs are masked. Reports are different: they hold what was sent
and received, so treat a saved report as confidential.

TLS certificate verification stays on unless the caller turns it off.

The package gate is closed: an action list can import only the packages that
``executor.allow_packages``, ``apitestka run --allow-package`` or
``APITESTKA_ALLOWED_PACKAGES`` allow. Allowing ``os`` or ``subprocess`` lets an
action list run any program.
