#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGE_NAME="vpn-connect-1.0.0"
OUTPUT_DIR="${1:-$PROJECT_DIR/dist}"
STAGING_DIR="$(mktemp -d)"
trap 'rm -rf "$STAGING_DIR"' EXIT

mkdir -p "$OUTPUT_DIR" "$STAGING_DIR/$PACKAGE_NAME"

tar -C "$PROJECT_DIR" \
  --exclude='./dist' \
  --exclude='__pycache__' \
  --exclude='*/__pycache__/*' \
  --exclude='*.pyc' \
  -cf - \
  README.md install.sh uninstall.sh vpn-connect.desktop \
  icons src tests tools systemd polkit \
  | tar -C "$STAGING_DIR/$PACKAGE_NAME" -xf -

tar -C "$STAGING_DIR" -czf "$OUTPUT_DIR/$PACKAGE_NAME.tar.gz" "$PACKAGE_NAME"
echo "Pacote criado: $OUTPUT_DIR/$PACKAGE_NAME.tar.gz"
