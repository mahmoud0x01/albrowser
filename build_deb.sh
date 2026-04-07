#!/usr/bin/env bash
set -euo pipefail

# ──────────────────────────────────────────────
# ALBrowser .deb package builder
# ──────────────────────────────────────────────

APP_NAME="albrowser"
VERSION="1.2.0"
ARCH="amd64"
MAINTAINER="ALBrowser Team <albrowser@example.com>"
DESCRIPTION="A modern, privacy-focused web browser built with Python and PyQt6"
PKG_DIR="${APP_NAME}_${VERSION}_${ARCH}"
INSTALL_DIR="/opt/${APP_NAME}"

echo "==> Building ${APP_NAME} v${VERSION} .deb package..."

# Clean previous build
rm -rf "${PKG_DIR}" "${PKG_DIR}.deb"

# Create directory structure
mkdir -p "${PKG_DIR}/DEBIAN"
mkdir -p "${PKG_DIR}${INSTALL_DIR}"
mkdir -p "${PKG_DIR}/usr/bin"
mkdir -p "${PKG_DIR}/usr/share/applications"
mkdir -p "${PKG_DIR}/usr/share/icons/hicolor/128x128/apps"
mkdir -p "${PKG_DIR}/usr/share/icons/hicolor/scalable/apps"

# ── DEBIAN/control ──
cat > "${PKG_DIR}/DEBIAN/control" <<EOF
Package: ${APP_NAME}
Version: ${VERSION}
Section: web
Priority: optional
Architecture: ${ARCH}
Depends: python3 (>= 3.10), python3-pyqt6, python3-pyqt6.qtwebengine, python3-pyqt6.qtsvg
Maintainer: ${MAINTAINER}
Description: ${DESCRIPTION}
 ALBrowser is a feature-rich web browser with a sleek dark UI,
 Chrome-like tab groups, built-in weather and news widgets,
 bookmarks manager, history sidebar, and more.
 Built from scratch with Python and PyQt6/QtWebEngine.
Homepage: https://github.com/your-username/albrowser
EOF

# ── DEBIAN/postinst ──
cat > "${PKG_DIR}/DEBIAN/postinst" <<'EOF'
#!/bin/bash
set -e
# Ensure the launcher is executable
chmod +x /opt/albrowser/main.py
chmod +x /usr/bin/albrowser
# Update icon cache
if command -v gtk-update-icon-cache &>/dev/null; then
    gtk-update-icon-cache -f /usr/share/icons/hicolor/ 2>/dev/null || true
fi
# Update desktop database
if command -v update-desktop-database &>/dev/null; then
    update-desktop-database /usr/share/applications/ 2>/dev/null || true
fi
EOF
chmod 755 "${PKG_DIR}/DEBIAN/postinst"

# ── DEBIAN/postrm ──
cat > "${PKG_DIR}/DEBIAN/postrm" <<'EOF'
#!/bin/bash
set -e
if [ "$1" = "purge" ]; then
    rm -rf /opt/albrowser/profile
    rm -rf /opt/albrowser/__pycache__
    rm -rf /opt/albrowser/browser/__pycache__
fi
EOF
chmod 755 "${PKG_DIR}/DEBIAN/postrm"

# ── Copy application files ──
echo "==> Copying application files..."

# Core files
cp main.py "${PKG_DIR}${INSTALL_DIR}/"
cp home.html "${PKG_DIR}${INSTALL_DIR}/"
cp bookmarks.html "${PKG_DIR}${INSTALL_DIR}/"
cp requirements.txt "${PKG_DIR}${INSTALL_DIR}/"

# Browser package
cp -r browser "${PKG_DIR}${INSTALL_DIR}/"
# Remove __pycache__
find "${PKG_DIR}${INSTALL_DIR}" -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

# Assets
cp -r assets "${PKG_DIR}${INSTALL_DIR}/"

# Create empty data files
echo "[]" > "${PKG_DIR}${INSTALL_DIR}/history.json"
echo "[]" > "${PKG_DIR}${INSTALL_DIR}/bookmarks.json"

# ── Launcher script ──
cat > "${PKG_DIR}/usr/bin/${APP_NAME}" <<'EOF'
#!/usr/bin/env bash
cd /opt/albrowser
exec python3 main.py "$@"
EOF
chmod 755 "${PKG_DIR}/usr/bin/${APP_NAME}"

# ── Desktop entry ──
cat > "${PKG_DIR}/usr/share/applications/${APP_NAME}.desktop" <<EOF
[Desktop Entry]
Name=ALBrowser
Comment=${DESCRIPTION}
Exec=${APP_NAME}
Icon=${APP_NAME}
Terminal=false
Type=Application
Categories=Network;WebBrowser;
MimeType=text/html;text/xml;application/xhtml+xml;x-scheme-handler/http;x-scheme-handler/https;
Keywords=web;browser;internet;
StartupWMClass=ALBrowser
EOF

# ── Icon ──
if [ -f "assets/logo.svg" ]; then
    cp assets/logo.svg "${PKG_DIR}/usr/share/icons/hicolor/scalable/apps/${APP_NAME}.svg"
fi

# ── Build the package ──
echo "==> Building .deb..."
dpkg-deb --build --root-owner-group "${PKG_DIR}"

# Clean up build directory
rm -rf "${PKG_DIR}"

echo ""
echo "==> Done! Package: ${PKG_DIR}.deb"
echo "    Install with: sudo dpkg -i ${PKG_DIR}.deb"
echo "    Run with:     ${APP_NAME}"
