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
credentials in URLs are masked.

Reports mask what goes by a credential's name (passwords, tokens, API keys) and
all cookie values. A secret under another name, or in a URL path, stays visible,
and ``apitestka run --show-secrets`` turns the masking off. Cassettes hold URLs
and bodies as they are. Look through both before you share them.

TLS certificate verification stays on unless the caller turns it off.

The package gate is closed: an action list can import only the packages that
``executor.allow_packages``, ``apitestka run --allow-package`` or
``APITESTKA_ALLOWED_PACKAGES`` allow. Allowing ``os`` or ``subprocess`` lets an
action list run any program.

The socket server runs the actions of anyone who can connect to it. Set
``APITESTKA_SOCKET_TOKEN``, and keep it on ``localhost`` or a trusted network.
