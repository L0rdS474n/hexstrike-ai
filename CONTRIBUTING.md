# Contributing

## Branch workflow

`master` is protected. **Do not commit to or push `master` directly.**

1. Create a feature branch:
   ```sh
   git checkout -b fix/short-description
   ```
2. Make your changes and commit them.
3. Push the feature branch and open a pull request against `master`.

A repo-tracked `pre-push` hook rejects direct pushes to `master` locally, and
server-side branch protection enforces the same rule on the remote.

## One-time setup

After cloning, activate the repo-tracked git hooks:

```sh
./scripts/setup-dev.sh
```

This sets `core.hooksPath` to `.githooks/` so the `pre-push` guard is active.

## Commit requirements

- **Commits must be GPG-signed.** Configure signing before contributing
  (`git config commit.gpgsign true` and a valid signing key).
- **Do not commit machine-specific data.** No absolute home paths, no private
  email addresses, no local-only configuration. Use `$HOME`,
  `$(git rev-parse --show-toplevel)` and relative paths in scripts; keep
  machine-specific config in `*.local.json` files (these are git-ignored).
