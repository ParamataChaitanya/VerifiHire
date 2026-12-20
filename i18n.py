"""Centralized JSON-backed localization for English, Telugu, and Hindi."""
from functools import lru_cache
import json
from pathlib import Path

LOCALES_DIR = Path(__file__).resolve().parent / "locales"
LANG_CODES = ("en", "te", "hi")
LANG_LABELS = ("English", "తెలుగు", "हिन्दी")
LOCALE_TAGS = ("en-IN", "te-IN", "hi-IN")


def normalize_lang(lang=None):
    """Return integer language index (0=en, 1=te, 2=hi)."""
    if lang is None:
        return 0
    if isinstance(lang, int):
        return lang if 0 <= lang < len(LANG_CODES) else 0
    key = str(lang).strip().lower()
    if key in LANG_CODES:
        return LANG_CODES.index(key)
    for idx, label in enumerate(LANG_LABELS):
        if key == label.lower():
            return idx
    if key.startswith("te"):
        return 1
    if key.startswith("hi"):
        return 2
    return 0


def lang_code(lang=None):
    return LANG_CODES[normalize_lang(lang)]


def locale_tag(lang=None):
    return LOCALE_TAGS[normalize_lang(lang)]


@lru_cache(maxsize=len(LANG_CODES))
def load_catalog(code):
    code = lang_code(code)
    path = LOCALES_DIR / f"{code}.json"
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def tr(key, lang=None, fallback=None, **kwargs):
    """Look up a localized string with English fallback and safe formatting."""
    idx = normalize_lang(lang)
    catalog = load_catalog(LANG_CODES[idx])
    value = catalog.get(key)
    if value is None and idx != 0:
        value = load_catalog("en").get(key)
    if value is None:
        value = fallback if fallback is not None else key
    if kwargs:
        try:
            return value.format(**kwargs)
        except (KeyError, ValueError):
            return value
    return value


def risk_label(level, lang=None):
    return tr(f"risk.{level}", lang, fallback=str(level))


def check_status_label(status, lang=None):
    return tr(f"status.{status}", lang, fallback=str(status))


def check_name_label(code, lang=None):
    key = f"check_name.{code}"
    val = tr(key, lang, fallback=None)
    if val != key:
        return val
    rule_key = f"rule.{code}.label"
    rule_val = tr(rule_key, lang, fallback=None)
    if rule_val != rule_key:
        return rule_val
    return str(code)


def rule_label(rule_id, lang=None, fallback=None):
    return tr(f"rule.{rule_id}.label", lang, fallback=fallback or str(rule_id))


def rule_action(rule_id, lang=None, fallback=""):
    return tr(f"rule.{rule_id}.action", lang, fallback=fallback)


def onboarding_steps(lang=None):
    """Return the 5 localized onboarding steps as (title, body) tuples."""
    return [
        (tr(f"tour.step{i}_title", lang), tr(f"tour.step{i}_body", lang))
        for i in range(1, 6)
    ]
