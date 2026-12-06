#!/usr/bin/env bash
# AI-DLC Lite — Safe Cross-Harness Repo Installer Wrapper
#
# Local / extracted bundle usage:
#   ./install.sh /path/to/target-repo [--harness claude cursor] [--mode advisory] [--verify]
#
# Remote usage:
#   curl -fsSL https://raw.githubusercontent.com/Tanate2ukdaipung/aidlc-lite/main/install.sh \
#     | bash -s -- /path/to/target-repo --verify
#   (Override repo/ref with AIDLC_REPO="owner/repo" AIDLC_REF="v0.5.1")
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
REPO="${AIDLC_REPO:-Tanate2ukdaipung/aidlc-lite}"
REF="${AIDLC_REF:-main}"
ARCHIVE_URL="${AIDLC_ARCHIVE_URL:-}"

if [[ -z "${ARCHIVE_URL}" ]]; then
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
