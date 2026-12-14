#!/usr/bin/env bash
set -euo pipefail

REPO_URL="${TURITY_REPO_URL:-https://github.com/dinashafalaura/turity.git}"
BRANCH="${TURITY_BRANCH:-main}"
TARBALL_URL="https://github.com/dinashafalaura/turity/archive/refs/heads/${BRANCH}.tar.gz"
INSTALL_DIR="${TURITY_HOME:-$HOME/.turity/app}"
BIN_DIR="${TURITY_BIN_DIR:-$HOME/.local/bin}"

info()  { printf '\033[1;34m[turity]\033[0m %s\n' "$*"; }
warn()  { printf '\033[1;33m[turity]\033[0m %s\n' "$*"; }
error() { printf '\033[1;31m[turity]\033[0m %s\n' "$*" >&2; exit 1; }

# 1. Check Python >= 3.10
PYTHON_BIN=""
for candidate in python3 python; do
    if command -v "$candidate" >/dev/null 2>&1; then
        if "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
            PYTHON_BIN="$(command -v "$candidate")"
            break
        fi
    fi
done

if [ -z "$PYTHON_BIN" ]; then
    error "Python 3.10+ is required. Install Python 3.10 or newer and retry."
fi

info "Using Python: $PYTHON_BIN ($("$PYTHON_BIN" --version 2>&1))"

# 2. Download or update source into $INSTALL_DIR
mkdir -p "$(dirname "$INSTALL_DIR")"

if command -v git >/dev/null 2>&1; then
    if [ -d "$INSTALL_DIR/.git" ]; then
        info "Updating existing Turity installation in $INSTALL_DIR..."
        git -C "$INSTALL_DIR" fetch --depth 1 origin "$BRANCH"
        git -C "$INSTALL_DIR" reset --hard "origin/$BRANCH"
    else
        info "Cloning Turity into $INSTALL_DIR..."
        rm -rf "$INSTALL_DIR"
        git clone --depth 1 --branch "$BRANCH" "$REPO_URL" "$INSTALL_DIR"
    fi
elif command -v curl >/dev/null 2>&1 && command -v tar >/dev/null 2>&1; then
    info "Downloading Turity archive into $INSTALL_DIR..."
    TMP_DIR="$(mktemp -d)"
    trap 'rm -rf "$TMP_DIR"' EXIT
    curl -fsSL "$TARBALL_URL" -o "$TMP_DIR/turity.tar.gz"
    tar -xzf "$TMP_DIR/turity.tar.gz" -C "$TMP_DIR"
    rm -rf "$INSTALL_DIR"
    mv "$TMP_DIR/turity-${BRANCH}" "$INSTALL_DIR"
else
    error "Either 'git' or 'curl' + 'tar' is required to download Turity."
fi

# 3. Create isolated virtualenv & install dependencies
VENV_DIR="$INSTALL_DIR/.venv"
if [ ! -x "$VENV_DIR/bin/python" ]; then
    info "Creating virtual environment..."
    "$PYTHON_BIN" -m venv "$VENV_DIR" || error "Failed to create venv. On Debian/Ubuntu, install python3-venv."
fi

info "Installing dependencies..."
"$VENV_DIR/bin/python" -m pip install --upgrade --quiet pip
"$VENV_DIR/bin/python" -m pip install --quiet -r "$INSTALL_DIR/requirements.txt"

# 4. Install bundled fonts (best-effort)
info "Installing bundled Doto & JetBrains Mono fonts..."
if ! PYTHONPATH="$INSTALL_DIR" "$VENV_DIR/bin/python" -m turity.shared.fonts --install >/dev/null 2>&1; then
    warn "Skipped font installation (non-fatal)."
fi

# 5. Create global 'turity' launcher
mkdir -p "$BIN_DIR"
LAUNCHER="$BIN_DIR/turity"
cat > "$LAUNCHER" <<EOF
#!/usr/bin/env bash
set -euo pipefail
export PYTHONPATH="${INSTALL_DIR}\${PYTHONPATH:+:\$PYTHONPATH}"
exec "${VENV_DIR}/bin/python" -m turity "\$@"
EOF
chmod +x "$LAUNCHER"

# 6. Ensure $BIN_DIR is in PATH
PATH_EXPORT="export PATH=\"$BIN_DIR:\$PATH\""
add_to_rc() {
    local rc_file="$1"
    if [ -f "$rc_file" ] && grep -Fq "$BIN_DIR" "$rc_file" 2>/dev/null; then
        return 0
    fi
    printf '\n# Added by Turity installer\n%s\n' "$PATH_EXPORT" >> "$rc_file"
}

IN_PATH=0
case ":${PATH}:" in
    *":${BIN_DIR}:"*) IN_PATH=1 ;;
esac

if [ "$IN_PATH" -eq 0 ]; then
    SHELL_NAME="$(basename "${SHELL:-}")"
    case "$SHELL_NAME" in
        zsh)  add_to_rc "$HOME/.zshrc" ;;
        bash) add_to_rc "$HOME/.bashrc" ;;
        *)    add_to_rc "$HOME/.profile" ;;
    esac
fi

info "Turity installed successfully!"
if [ "$IN_PATH" -eq 1 ]; then
    info "Run 'turity' anywhere in your terminal to launch."
else
    warn "$BIN_DIR was added to your shell profile."
    warn "Restart your terminal (or run: $PATH_EXPORT), then run 'turity'."
fi
