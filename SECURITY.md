# Security

Please report security problems privately. On this repository's **Security** tab, choose **Report a vulnerability**. Don't open a public issue.

Only the latest version is supported.

## What the server can reach

- It reads two data files in this project. It makes no network calls and writes nothing.
- It takes no passwords, keys or customer data. Questions are not logged.
- Inputs have length limits and are checked before use.
- `npm run start:http` is for testing. It listens only on your own computer, refuses requests for any other host name and has no login. Don't put it on the internet.

Your AI assistant still sees what you type, so its own privacy terms apply.
