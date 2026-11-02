# Termux Remote MCP Bridge

A small, stateless MCP Streamable-HTTP server that exposes a **restricted, authenticated** set of Termux tools to a remote MCP client such as ChatGPT (where remote MCP connectors are supported).

## One-command setup

```bash
git clone https://github.com/GhostLORD-Void/termux-remote-mcp-bridge.git
cd termux-remote-mcp-bridge
bash install.sh
```

Start the MCP server in Termux:

```bash
bash ~/.config/termux-mcp/start.sh
```

In another Termux session, expose it over HTTPS:

```bash
cloudflared tunnel --url http://127.0.0.1:8765
```

Copy the generated `https://….trycloudflare.com` URL and append `/mcp`. Configure that as the remote MCP server URL in a client that supports remote Streamable-HTTP MCP. Supply the bearer token from `~/.config/termux-mcp/token` through the client's supported authentication settings. Do not paste the token into public chats or commit it.

## Tools

- `device_info`
- `workspace_list`, `workspace_read`, `workspace_write` (confined to `~/mcp-workspace`)
- `run_safe_command` (fixed read-only allowlist: `pwd`, `date`, `uname`, `whoami`, `df`, `uptime`)

## Security model

- Bearer-token authentication on every MCP request.
- Server binds to `127.0.0.1`; Cloudflare Tunnel provides HTTPS ingress.
- File access is confined to `~/mcp-workspace`; traversal is rejected.
- 1 MiB file/content cap; diagnostic command allowlist; no shell parsing or arbitrary command execution.
- No credentials are embedded in source. Token is generated locally and stored with mode `0600`.
- Quick Tunnels are ephemeral and intended for development/testing, not a production availability guarantee. For persistent use, configure a named Cloudflare Tunnel and access policy.

This bridge does not bypass ChatGPT, provider, Android, or MCP platform permissions and cannot guarantee unrestricted access. Expose only data and actions you intend to authorize.

## Protocol

MCP Streamable HTTP endpoint: `POST /mcp`; health endpoint: `GET /health`.
