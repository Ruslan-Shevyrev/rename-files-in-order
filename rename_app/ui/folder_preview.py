import ctypes
import os
import subprocess
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from ctypes import wintypes
from datetime import datetime
from tkinter import font as tkfont, messagebox, ttk

import customtkinter as ctk

from ..media_dates import read_photo_dates, read_video_dates
from ..renamer import file_suffix, natural_key
from .ui_theme import ACCENT, ACCENT_HOVER, ACCENT_TEXT, BORDER, FONT, HEADING_FONT, HOVER, MUTED, PANEL, PANEL_STYLE, SELECTION, TEXT, WHITE, active_color, add_tooltip

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageTk
except ImportError:
    Image = ImageDraw = ImageFont = ImageOps = ImageTk = None

try:
    from imageio_ffmpeg import get_ffmpeg_exe
except ImportError:
    get_ffmpeg_exe = None


def read_media_frame(entry, size):
    try:
        return subprocess.run(
            [get_ffmpeg_exe(), '-nostdin', '-loglevel', 'error', '-i', str(entry),
             '-map', '0:V:0', '-frames:v', '1', '-vf',
             f'scale={size}:{size}:force_original_aspect_ratio=decrease',
             '-c:v', 'png', '-f', 'image2pipe', 'pipe:1'],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            timeout=8, check=True,
        ).stdout
    except (OSError, RuntimeError, subprocess.SubprocessError):
        return None


class FolderPreview(ctk.CTkFrame):
    THUMBNAIL_SIZE = 72
    DATE_COLUMNS = ('created', 'modified', 'taken', 'media_created')
    IMAGE_SUFFIXES = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.tif', '.tiff'}
    JPEG_SUFFIXES = {'.jpg', '.jpeg', '.jpe', '.jfif'}
    VIDEO_SUFFIXES = {
        '.mp4', '.mov', '.mkv', '.avi', '.webm', '.m4v', '.wmv', '.mpeg', '.mpg',
        '.3gp', '.flv', '.mts', '.m2ts', '.ts',
    }

    def __init__(self, parent, navigate, translate):
        super().__init__(parent, **PANEL_STYLE)
        body = ctk.CTkFrame(self, fg_color='transparent')
        body.pack(expand=True, fill='both', padx=12, pady=12)
        self.navigate = navigate
        self.translate = translate
        self.folder = None
        self.folders = {}
        self.entries = {}
        self.selected_rows = {}
        self.highlighted_folder = None
        self.images = {}
        self.selection_images = {}
        self.thumbnail_job = None
        self.thumbnail_count = 0
        self.folder_messages = []
        self.folder_values = {}
        self.frame_worker = ThreadPoolExecutor(max_workers=1)
        self.pending_frame = None
        self.dates = {}
        self.date_worker = ThreadPoolExecutor(max_workers=1)
        self.date_job = None
        self.pending_dates = None
        self.sort_field = tk.StringVar(master=self, value='name')
        self.sort_descending = tk.BooleanVar(master=self, value=False)
        self.column_drag = None
        body.columnconfigure(0, weight=1)
        body.rowconfigure(1, weight=1)

        self.heading = ctk.CTkLabel(body, font=HEADING_FONT, text_color=TEXT)
        self.heading.grid(
            row=0, column=0, sticky='w', pady=(0, 10),
        )
        self.up_button = ttk.Button(
            body,
            command=self.go_up, state='disabled',
        )
        self.up_button.grid(row=0, column=1, sticky='e', padx=(8, 4), pady=(0, 8))
        self.explorer_button = ttk.Button(body, command=self.open_in_explorer, state='disabled')
        if os.name == 'nt':
            self.explorer_button.grid(row=0, column=2, sticky='e', padx=(0, 4), pady=(0, 8))
        add_tooltip(self.up_button)
        add_tooltip(self.explorer_button)
        sort_button = self.sort_button = ttk.Menubutton(body)
        sort_button.grid(row=0, column=3, sticky='e', pady=(0, 8))
        sort_menu = self.sort_menu = tk.Menu(sort_button, tearoff=False)
        self.sort_labels = {}
        sort_button.configure(menu=sort_menu)
        for label, field in (
            ('field.name', 'name'), ('sort.type', 'type'), ('sort.size', 'size'),
            *((f'sort.{field}', field) for field in self.DATE_COLUMNS),
        ):
            sort_menu.add_radiobutton(
                label=label, value=field, variable=self.sort_field, command=self.sort_rows,
            )
            self.sort_labels[sort_menu.index('end')] = label
        sort_menu.add_separator()
        for label, descending in (('sort.ascending', False), ('sort.descending', True)):
            sort_menu.add_radiobutton(
                label=label, value=descending, variable=self.sort_descending, command=self.sort_rows,
            )
            self.sort_labels[sort_menu.index('end')] = label
        style = ttk.Style(self)
        style.configure('FolderPreview.Treeview', rowheight=self.THUMBNAIL_SIZE + 8)
        style.layout('FolderPreview.Treeview.Item', [
            ('Treeitem.padding', {'sticky': 'nsew', 'children': [
                ('Treeitem.image', {'side': 'right', 'sticky': ''}),
                ('Treeitem.text', {'side': 'left', 'sticky': 'w'}),
            ]}),
        ])
        table = ctk.CTkFrame(body, fg_color='transparent')
        table.grid(row=1, column=0, columnspan=4, sticky='nsew')
        table.columnconfigure(1, weight=1)
        table.rowconfigure(0, weight=1)

        self.number_font = tkfont.Font(self, family='Segoe UI', size=12, weight='bold')
        self.number_tree = ttk.Treeview(
            table, show='headings', columns=('number',), selectmode='none',
            style='FolderPreview.Treeview',
        )
        self.number_tree.heading('number', text='№', anchor='center')
        self.number_tree.column('number', anchor='center', stretch=False)
        self.number_tree.tag_configure('number', font=self.number_font)
        self.resize_number_column(0)
        self.number_tree.grid(row=0, column=0, sticky='ns')

        self.tree = ttk.Treeview(
            table, show='tree headings', columns=('filename', *self.DATE_COLUMNS),
            displaycolumns=('filename', *self.DATE_COLUMNS),
            selectmode='none', style='FolderPreview.Treeview',
        )
        self.tree.column('#0', width=self.THUMBNAIL_SIZE + 42, minwidth=self.THUMBNAIL_SIZE + 42, stretch=False)
        self.tree.column('filename', width=230, minwidth=80, stretch=False)
        self.tree.heading('filename', command=lambda: self.sort_by('name'))
        for field in self.DATE_COLUMNS:
            self.tree.column(field, width=174, minwidth=110, stretch=False)
            self.tree.heading(field, command=lambda field=field: self.sort_by(field))
        self.tree.grid(row=0, column=1, sticky='nsew')
        scrollbar = ctk.CTkScrollbar(
            body, orientation='vertical', command=self.tree.yview, button_color=BORDER, button_hover_color=HOVER,
        )
        scrollbar.grid(row=1, column=4, sticky='ns')
        horizontal = ctk.CTkScrollbar(
            body, orientation='horizontal', command=self.tree.xview, button_color=BORDER, button_hover_color=HOVER,
        )
        horizontal.grid(row=2, column=0, columnspan=4, sticky='ew')
        def scroll_rows(first, last):
            scrollbar.set(first, last)
            self.number_tree.yview_moveto(first)

        self.tree.configure(yscrollcommand=scroll_rows, xscrollcommand=horizontal.set)
        self.number_tree.bind('<ButtonRelease-1>', self.select_numbered_row)
        self.number_tree.bind('<Double-1>', self.open_numbered_folder)
        self.number_tree.bind('<Button-3>', self.open_file_menu)
        self.number_tree.bind('<MouseWheel>', self.scroll_from_numbers)
        self.number_tree.bind('<Button-4>', self.scroll_from_numbers)
        self.number_tree.bind('<Button-5>', self.scroll_from_numbers)
        self.context_menu = tk.Menu(self.tree, tearoff=False)
        self.context_file = None
        self.context_menu.add_command(command=self.copy_file_name)
        if os.name == 'nt':
            self.context_menu.add_command(command=self.show_file_properties)
        self.tree.bind('<Button-3>', self.open_file_menu)
        self.tree.bind('<Double-1>', self.open_clicked_folder)
        self.tree.bind('<ButtonPress-1>', self.begin_column_drag)
        self.tree.bind('<B1-Motion>', self.move_column_drag)
        self.tree.bind('<ButtonRelease-1>', self.release_tree_click)
        self.tree.bind('<Return>', self.open_selected_folder)
        self.tree.bind('<space>', lambda _event: self.select_row(self.tree.focus()))
        self.status = ctk.CTkLabel(body, justify='left', font=FONT, text_color=MUTED)
        self.status.grid(row=3, column=0, columnspan=5, sticky='ew', pady=(8, 0))
        self.update_language()
        self.update_theme()

    def update_theme(self):
        selection = active_color(SELECTION)
        for tree in (self.tree, self.number_tree):
            tree.tag_configure('chosen', background=active_color(('#dbeafe', SELECTION[1])),
                               foreground=active_color(('#19365c', WHITE)))
        for menu in (self.sort_menu, self.context_menu):
            menu.configure(background=active_color(PANEL), foreground=active_color(TEXT),
                           activebackground=selection, activeforeground=WHITE)
        self.folder_icon = self.make_icon(folder=True)
        self.file_icon = self.make_icon(folder=False)
        self.up_icon = self.make_up_icon()
        self.up_button.configure(image=self.up_icon)
        self.explorer_icon = self.make_explorer_icon()
        self.explorer_button.configure(image=self.explorer_icon)
        for row in self.folders:
            self.tree.item(row, image=self.folder_icon)
        for row in self.entries:
            if row not in self.folders and (row in self.selected_rows or row not in self.images):
                self.update_file_row(row)

    def update_language(self):
        self.heading.configure(text=self.translate('heading.folder_contents'))
        self.up_button.configure(text=self.translate('button.parent_folder'))
        self.explorer_button.configure(text=self.translate('button.open_explorer'))
        self.sort_button.configure(text=self.translate('menu.sort'))
        for index, label in self.sort_labels.items():
            self.sort_menu.entryconfigure(index, label=self.translate(label))
        self.context_menu.entryconfigure(0, label=self.translate('menu.copy_filename'))
        if os.name == 'nt':
            self.context_menu.entryconfigure(1, label=self.translate('menu.file_properties'))
        self.tree.heading('filename', text=self.translate('field.name'))
        for field in self.DATE_COLUMNS:
            self.tree.heading(field, text=self.translate(f'sort.{field}'))
        self.update_status()

    def update_status(self):
        self.status.configure(text='\n'.join(
            self.translate(message, **self.folder_values) for message in self.folder_messages
        ))

    def make_icon(self, folder):
        icon = tk.PhotoImage(master=self, width=44, height=44)
        if folder:
            icon.put(active_color(ACCENT_HOVER), to=(6, 11, 20, 18))
            icon.put(active_color(ACCENT), to=(6, 15, 38, 34))
        else:
            icon.put(active_color(('#658dbc', '#89a0ac')), to=(11, 6, 33, 38))
            icon.put(active_color(('#e5f0ff', '#233641')), to=(12, 7, 32, 37))
            for y in (16, 21, 26):
                icon.put(active_color(('#315a9c', '#8ccbbb')), to=(16, y, 28, y + 1))
        return icon

    def make_up_icon(self):
        icon = tk.PhotoImage(master=self, width=22, height=20)
        icon.put(active_color(ACCENT_HOVER), to=(2, 4, 10, 10))
        icon.put(active_color(ACCENT), to=(2, 7, 20, 17))
        icon.put(active_color(ACCENT_TEXT), to=(10, 9, 12, 15))
        for offset in range(4):
            icon.put(active_color(ACCENT_TEXT), to=(10 - offset, 7 + offset, 12 + offset, 8 + offset))
        return icon

    def make_explorer_icon(self):
        icon = tk.PhotoImage(master=self, width=22, height=20)
        icon.put(active_color(ACCENT_HOVER), to=(2, 4, 10, 9))
        icon.put(active_color(ACCENT), to=(2, 7, 20, 17))
        icon.put(active_color(ACCENT_TEXT), to=(13, 7, 19, 9))
        icon.put(active_color(ACCENT_TEXT), to=(17, 8, 19, 13))
        for offset in range(6):
            icon.put(active_color(ACCENT_TEXT), to=(11 + offset, 13 - offset, 13 + offset, 15 - offset))
        return icon

    def show_folder(self, folder):
        self.cancel_thumbnails()
        self.cancel_dates()
        self.dates.clear()
        self.tree.xview_moveto(0)
        self.tree.delete(*self.tree.get_children())
        self.number_tree.delete(*self.number_tree.get_children())
        self.resize_number_column(0)
        self.images.clear()
        self.selection_images.clear()
        self.thumbnail_count = 0
        self.folders.clear()
        self.entries.clear()
        self.selected_rows.clear()
        self.highlighted_folder = None
        self.folder = None
        self.up_button.state(['disabled'])
        self.explorer_button.state(['disabled'])
        self.folder_values = {}
        if folder is None:
            self.folder_messages = ['status.choose_folder']
            self.update_status()
            return
        self.list_folder(folder)

    def cancel_thumbnails(self):
        if self.thumbnail_job is not None:
            self.after_cancel(self.thumbnail_job)
            self.thumbnail_job = None
        if self.pending_frame is not None:
            self.pending_frame.cancel()
            self.pending_frame = None

    def cancel_dates(self):
        if self.date_job is not None:
            self.after_cancel(self.date_job)
            self.date_job = None
        if self.pending_dates is not None:
            self.pending_dates.cancel()
            self.pending_dates = None

    def destroy(self):
        self.cancel_thumbnails()
        self.cancel_dates()
        self.date_worker.shutdown(wait=False, cancel_futures=True)
        self.frame_worker.shutdown(wait=False, cancel_futures=True)
        super().destroy()

    def list_folder(self, folder):
        try:
            entries = [(entry, entry.is_dir()) for entry in folder.iterdir()]
        except (OSError, ValueError):
            self.folder_messages = ['status.folder_unavailable']
            self.update_status()
            return

        self.folder = folder
        self.explorer_button.state(['!disabled'])
        if folder.parent != folder:
            self.up_button.state(['!disabled'])
        thumbnails = []
        media_dates = []
        missing_decoder = False
        for entry, is_folder in entries:
            icon = self.folder_icon if is_folder else self.file_icon
            row = self.tree.insert('', 'end', values=(entry.name,), image=icon)
            self.entries[row] = entry
            self.number_tree.insert('', 'end', iid=row, tags=('number',))
            try:
                info = entry.stat()
            except OSError:
                self.dates[row] = {}
            else:
                self.dates[row] = {
                    'created': getattr(info, 'st_birthtime', info.st_ctime if os.name == 'nt' else None),
                    'modified': info.st_mtime,
                }
            self.update_date_cells(row)
            if is_folder:
                self.folders[row] = entry
                continue
            suffix = entry.suffix.lower()
            if suffix in self.VIDEO_SUFFIXES:
                if get_ffmpeg_exe is not None:
                    media_dates.append((row, read_video_dates))
                if get_ffmpeg_exe is None:
                    missing_decoder = True
                else:
                    thumbnails.append((row, entry))
            elif suffix in self.IMAGE_SUFFIXES or suffix in self.JPEG_SUFFIXES:
                if Image is not None:
                    media_dates.append((row, read_photo_dates))
                if (Image is not None or suffix in {'.png', '.gif'}
                        or (suffix in self.JPEG_SUFFIXES and get_ffmpeg_exe is not None)):
                    thumbnails.append((row, entry))
                else:
                    missing_decoder = True
        self.folder_messages = ['status.item_count' if entries else 'status.empty_folder']
        self.folder_values = {'count': len(entries)}
        if missing_decoder:
            self.folder_messages.append('status.missing_decoder')
        self.thumbnail_count = len(thumbnails)
        if thumbnails:
            self.folder_messages.append('status.loading_thumbnails')
        self.update_status()
        self.resize_number_column(len(entries) - len(self.folders))
        self.sort_rows()
        thumbnails.sort(key=lambda item: item[1].suffix.lower() in self.VIDEO_SUFFIXES)
        self.load_thumbnails(iter(thumbnails))
        self.load_dates(iter(media_dates))

    def update_date_cells(self, row):
        for field in self.DATE_COLUMNS:
            value = self.dates[row].get(field)
            text = '' if value is None else datetime.fromtimestamp(value).strftime('%Y-%m-%d %H:%M:%S')
            self.tree.set(row, field, text)

    def load_dates(self, rows):
        item = next(rows, None)
        if item is None:
            self.date_job = None
            if self.sort_field.get() in ('taken', 'media_created'):
                self.sort_rows()
            return
        row, reader = item
        self.pending_dates = self.date_worker.submit(reader, self.entries[row])
        self.date_job = self.after(25, self.show_dates, row, rows)

    def show_dates(self, row, rows):
        if not self.pending_dates.done():
            self.date_job = self.after(25, self.show_dates, row, rows)
            return
        self.dates[row].update(self.pending_dates.result())
        self.pending_dates = None
        self.update_date_cells(row)
        self.load_dates(rows)

    def sort_by(self, field):
        descending = field == self.sort_field.get() and not self.sort_descending.get()
        self.sort_field.set(field)
        self.sort_descending.set(descending)
        self.sort_rows()

    def sort_rows(self):
        field = self.sort_field.get()
        descending = self.sort_descending.get()

        def sort_value(row):
            entry = self.entries[row]
            if field == 'type':
                return entry.suffix.casefold() if row not in self.folders else ''
            if field == 'size' and row in self.folders:
                return 0
            try:
                info = entry.stat()
            except OSError:
                return -1
            return info.st_size

        rows = sorted(
            self.entries, key=lambda row: natural_key(self.entries[row].name),
            reverse=descending if field not in self.DATE_COLUMNS else False,
        )
        if field in self.DATE_COLUMNS:
            def date_key(row):
                value = self.dates[row].get(field)
                return (value is None, 0 if value is None else -value if descending else value)

            rows.sort(key=date_key)
        elif field != 'name':
            rows.sort(key=sort_value, reverse=descending)
        rows.sort(key=lambda row: row not in self.folders)
        self.tree.set_children('', *rows)
        self.number_tree.set_children('', *rows)
        for index, row in enumerate(rows[len(self.folders):], start=1):
            self.number_tree.set(row, 'number', index)
        self.number_tree.yview_moveto(self.tree.yview()[0])

    def load_thumbnails(self, thumbnails):
        for _ in range(8):
            item = next(thumbnails, None)
            if item is None:
                self.thumbnail_job = None
                if self.thumbnail_count:
                    self.folder_messages[-1] = 'status.thumbnails_loaded'
                    self.folder_values.update(loaded=len(self.images), total=self.thumbnail_count)
                    self.update_status()
                return
            row, entry = item
            suffix = entry.suffix.lower()
            thumbnail = None if suffix in self.VIDEO_SUFFIXES else self.read_thumbnail(entry)
            if thumbnail is None and get_ffmpeg_exe is not None and (
                suffix in self.VIDEO_SUFFIXES or suffix in self.JPEG_SUFFIXES
            ):
                self.pending_frame = self.frame_worker.submit(read_media_frame, entry, self.THUMBNAIL_SIZE)
                self.thumbnail_job = self.after(25, self.show_media_frame, row, thumbnails)
                return
            self.set_thumbnail(row, thumbnail)
        self.thumbnail_job = self.after(10, self.load_thumbnails, thumbnails)

    def show_media_frame(self, row, thumbnails):
        if not self.pending_frame.done():
            self.thumbnail_job = self.after(25, self.show_media_frame, row, thumbnails)
            return
        frame = self.pending_frame.result()
        self.pending_frame = None
        if frame:
            try:
                self.set_thumbnail(row, tk.PhotoImage(master=self, data=frame, format='png'))
            except tk.TclError:
                pass
        self.load_thumbnails(thumbnails)

    def set_thumbnail(self, row, thumbnail):
        if thumbnail is not None:
            self.images[row] = thumbnail
            self.update_file_row(row)

    def update_file_row(self, row):
        thumbnail = self.images.get(row, self.file_icon)
        number = self.selected_rows.get(row)
        self.highlight_row(row, number is not None)
        if number is None:
            self.tree.item(row, image=thumbnail, text='')
            self.selection_images.pop(row, None)
            return
        if ImageDraw is None:
            label = chr(0x245F + number) if number <= 20 else f'({number})'
            self.tree.item(row, image=thumbnail, text=label)
            return

        diameter = 32
        badge = Image.new('RGBA', (diameter * 2, diameter * 2))
        draw = ImageDraw.Draw(badge)
        draw.ellipse((1, 1, 62, 62), fill=active_color(ACCENT), outline=active_color(('#a8c8f4', '#6cdbbb')), width=3)
        label = str(number)
        font = ImageFont.load_default(size=min(30, 84 // len(label)))
        draw.text((32, 32), label, font=font, fill=active_color(ACCENT_TEXT), anchor='mm', stroke_width=1)
        badge = badge.resize((diameter, diameter), Image.Resampling.LANCZOS)
        badge_image = ImageTk.PhotoImage(badge, master=self)
        size = self.THUMBNAIL_SIZE
        combined = tk.PhotoImage(master=self, width=diameter + 6 + size, height=size)
        # Both Tk and Pillow thumbnails expose a Tk image name for copying.
        combined.tk.call(str(combined), 'copy', str(badge_image), '-to', 0, (size - diameter) // 2)
        combined.tk.call(
            str(combined), 'copy', str(thumbnail), '-to',
            diameter + 6 + (size - thumbnail.width()) // 2, (size - thumbnail.height()) // 2,
        )
        self.selection_images[row] = combined
        self.tree.item(row, image=combined, text='')

    def read_thumbnail(self, entry):
        try:
            if Image is not None:
                try:
                    with Image.open(entry) as source:
                        thumbnail = ImageOps.exif_transpose(source)
                        thumbnail.thumbnail((self.THUMBNAIL_SIZE, self.THUMBNAIL_SIZE))
                        return ImageTk.PhotoImage(thumbnail, master=self)
                except Image.DecompressionBombError:
                    return None

            if entry.suffix.lower() in {'.png', '.gif'}:
                source = tk.PhotoImage(master=self, file=str(entry))
                largest_side = max(source.width(), source.height())
                factor = (largest_side + self.THUMBNAIL_SIZE - 1) // self.THUMBNAIL_SIZE
                return source.subsample(factor)
        except (OSError, ValueError, tk.TclError):
            return None

    def open_file_menu(self, event):
        entry = self.entries.get(self.tree.identify_row(event.y))
        if entry is None or not entry.is_file():
            return
        self.context_file = entry
        try:
            self.context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.context_menu.grab_release()

    def copy_file_name(self):
        entry = self.context_file
        if entry is None:
            return
        self.clipboard_clear()
        self.clipboard_append(entry.name.removesuffix(file_suffix(entry.name)))

    def show_file_properties(self):
        entry = self.context_file
        if entry is None:
            return
        parent = self.winfo_toplevel()
        # SHOP_FILEPATH tells the Windows Shell that the argument is a full file path.
        shop_filepath = 2
        properties = ctypes.windll.shell32.SHObjectProperties
        properties.argtypes = (wintypes.HWND, wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR)
        properties.restype = wintypes.BOOL
        if not entry.is_file() or not properties(parent.winfo_id(), shop_filepath, str(entry), None):
            messagebox.showerror(
                self.translate('menu.file_properties'), self.translate('error.file_properties'), parent=parent,
            )

    def open_in_explorer(self):
        if self.folder is None:
            return
        try:
            os.startfile(str(self.folder), 'explore')
        except OSError:
            messagebox.showerror(
                self.translate('button.open_explorer'), self.translate('error.open_explorer'),
                parent=self.winfo_toplevel(),
            )

    def go_up(self):
        if self.folder is not None:
            self.navigate(self.folder.parent)

    def selected_files(self):
        return tuple(self.entries[row] for row in self.selected_rows)

    def heading_field(self, event):
        if self.tree.identify_region(event.x, event.y) not in ('heading', 'separator'):
            return None
        column = self.tree.identify_column(event.x)
        return self.tree.column(column, 'id') if column and column != '#0' else None

    def begin_column_drag(self, event):
        if self.tree.identify_region(event.x, event.y) == 'heading':
            field = self.heading_field(event)
            if field is not None:
                self.column_drag = (field, event.x_root)
                return 'break'

    def move_column_drag(self, event):
        if self.column_drag is not None:
            _, start = self.column_drag
            if abs(event.x_root - start) >= 6:
                self.tree.configure(cursor='fleur')
            return 'break'

    def release_tree_click(self, event):
        if self.column_drag is None:
            self.select_row(self.tree.identify_row(event.y))
            return

        field, start = self.column_drag
        self.column_drag = None
        self.tree.configure(cursor='')
        target = self.heading_field(event)
        if target is None:
            return 'break'
        if abs(event.x_root - start) < 6:
            if target == field:
                self.sort_by('name' if field == 'filename' else field)
        elif target != field:
            columns = list(self.tree['displaycolumns'])
            index = columns.index(target)
            columns.remove(field)
            columns.insert(index, field)
            self.tree.configure(displaycolumns=columns)
        return 'break'

    def resize_number_column(self, file_count):
        digits = '9' * len(str(file_count))
        width = max(self.number_font.measure(digits), self.number_font.measure('№')) + 14
        self.number_tree.column('number', width=width, minwidth=width - 8)

    def scroll_from_numbers(self, event):
        if event.num in (4, 5):
            self.tree.event_generate(f'<Button-{event.num}>')
        else:
            self.tree.event_generate('<MouseWheel>', delta=event.delta)
        return 'break'

    def select_numbered_row(self, event):
        row = self.number_tree.identify_row(event.y)
        if row:
            self.tree.focus_set()
            self.select_row(row)

    def open_numbered_folder(self, event):
        self.open_folder(self.number_tree.identify_row(event.y))

    def highlight_row(self, row, selected):
        tags = ('chosen',) if selected else ()
        self.tree.item(row, tags=tags)
        self.number_tree.item(row, tags=('number', *tags))

    def highlight_folder(self, row=None):
        if self.highlighted_folder is not None:
            self.highlight_row(self.highlighted_folder, False)
        self.highlighted_folder = row
        if row is not None:
            self.highlight_row(row, True)

    def select_row(self, row):
        if row in self.folders:
            self.tree.focus(row)
            self.highlight_folder(row)
            return
        if row not in self.entries or not self.entries[row].is_file():
            return
        self.highlight_folder()
        self.tree.focus(row)
        if row in self.selected_rows:
            del self.selected_rows[row]
            self.update_file_row(row)
        else:
            self.selected_rows[row] = 0
        for index, selected_row in enumerate(self.selected_rows, start=1):
            if self.selected_rows[selected_row] != index:
                self.selected_rows[selected_row] = index
                self.update_file_row(selected_row)

    def open_clicked_folder(self, event):
        if self.tree.identify_region(event.x, event.y) == 'heading':
            return self.begin_column_drag(event)
        self.open_folder(self.tree.identify_row(event.y))

    def open_selected_folder(self, _event):
        self.open_folder(self.tree.focus())

    def open_folder(self, row):
        if row in self.folders:
            self.navigate(self.folders[row])
