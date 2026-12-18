#!/usr/bin/env bash
set -euo pipefail
rm -f "$HOME/.local/share/applications/vpn-connect.desktop" "$HOME/.config/autostart/vpn-connect.desktop"
if [[ -f /etc/polkit-1/rules.d/49-vpn-connect.rules ]]; then
  sudo rm -f /etc/polkit-1/rules.d/49-vpn-connect.rules
  echo "Regra PolicyKit do VPN Connect removida."
fi
if [[ -f /etc/tmpfiles.d/vpn-connect-vpnc.conf ]]; then
  sudo rm -f /etc/tmpfiles.d/vpn-connect-vpnc.conf
  echo "Configuração temporária do vpnc removida."
fi
if [[ -f /usr/local/libexec/vpn-connect-stop ]]; then
  sudo rm -f /usr/local/libexec/vpn-connect-stop
  echo "Encerrador privilegiado do VPN Connect removido."
fi
echo "VPN Connect removido (as configurações em ~/.config/vpn-connect foram preservadas)."

