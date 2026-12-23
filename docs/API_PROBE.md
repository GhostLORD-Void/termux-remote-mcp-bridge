# Termux API Probe

A dependency-free, HTTPS-first replacement for the basic API request workflow commonly handled by Postman.

## Requirements

- Termux with Python 3.
- No pip packages, Java runtime, Docker, desktop GUI, or root access.
- Python 3.9+ recommended.

## Run

```bash
python tools/api_probe.py GET https://httpbin.org/get
python tools/api_probe.py POST https://httpbin.org/post --json '{"status":"ok"}'
```

For a local development server, HTTP must be explicitly enabled:

```bash
python tools/api_probe.py GET http://127.0.0.1:8000/health --allow-http
```

Headers and bearer authentication:

```bash
python tools/api_probe.py GET https://api.example.com/v1/me \
  --header 'Accept: application/json' \
  --bearer-env API_TOKEN
```

Set the token without putting it in the command line:

```bash
read -s API_TOKEN
export API_TOKEN
```

Do not commit tokens, paste them into issue reports, or enable shell tracing while handling secrets.

## Options

- Methods: GET, POST, PUT, PATCH, DELETE, HEAD.
- Repeat `--header NAME:VALUE` for custom headers.
- `--json` accepts one inline JSON document.
- `--timeout` sets request timeout in seconds (default 15).
- `--max-bytes` caps response output (default 1 MiB).
- `--allow-http` permits plaintext HTTP; use only for localhost or a trusted development network.

Exit codes: 0 for 2xx/3xx, 2 for usage/validation, 3 for network errors, 4 for HTTP 4xx/5xx.

## Tests

```bash
python -m unittest discover -s tests -v
```

The tests are committed but have not been executed in the user's Termux environment. This utility is a lightweight request probe, not a full Postman replacement: it does not provide collections, environments UI, collaboration, OAuth flows, scripting, or load testing.

## Security notes

- HTTPS is required by default; TLS certificate verification remains enabled.
- URLs with embedded credentials and fragments are rejected.
- Bearer tokens are read from an environment variable and are not printed by the tool.
- Avoid putting secrets directly in shell command arguments because shell history and process inspection may expose them.
- Only use APIs and credentials you are authorized to access.
