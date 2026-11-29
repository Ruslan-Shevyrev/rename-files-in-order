#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
version=${1:-local}
if [[ $# -gt 1 || ! "$version" =~ ^[a-zA-Z0-9][a-zA-Z0-9._-]*$ ]]; then
    echo "Usage: bash ./build.sh [version]" >&2
    exit 1
fi
if [[ "$(uname -s)" != Linux || "$(uname -m)" != x86_64 ]]; then
    echo "This build requires Linux x86-64." >&2
    exit 1
fi

python=.venv-linux/bin/python
if [[ ! -x "$python" ]]; then
    "${RENAME_BUILD_PYTHON:-python3}" -m venv .venv-linux
fi
"$python" -c 'import sys; sys.exit("Python 3.13 or newer is required.") if sys.version_info < (3, 13) else None'
"$python" -c 'import tkinter'
"$python" -m pip install -r requirements.txt pyinstaller

"$python" -m PyInstaller --onedir --noconfirm --name RenameFilesInOrder \
    --specpath build/linux --workpath build/linux/work --distpath dist/linux \
    --collect-all imageio_ffmpeg --collect-data customtkinter \
    --add-data "$PWD/assets/rename-icon.png:assets" \
    --add-data "$PWD/assets/icons:assets/icons" rename_files.py

archive="dist/RenameFilesInOrder-${version}-linux-x86_64.tar.gz"
temporary_archive=$(mktemp dist/.linux-archive.XXXXXX)
trap 'rm -f -- "$temporary_archive"' EXIT
tar -czf "$temporary_archive" -C dist/linux RenameFilesInOrder
mv -f -- "$temporary_archive" "$archive"
printf 'Application: dist/linux/RenameFilesInOrder/RenameFilesInOrder\nArchive: %s\n' "$archive"
