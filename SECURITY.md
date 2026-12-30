# Security policy

## Report a vulnerability

Do not open a public issue.

Report it privately: open **Security**, then **Report a vulnerability**, on this repository. Give the steps to reproduce it and its impact. We aim to reply within 3 business days.

## Supported versions

Only the latest `main` gets fixes.

## Practices

- The server runs on your computer and talks to your AI app over stdio. It opens no network port and sends nothing over the network.
- It saves your requests and learned words in `~/.youmeant/taste.json`, in plain text. Anything that runs as your user can read that file.
- Your AI app sends your chat to its own provider. YouMeant does not control that.
- Do not put secrets in git.
- CI checks the dependencies for known vulnerabilities.
- CI uses only GitHub's own actions, pinned to a commit.
