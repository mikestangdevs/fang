#!/bin/sh
# fang installer: https://github.com/mikestangdevs/fang
# Usage: curl -fsSL https://raw.githubusercontent.com/mikestangdevs/fang/main/install.sh | sh
#
# Environment overrides:
#   FANG_VERSION        release tag to install (default: v0.2.0)
#   FANG_INSTALL_DIR    install directory (default: $HOME/.local/bin, or /usr/local/bin when run as root)
#   FANG_DOWNLOAD_BASE  base URL holding fang-linux-x86_64 and SHA256SUMS.txt
#                       (default: https://github.com/mikestangdevs/fang/releases/download/$FANG_VERSION)
set -eu

FANG_VERSION="${FANG_VERSION:-v0.2.0}"
ASSET="fang-linux-x86_64"
SUMS="SHA256SUMS.txt"

die() {
    echo "fang install: error: $*" >&2
    exit 1
}

os="$(uname -s)"
arch="$(uname -m)"
if [ "$os" != "Linux" ] || [ "$arch" != "x86_64" ]; then
    die "fang $FANG_VERSION only supports Linux x86-64 with AVX2 (detected $os $arch). macOS and ARM64 builds are not available yet."
fi

if [ -r /proc/cpuinfo ] && ! grep -qw avx2 /proc/cpuinfo; then
    die "this CPU does not report AVX2 support, which fang $FANG_VERSION requires (the binary would crash with an illegal instruction)."
fi

if [ -z "${FANG_INSTALL_DIR:-}" ]; then
    if [ "$(id -u)" = "0" ]; then
        FANG_INSTALL_DIR="/usr/local/bin"
    else
        FANG_INSTALL_DIR="${HOME:?HOME is not set; set FANG_INSTALL_DIR}/.local/bin"
    fi
fi
FANG_DOWNLOAD_BASE="${FANG_DOWNLOAD_BASE:-https://github.com/mikestangdevs/fang/releases/download/$FANG_VERSION}"
FANG_DOWNLOAD_BASE="${FANG_DOWNLOAD_BASE%/}"

if command -v curl >/dev/null 2>&1; then
    fetch() { curl -fsSL "$1" -o "$2"; }
elif command -v wget >/dev/null 2>&1; then
    fetch() { wget -qO "$2" "$1"; }
else
    die "need curl or wget to download fang."
fi

if command -v sha256sum >/dev/null 2>&1; then
    sha256_of() { sha256sum "$1" | awk '{print $1}'; }
elif command -v shasum >/dev/null 2>&1; then
    sha256_of() { shasum -a 256 "$1" | awk '{print $1}'; }
else
    die "need sha256sum or shasum to verify the download."
fi

tmp="$(mktemp -d 2>/dev/null || mktemp -d -t fang-install)"
trap 'rm -rf "$tmp"' EXIT INT TERM

echo "fang install: downloading $ASSET ($FANG_VERSION)..."
fetch "$FANG_DOWNLOAD_BASE/$ASSET" "$tmp/$ASSET" || die "failed to download $FANG_DOWNLOAD_BASE/$ASSET"
fetch "$FANG_DOWNLOAD_BASE/$SUMS" "$tmp/$SUMS" || die "failed to download $FANG_DOWNLOAD_BASE/$SUMS"

expected="$(awk -v f="$ASSET" '{ n = $2; sub(/^\*/, "", n); if (n == f) { print $1; exit } }' "$tmp/$SUMS")"
[ -n "$expected" ] || die "$SUMS does not list $ASSET."
actual="$(sha256_of "$tmp/$ASSET")"
if [ "$actual" != "$expected" ]; then
    die "checksum mismatch for $ASSET (expected $expected, got $actual). Not installing."
fi
echo "fang install: sha256 verified ($actual)"

mkdir -p "$FANG_INSTALL_DIR" || die "cannot create $FANG_INSTALL_DIR"
staged="$FANG_INSTALL_DIR/.fang.tmp.$$"
cp "$tmp/$ASSET" "$staged" || die "cannot write to $FANG_INSTALL_DIR"
chmod 0755 "$staged"
mv -f "$staged" "$FANG_INSTALL_DIR/fang" || { rm -f "$staged"; die "cannot install to $FANG_INSTALL_DIR/fang"; }

echo "fang install: installed to $FANG_INSTALL_DIR/fang"
ln -sf fang "$FANG_INSTALL_DIR/fg" || die "cannot create $FANG_INSTALL_DIR/fg symlink"
echo "fang install: linked $FANG_INSTALL_DIR/fg -> fang"
"$FANG_INSTALL_DIR/fang" --version

case ":$PATH:" in
    *":$FANG_INSTALL_DIR:"*) ;;
    *)
        echo ""
        echo "note: $FANG_INSTALL_DIR is not on your PATH. Add it, for example:"
        echo "  export PATH=\"$FANG_INSTALL_DIR:\$PATH\""
        ;;
esac

echo ""
echo "Note: 'fg' is a shell builtin in bash/zsh/fish — add \"alias fg='fang'\" to your shell config to invoke fang as fg."
