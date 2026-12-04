import tkinter as tk
from tkinter import ttk

import customtkinter as ctk


# CustomTkinter colors are ordered as (light, dark).
BACKGROUND = ('#f0f2f8', '#101922')
PANEL = ('#f8f9fd', '#14202a')
FIELD = ('#ffffff', '#182630')
BORDER = ('#b7c1d4', '#405460')
PANEL_BORDER = ('#c6cede', '#2b3d49')
TEXT = ('#20263a', '#f3f8fc')
MUTED = ('#4f5c73', '#aebfc9')
DISABLED = ('#67758a', '#82949f')
ACCENT = ('#315a9c', '#54c8a7')
ACCENT_HOVER = ('#264a82', '#6cdbbb')
HOVER = ('#e6e9f7', '#263a46')
TABLE = ('#ffffff', '#121e27')
TABLE_BORDER = ('#cbd3e3', '#344955')
TABLE_HEADING = ('#e8ecf6', '#192b36')
TABLE_HEADING_HOVER = ('#dde2f2', '#263d48')
TABLE_HEADING_PRESSED = ('#cfd6ed', '#31525b')
SELECTION = ('#5e2cb8', '#24564e')
WHITE = '#ffffff'
ACCENT_TEXT = (WHITE, '#101922')
FONT = ('Segoe UI', 13)
HEADING_FONT = ('Segoe UI', 18, 'bold')
PANEL_STYLE = dict(fg_color=PANEL, border_color=PANEL_BORDER, border_width=1, corner_radius=12)


def active_color(colors):
    return colors[ctk.get_appearance_mode() == 'Dark']


def configure_native_widgets(root):
    panel, field, border, text, hover, disabled, table, table_border, selection = map(
        active_color, (PANEL, FIELD, BORDER, TEXT, HOVER, DISABLED, TABLE, TABLE_BORDER, SELECTION),
    )
    style = ttk.Style(root)
    if style.theme_use() != 'clam':
        style.theme_use('clam')
    style.configure('.', background=panel, foreground=text, font=('Segoe UI', 10))
    for name in ('TButton', 'TMenubutton'):
        style.configure(name, background=field, bordercolor=border, lightcolor=field,
                        darkcolor=field, arrowcolor=text, padding=(10, 7))
        style.map(name, background=[('pressed', selection), ('active', hover)],
                  foreground=[('disabled', disabled)])
    style.configure('FolderPreview.Treeview', background=table, fieldbackground=table,
                    foreground=text, bordercolor=table_border, lightcolor=table, darkcolor=table)

    heading = active_color(TABLE_HEADING)
    heading_states = [('pressed', active_color(TABLE_HEADING_PRESSED)),
                      ('active', active_color(TABLE_HEADING_HOVER))]
    style.configure('Treeview.Heading', background=heading, foreground=text,
                    bordercolor=table_border, lightcolor=heading, darkcolor=heading)
    style.map('Treeview.Heading', background=heading_states, lightcolor=heading_states,
              darkcolor=heading_states, foreground=[('pressed', text), ('active', text)])


def button(parent, *, primary=False, **options):
    return ctk.CTkButton(
        parent, font=FONT, text_color=ACCENT_TEXT if primary else TEXT, text_color_disabled=DISABLED,
        fg_color=ACCENT if primary else FIELD, hover_color=ACCENT_HOVER if primary else HOVER,
        border_width=0 if primary else 1, border_color=BORDER, corner_radius=8,
        width=110, height=34, **options,
    )


def entry(parent, **options):
    return ctk.CTkEntry(
        parent, font=FONT, text_color=TEXT, fg_color=FIELD, border_color=BORDER,
        border_width=1, corner_radius=8, height=34, **options,
    )


def add_tooltip(button):
    """Show the button's localized label after a short hover."""
    pending = None
    popup = None

    def show():
        nonlocal pending, popup
        pending = None
        popup = tk.Toplevel(button)
        popup.withdraw()
        popup.overrideredirect(True)
        popup.transient(button.winfo_toplevel())
        label = tk.Label(
            popup, text=button.cget('text'), font=FONT,
            background=active_color(FIELD), foreground=active_color(TEXT),
            highlightbackground=active_color(BORDER), highlightthickness=1, padx=8, pady=4,
        )
        label.pack()
        popup.update_idletasks()
        x = button.winfo_rootx()
        y = button.winfo_rooty() + button.winfo_height() + 5
        popup.geometry(f'+{x}+{y}')
        popup.deiconify()

    def hide(_event=None):
        nonlocal pending, popup
        if pending is not None:
            button.after_cancel(pending)
            pending = None
        if popup is not None:
            popup.destroy()
            popup = None

    def schedule(_event):
        nonlocal pending
        hide()
        pending = button.after(450, show)

    button.bind('<Enter>', schedule, add='+')
    for event in ('<Leave>', '<ButtonPress>', '<Destroy>'):
        button.bind(event, hide, add='+')
