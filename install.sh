#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
pkg update -y
pkg install -y python cloudflared
mkdir -p "$HOME/.config/termux-mcp" "$HOME/mcp-workspace"
TOKEN_FILE="$HOME/.config/termux-mcp/token"
if [ ! -s "$TOKEN_FILE" ]; then python -c 'import secrets; print(secrets.token_urlsafe(36))' > "$TOKEN_FILE"; chmod 600 "$TOKEN_FILE"; fi
cat > "$HOME/.config/termux-mcp/start.sh" <<EOF
#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
cd "$HOME/termux-remote-mcp-bridge"
export MCP_BEARER_TOKEN=\$(cat "$TOKEN_FILE")
export MCP_HOST=127.0.0.1 MCP_PORT=8765 MCP_WORKSPACE="$HOME/mcp-workspace"
python server.py
EOF
chmod 700 "$HOME/.config/termux-mcp/start.sh"
echo 'Install complete.'
echo 'Start bridge in one Termux session: bash ~/.config/termux-mcp/start.sh'
echo 'In a second session, start HTTPS tunnel: cloudflared tunnel --url http://127.0.0.1:8765'
echo 'Use the tunnel URL with /mcp as the remote MCP endpoint.'
echo 'Bearer token is stored locally at ~/.config/termux-mcp/token (never commit/share it).'
