#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_ID="org.cachyos.worldtopmusic"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  WorldTopMusic — Instalador para CachyOS Linux"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

USER_BIN="${HOME}/.local/bin"
USER_APPS="${HOME}/.local/share/applications"
USER_ICONS="${HOME}/.local/share/icons/hicolor"

mkdir -p "${USER_BIN}" "${USER_APPS}"

cat > "${USER_BIN}/worldtopmusic-linux" << EOF
#!/usr/bin/env bash
export PYTHONPATH="${ROOT_DIR}:\${PYTHONPATH:-}"
exec /usr/bin/python3 -m worldtopmusic "\$@"
EOF
chmod +x "${USER_BIN}/worldtopmusic-linux"

for sz in 32 48 64 128 256 512; do
  mkdir -p "${USER_ICONS}/${sz}x${sz}/apps"
  cp "${ROOT_DIR}/assets/icons/${APP_ID}-${sz}.png" "${USER_ICONS}/${sz}x${sz}/apps/${APP_ID}.png"
done

sed "s|^Exec=.*|Exec=${USER_BIN}/worldtopmusic-linux|" \
  "${ROOT_DIR}/packaging/${APP_ID}.desktop" > "${USER_APPS}/${APP_ID}.desktop"

if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -f -t "${USER_ICONS}" >/dev/null 2>&1 || true
fi

echo "✓ WorldTopMusic instalada en tu usuario de CachyOS."
echo "  Ejecuta: ${USER_BIN}/worldtopmusic-linux"
