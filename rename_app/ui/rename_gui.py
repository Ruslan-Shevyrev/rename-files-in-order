import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from .. import ASSETS_DIR
from .chevron_option_menu import ChevronOptionMenu
from .folder_preview import FolderPreview
from ..localization import DEFAULT_LANGUAGE, LANGUAGES, translate
from ..renamer import rename_files
from .ui_theme import (
    ACCENT, ACCENT_TEXT, BACKGROUND, BORDER, FIELD, FONT, HEADING_FONT, HOVER, MUTED, PANEL_STYLE,
    TEXT, active_color, button, configure_native_widgets, entry,
)


def handle_clipboard_shortcut(event):
    # Windows virtual key codes stay the same when the keyboard layout changes.
    shortcuts = {0x43: '<<Copy>>', 0x58: '<<Cut>>', 0x56: '<<Paste>>'}
    # Leave Ctrl+Alt (including AltGr) available for text input.
    if event.state & 0x20008:
        return
    action = shortcuts.get(event.keycode)
    if action is not None:
        event.widget.event_generate(action)
        return 'break'


def run():
    ctk.set_appearance_mode('Dark')
    root = ctk.CTk(fg_color=BACKGROUND)
    configure_native_widgets(root)
    root.title('Rename in Order')
    if root.tk.call('tk', 'windowingsystem') == 'win32':
        root.iconbitmap(str(ASSETS_DIR / 'rename-icon.ico'))
    else:
        root.iconphoto(True, tk.PhotoImage(master=root, file=str(ASSETS_DIR / 'rename-icon.png')))
    root.geometry('1080x560')
    root.minsize(760, 360)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)

    panes = tk.PanedWindow(
        root, orient='horizontal', sashwidth=10, borderwidth=0, background=active_color(BACKGROUND),
    )
    panes.grid(sticky='nsew', padx=12, pady=12)
    form_panel = ctk.CTkFrame(panes, **PANEL_STYLE)
    form = ctk.CTkFrame(form_panel, fg_color='transparent')
    form.pack(fill='both', expand=True, padx=20, pady=20)
    form.columnconfigure(1, weight=1)
    initial_folder = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else ASSETS_DIR.parent
    path = tk.StringVar(value=str(initial_folder))
    name = tk.StringVar()
    start_number = tk.StringVar(value='1')
    append_remaining = tk.BooleanVar(value=False)
    status = tk.StringVar()
    language_codes = {label: code for code, label in LANGUAGES.items()}
    language = tk.StringVar(value=LANGUAGES[DEFAULT_LANGUAGE])
    last_count = None
    labels = []

    def current_language():
        return language_codes[language.get()]

    def tr(message, **values):
        return translate(current_language(), message, **values)

    def localized(widget, message):
        labels.append((widget, message))
        widget.configure(text=tr(message))
        return widget

    def update_language(_choice):
        for widget, message in labels:
            widget.configure(text=tr(message))
        preview.update_language()
        update_status()

    def update_theme(mode):
        ctk.set_appearance_mode(mode)
        panes.configure(background=active_color(BACKGROUND))
        configure_native_widgets(root)
        preview.update_theme()

    def update_status():
        status.set('' if last_count is None else tr('status.renamed', count=last_count))
    refresh_job = None

    preview = FolderPreview(panes, lambda folder: path.set(str(folder)), tr)
    panes.add(preview, width=460, minsize=280, stretch='always')
    panes.add(form_panel, width=615, minsize=380, stretch='always')

    def refresh_preview():
        nonlocal refresh_job
        if refresh_job is not None:
            root.after_cancel(refresh_job)
            refresh_job = None
        folder = path.get().strip()
        preview.show_folder(Path(folder).absolute() if folder else None)

    def schedule_refresh(*_args):
        nonlocal refresh_job
        if refresh_job is not None:
            root.after_cancel(refresh_job)
        refresh_job = root.after(300, refresh_preview)

    path.trace_add('write', schedule_refresh)
    refresh_preview()

    def choose_folder():
        selected = filedialog.askdirectory(parent=root, title=tr('dialog.choose_folder'))
        if selected:
            path.set(selected)
            refresh_preview()

    def submit():
        nonlocal last_count
        last_count = None
        update_status()
        try:
            folder = path.get().strip()
            if not folder:
                raise ValueError(tr('error.folder_required'))
            try:
                first_number = int(start_number.get())
            except ValueError:
                raise ValueError(tr('error.start_number')) from None
            folder = Path(folder).absolute()
            selected = preview.selected_files() if folder == preview.folder else ()
            last_count = rename_files(
                folder, name.get().strip(), start_number=first_number,
                selected_files=selected, append_remaining=append_remaining.get(),
                language=current_language(),
            )
        except (OSError, ValueError) as error:
            messagebox.showerror(tr('error.rename'), str(error), parent=root)
            return
        update_status()
        refresh_preview()

    header = ctk.CTkFrame(form, fg_color='transparent')
    header.grid(row=0, column=0, columnspan=3, sticky='ew', pady=(0, 18))
    appearance = ctk.CTkFrame(header, fg_color='transparent')
    language_picker = ChevronOptionMenu(
        appearance, variable=language, values=list(LANGUAGES.values()), command=update_language,
        font=FONT, dropdown_font=FONT, width=112, height=34, corner_radius=8,
        fg_color=FIELD, button_color=FIELD, button_hover_color=HOVER, text_color=TEXT,
        dropdown_fg_color=FIELD, dropdown_hover_color=HOVER, dropdown_text_color=TEXT,
    )
    language_picker.pack(side='left')
    theme_picker = ChevronOptionMenu(
        appearance, values=['Dark', 'Light'], command=update_theme,
        font=FONT, dropdown_font=FONT, width=105, height=34, corner_radius=8,
        fg_color=FIELD, button_color=FIELD, button_hover_color=HOVER, text_color=TEXT,
        dropdown_fg_color=FIELD, dropdown_hover_color=HOVER, dropdown_text_color=TEXT,
    )
    theme_picker.pack(side='left', padx=(8, 0))
    theme_picker.set(ctk.get_appearance_mode())
    heading = localized(ctk.CTkLabel(header, font=HEADING_FONT, text_color=TEXT), 'heading.settings')
    header.columnconfigure(0, weight=1)
    appearance.grid(row=0, column=1, sticky='e')
    heading.grid(row=0, column=0, sticky='w')

    def fit_header(event):
        stacked = event.width < heading.winfo_reqwidth() + appearance.winfo_reqwidth() + 12
        heading.grid_configure(row=int(stacked), columnspan=2 if stacked else 1)

    header.bind('<Configure>', fit_header)
    localized(ctk.CTkLabel(form, font=FONT, text_color=TEXT), 'field.folder').grid(row=1, column=0, sticky='w')
    path_entry = entry(form, textvariable=path, width=180)
    path_entry.grid(row=1, column=1, sticky='ew', padx=8)
    path_entry.bind('<Return>', lambda _event: refresh_preview())
    localized(button(form, command=choose_folder), 'button.browse').grid(row=1, column=2)
    localized(ctk.CTkLabel(form, font=FONT, text_color=TEXT), 'field.name').grid(row=2, column=0, sticky='w', pady=10)
    name_entry = entry(form, textvariable=name)
    name_entry.grid(row=2, column=1, sticky='ew', padx=8, pady=10)
    localized(ctk.CTkLabel(form, font=FONT, text_color=TEXT), 'field.start_number').grid(row=3, column=0, sticky='w')
    start_number_entry = entry(form, textvariable=start_number, width=80)
    start_number_entry.grid(row=3, column=1, sticky='w', padx=8)
    localized(
        ctk.CTkCheckBox(
            form, variable=append_remaining, onvalue=True, offvalue=False,
            font=FONT, text_color=TEXT, fg_color=ACCENT, hover_color=HOVER,
            border_color=BORDER, checkmark_color=ACCENT_TEXT, checkbox_width=20, checkbox_height=20,
        ), 'option.append_remaining',
    ).grid(row=4, column=1, columnspan=2, sticky='w', padx=8, pady=(12, 0))
    localized(button(form, primary=True, command=submit), 'button.rename').grid(
        row=5, column=1, columnspan=2, sticky='e', pady=(18, 8)
    )
    ctk.CTkLabel(form, textvariable=status, font=FONT, text_color=MUTED).grid(
        row=6, column=0, columnspan=3, sticky='w'
    )
    if root.tk.call('tk', 'windowingsystem') == 'win32':
        for field in (path_entry, name_entry, start_number_entry):
            field.bind('<Control-KeyPress>', handle_clipboard_shortcut)
    path_entry.focus_set()
    if root.tk.call('tk', 'windowingsystem') == 'win32':
        root.after_idle(root.state, 'zoomed')
    root.mainloop()
