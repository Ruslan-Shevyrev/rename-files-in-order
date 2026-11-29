from tkinter import ttk

import customtkinter as ctk


# CustomTkinter colors are ordered as (light, dark).
BACKGROUND = ('#f0f2f8', '#171923')
PANEL = ('#f8f9fd', '#191e2f')
FIELD = ('#ffffff', '#23283c')
BORDER = ('#b7c1d4', '#42495f')
PANEL_BORDER = ('#c6cede', '#30374d')
TEXT = ('#20263a', '#f4f2fb')
MUTED = ('#4f5c73', '#b9bdd1')
DISABLED = ('#67758a', '#9398ad')
ACCENT = ('#315a9c', '#7446ee')
ACCENT_HOVER = ('#264a82', '#895dff')
HOVER = ('#e6e9f7', '#353d55')
TABLE = ('#ffffff', '#1c1e28')
TABLE_BORDER = ('#cbd3e3', '#404250')
SELECTION = ('#5e2cb8', '#513ca0')
WHITE = '#ffffff'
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


def button(parent, *, primary=False, **options):
    return ctk.CTkButton(
        parent, font=FONT, text_color=WHITE if primary else TEXT, text_color_disabled=DISABLED,
        fg_color=ACCENT if primary else FIELD, hover_color=ACCENT_HOVER if primary else HOVER,
        border_width=0 if primary else 1, border_color=BORDER, corner_radius=8,
        width=110, height=34, **options,
    )


def entry(parent, **options):
    return ctk.CTkEntry(
        parent, font=FONT, text_color=TEXT, fg_color=FIELD, border_color=BORDER,
        border_width=1, corner_radius=8, height=34, **options,
    )
