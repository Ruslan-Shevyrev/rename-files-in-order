# Rename Files in Order

[Читать на русском](README.ru.md)

A desktop utility for batch renaming files. Number files in the order you click their thumbnails, or use filename order.

![Rename Files in Order showing photo thumbnails and numbered selections](assets/screenshots/main-window-en.png)

## Download and run

Download `RenameFilesInOrder-{VERSION}-windows-x64.zip` from [Releases](https://github.com/Ruslan-Shevyrev/rename-files-in-order/releases), extract the entire archive, and open `RenameFilesInOrder.exe`. The packaged app runs without a separate Python installation.

For Linux x86-64, download `RenameFilesInOrder-{VERSION}-linux-x86_64.tar.gz` from the same release. Extract it and run `./RenameFilesInOrder/RenameFilesInOrder` from the extraction directory.

## How to use

Select **English** from the language menu at the top of the right panel.

1. Click **Browse…** or enter a folder path. The left panel shows the files and displays thumbnails for photos and videos.
2. Enter a new name without an extension and set the starting number. For example, `Photo` and `10` produce `10. Photo.jpg`, `11. Photo.jpg`, and so on. The app preserves file extensions.
3. To set a custom order, click files in sequence. The numbered circles show the selection order. Click a selected file again to remove it and renumber the remaining selection.
4. Click **Rename**.

With an empty selection, the app renames every file in the open folder in filename order. With a selection, it renames only the selected files by default. Enable **Append unselected files** to number the rest in filename order after the selection. The Sort menu changes the display order. Double-click a subfolder to open it. Renaming applies to files in the open folder.

## Run from source

Run the commands for your platform from the project root. Use Python 3.13 or newer with Tkinter.

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe rename_files.py
```

### Linux (Bash)

```bash
python3 -m venv .venv-linux
./.venv-linux/bin/python -m pip install -r requirements.txt
./.venv-linux/bin/python rename_files.py
```

Use `python3.13` in the first command if `python3` points to an older version.

The interface uses CustomTkinter and Tkinter. Pillow generates image thumbnails, and FFmpeg from `imageio-ffmpeg` extracts video frames.

## Build for Windows x64

The build requires 64-bit Python. The script installs dependencies in `.venv` and uses PyInstaller to build a portable folder.

```powershell
.\build.ps1
.\dist\RenameFilesInOrder\RenameFilesInOrder.exe
```

To also create a ZIP for distribution, run the following command.

```powershell
.\build.ps1 -Zip -Version v{VERSION}
```

The archive is saved as `dist\RenameFilesInOrder-v{VERSION}-windows-x64.zip`.

## Build for Linux x86-64

On Linux, use Python 3.13 or newer with Tkinter and Bash. The script uses a separate `.venv-linux` environment.

```bash
bash ./build.sh v{VERSION}
./dist/linux/RenameFilesInOrder/RenameFilesInOrder
```

To use a specific Python executable, run `RENAME_BUILD_PYTHON=python3.13 bash ./build.sh v{VERSION}` when creating the environment. The archive is saved as `dist/RenameFilesInOrder-v{VERSION}-linux-x86_64.tar.gz`. GitHub Actions builds on Ubuntu 22.04 and attaches both Windows and Linux archives to the same release.

<table>
	<tr>
		<td valign="center" width="49%"><img src="https://github.com/Ruslan-Shevyrev/Ruslan-Shevyrev/blob/main/logoRS/logo_mini.gif" title="logo"></td>
		<td valign="center" width="49%"><img src="https://github.com/Ruslan-Shevyrev/Ruslan-Shevyrev/blob/main/logoRS/logoRS_FULL.png" title="RuslanShevyrev"></td>
	</tr>
</table>
