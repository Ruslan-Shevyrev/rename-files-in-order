"""Register new languages here after creating their message dictionaries."""

from . import en, ru


DEFAULT_LANGUAGE = 'ru'
CATALOGS = {'ru': ru, 'en': en}
LANGUAGES = {code: catalog.NAME for code, catalog in CATALOGS.items()}
