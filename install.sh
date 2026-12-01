#!/usr/bin/env bash
# AI-DLC Lite — Safe Cross-Harness Repo Installer Wrapper
#
# Local / extracted bundle usage:
#   ./install.sh /path/to/target-repo [--harness claude cursor] [--mode advisory] [--verify]
#
# Remote usage (once pushed to a git host):
#   AIDLC_REPO="your-org/aidlc-lite" AIDLC_REF="v0.4.0" \
#     curl -fsSL "https://raw.githubusercontent.com/${AIDLC_REPO}/${AIDLC_REF}/install.sh" \
#     | bash -s -- /path/to/target-repo --verify
set -euo pipefail

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 is required to run AI-DLC Lite install.py." >&2
  exit 1
fi

SCRIPT_DIR=""
if [[ -n "${BASH_SOURCE[0]:-}" && -f "${BASH_SOURCE[0]}" ]]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi

# 1. Local clone or extracted release archive: delegate directly to sibling install.py
if [[ -n "${SCRIPT_DIR}" && -f "${SCRIPT_DIR}/install.py" && -d "${SCRIPT_DIR}/.agents" ]]; then
  exec python3 "${SCRIPT_DIR}/install.py" "$@"
fi

# 2. Remote curl|bash mode: download release archive and run bundled install.py
REPO="${AIDLC_REPO:-}"
REF="${AIDLC_REF:-main}"
ARCHIVE_URL="${AIDLC_ARCHIVE_URL:-}"

if [[ -z "${ARCHIVE_URL}" ]]; then
  if [[ -z "${REPO}" ]]; then
    echo "Error: set AIDLC_REPO=\"owner/repo\" (or AIDLC_ARCHIVE_URL=\"https://...\") when running remotely." >&2
    exit 1
  fi
  if [[ "${REF}" == v* ]]; then
    ARCHIVE_URL="https://github.com/${REPO}/archive/refs/tags/${REF}.tar.gz"
  else
    ARCHIVE_URL="https://github.com/${REPO}/archive/refs/heads/${REF}.tar.gz"
  fi
fi

if ! command -v curl >/dev/null 2>&1; then
  echo "Error: curl is required for remote installation." >&2
  exit 1
fi

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/aidlc-lite-install.XXXXXX")"
trap 'rm -rf "${TMP_DIR}"' EXIT

ARCHIVE_FILE="${TMP_DIR}/aidlc-lite.tar.gz"
echo "Downloading AI-DLC Lite bundle from: ${ARCHIVE_URL}"
curl -fsSL "${ARCHIVE_URL}" -o "${ARCHIVE_FILE}"

EXTRACT_DIR="${TMP_DIR}/src"
mkdir -p "${EXTRACT_DIR}"
tar -xzf "${ARCHIVE_FILE}" -C "${EXTRACT_DIR}"

INSTALLER="$(find "${EXTRACT_DIR}" -maxdepth 2 -name install.py | head -n 1)"
if [[ -z "${INSTALLER}" || ! -f "${INSTALLER}" ]]; then
  echo "Error: downloaded archive did not contain install.py." >&2
  exit 1
fi

python3 "${INSTALLER}" --from-archive "${ARCHIVE_FILE}" "$@"
