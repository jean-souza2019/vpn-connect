#!/usr/bin/env bash
set -euo pipefail
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AUTOSTART=0
POLKIT_NO_PASSWORD=0
for argument in "$@"; do
  case "$argument" in
    --autostart) AUTOSTART=1 ;;
    --polkit-no-password) POLKIT_NO_PASSWORD=1 ;;
    *) echo "Opção desconhecida: $argument"; exit 2 ;;
  esac
done
echo "Verificando dependências…"
missing=()
for package in python3 python3-gi gir1.2-ayatanaappindicator3-0.1 gir1.2-notify-0.7 openconnect gp-saml-gui policykit-1 libnotify-bin; do dpkg -s "$package" >/dev/null 2>&1 || missing+=("$package"); done
if ((${#missing[@]})); then echo "Pacotes ausentes: ${missing[*]}"; echo "Instale-os com: sudo apt install ${missing[*]}"; exit 1; fi
chmod +x "$PROJECT_DIR/src/main.py"; mkdir -p "$HOME/.local/share/applications" "$HOME/.config/autostart"
sed "s|__INSTALL_DIR__|$PROJECT_DIR|g" "$PROJECT_DIR/vpn-connect.desktop" > "$HOME/.local/share/applications/vpn-connect.desktop"
if ((AUTOSTART)); then cp "$HOME/.local/share/applications/vpn-connect.desktop" "$HOME/.config/autostart/vpn-connect.desktop"; fi
if ((POLKIT_NO_PASSWORD)); then
  if [[ "$(id -u)" == "0" ]]; then echo "Execute a instalação como usuário normal; o script usa sudo apenas para instalar a regra."; exit 1; fi
  polkit_dir="/etc/polkit-1/rules.d"
  sudo install -d -o root -g root -m 0755 /usr/local/libexec
  sudo install -o root -g root -m 0755 "$PROJECT_DIR/tools/vpn-connect-stop" /usr/local/libexec/vpn-connect-stop
  sudo install -d -o root -g root -m 0755 /run/vpnc
  sudo install -o root -g root -m 0644 "$PROJECT_DIR/systemd/vpn-connect-vpnc.conf" /etc/tmpfiles.d/vpn-connect-vpnc.conf
  sudo systemd-tmpfiles --create /etc/tmpfiles.d/vpn-connect-vpnc.conf
  temporary_rule="$(mktemp)"
  sed "s|__VPN_USER__|$(id -un)|g" "$PROJECT_DIR/polkit/49-vpn-connect.rules" > "$temporary_rule"
  sudo install -o root -g root -m 0644 "$temporary_rule" "$polkit_dir/49-vpn-connect.rules"
  rm -f "$temporary_rule"
  echo "Regra PolicyKit instalada para $(id -un). A senha administrativa não será pedida ao conectar."
fi
echo "Instalado. Execute pelo menu de aplicativos ou: $PROJECT_DIR/src/main.py"

