# Security

Please do not open a public issue for a vulnerability. Use **Security → Report a vulnerability** on the GitHub
repository. If that button is missing, open an issue asking for a private contact, without any details.

The dashboard has no authentication and listens on `127.0.0.1` by default. Exposing it to a network with `--host` is
not supported without an authenticating proxy in front of it. Fixes are made on the latest version only.
