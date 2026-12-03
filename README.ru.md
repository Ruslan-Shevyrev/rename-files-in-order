# Rename Files in Order

[Read in English](README.MD)

Графическая утилита для пакетного переименования файлов. Можно пронумеровать файлы в порядке кликов по миниатюрам или по имени.

![Окно Rename Files in Order с миниатюрами и номерами выбранных файлов](assets/screenshots/main-window-ru.png)

## Скачать и запустить

Скачайте архив `RenameFilesInOrder-{VERSION}-windows-x64.zip` со страницы [Releases](https://github.com/Ruslan-Shevyrev/rename-files-in-order/releases), распакуйте его целиком и откройте `RenameFilesInOrder.exe`. Устанавливать Python для запуска готовой версии не нужно.

Для Linux x86-64 скачайте `RenameFilesInOrder-{VERSION}-linux-x86_64.tar.gz` из того же релиза. Распакуйте архив и запустите `./RenameFilesInOrder/RenameFilesInOrder` из папки распаковки.

## Как пользоваться

1. Выберите папку через **«Обзор…»** или введите путь вручную. Слева появится список файлов с миниатюрами фотографий и видео.
2. Введите новое имя без расширения и задайте начальный номер. Например, имя `Фото` и начальный номер `10` дадут `10. Фото.jpg`, `11. Фото.jpg` и так далее. Расширения сохраняются.
3. Для своего порядка щёлкайте по файлам в нужной последовательности. Кружки показывают порядок выбора. Повторный щелчок снимает выбор и пересчитывает следующие номера.
4. Нажмите **«Переименовать»**.

Если ничего не выбрано, программа переименует все файлы открытой папки по имени. Если есть выбор, по умолчанию меняются только выбранные файлы. Включите **«Добавлять невыбранные файлы в конец»**, чтобы после них пронумеровать остальные по имени. Сортировка в левой панели меняет вид списка. Подпапки можно открывать двойным щелчком, а переименование действует только в открытой папке.

## Запуск из исходников

Выполните команды для своей системы из корня проекта. Нужен Python 3.13 или новее с Tkinter.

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

Если `python3` указывает на более старую версию, используйте `python3.13` в первой команде.

Интерфейс использует CustomTkinter и Tkinter. Pillow создаёт миниатюры изображений, а FFmpeg из `imageio-ffmpeg` извлекает кадры из видео.

## Сборка для Windows x64

Для сборки нужен 64-битный Python. Скрипт установит зависимости в `.venv` и соберёт переносимую папку через PyInstaller.

```powershell
.\build.ps1
.\dist\RenameFilesInOrder\RenameFilesInOrder.exe
```

Чтобы дополнительно создать ZIP для распространения:

```powershell
.\build.ps1 -Zip -Version v{VERSION}
```

Архив появится в `dist\RenameFilesInOrder-v{VERSION}-windows-x64.zip`.

## Сборка для Linux x86-64

На Linux нужны Python 3.13 или новее с Tkinter и Bash. Скрипт использует отдельное окружение `.venv-linux`.

```bash
bash ./build.sh v{VERSION}
./dist/linux/RenameFilesInOrder/RenameFilesInOrder
```

Чтобы указать конкретный Python при создании окружения, запустите `RENAME_BUILD_PYTHON=python3.13 bash ./build.sh v{VERSION}`. Архив сохраняется в `dist/RenameFilesInOrder-v{VERSION}-linux-x86_64.tar.gz`.

<table>
	<tr>
		<td valign="center" width="49%"><img src="https://github.com/Ruslan-Shevyrev/Ruslan-Shevyrev/blob/main/logoRS/logo_mini.gif" title="logo"></td>
		<td valign="center" width="49%"><img src="https://github.com/Ruslan-Shevyrev/Ruslan-Shevyrev/blob/main/logoRS/logoRS_FULL.png" title="RuslanShevyrev"></td>
	</tr>
</table>
