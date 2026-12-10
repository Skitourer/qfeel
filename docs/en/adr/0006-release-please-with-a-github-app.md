# ADR 0006 – Releases with release-please and a dedicated GitHub App

- Status: accepted (2026-12)
- Context: versions and the changelog must follow Conventional Commits without manual
  steps. Pull requests created with the workflow `GITHUB_TOKEN` start no other workflow,
  and the conventions forbid the user's own account for the release bot.
- Decision: `release-please.yml` runs release-please (manifest mode, `python` release
  type, tags `vX.Y.Z`) with a token from a dedicated GitHub App
  (`RELEASE_APP_CLIENT_ID` variable, `RELEASE_APP_PRIVATE_KEY` secret).
- Consequences: the release pull request gets CI like any other; the App needs
  contents, pull requests and issues write access on this repository; until it is
  installed the workflow fails without effect.
- Rejected: `GITHUB_TOKEN` (no CI on the release pull request); a personal access token
  (tied to the user's account); manual releases (version and changelog drift).
