# Repository rules

Who can change `main`, and what must pass first.

## The main branch

- Every change comes through a pull request. GitHub rejects direct pushes.
- The CI jobs `check` (tests) and `audit` (dependencies) must pass.
- GitHub blocks force pushes and deletion of the branch, for admins too.
- Changes to CI, the server, dependencies, plugin files, the website and the license need the owner's approval ([CODEOWNERS](.github/CODEOWNERS)). The owner can merge their own pull request.
- Users install from `main`, so every merge reaches them.

## Who can merge

- Anyone can open a pull request.
- Only the owner and invited collaborators can merge.
- Read the changes before you merge, above all to CI, dependencies and `server.py`.

## Automation

- Workflows use GitHub's own actions, pinned to a commit.
- Workflows from outside contributors wait for approval before they run.

## Security

How to report a problem: [SECURITY.md](SECURITY.md).
