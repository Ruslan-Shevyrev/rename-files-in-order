"""Look up interface messages by key, with Russian as the fallback."""

from .translations import CATALOGS, DEFAULT_LANGUAGE, LANGUAGES


def translate(language, key, **values):
    fallback = CATALOGS[DEFAULT_LANGUAGE].MESSAGES
    messages = CATALOGS.get(language, CATALOGS[DEFAULT_LANGUAGE]).MESSAGES
    return messages.get(key, fallback.get(key, key)).format(**values)
