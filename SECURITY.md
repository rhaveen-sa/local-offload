# Security policy

## Supported versions

local-offload is in early development. Only the latest release and the `main` branch get security fixes.

## Reporting a vulnerability

Please do **not** open a public issue for a security problem.

Report it privately through [GitHub's private vulnerability reporting](https://github.com/rhaveen-sa/local-offload/security/advisories/new). Include what you found, how to reproduce it, and the impact you expect.

You should get a reply within 7 days. Once a fix is ready, we will publish an advisory and credit you unless you prefer otherwise.

## Scope

Things we especially want to hear about:

- `wait-until --cmd` runs a shell command by design. A way to make it run something other than what the user passed is in scope.
- Any path where a tool sends local data (command output, page content, files) somewhere the user did not ask for.
- Any way for training data, logs or secrets to end up in the repository or in published packages.
