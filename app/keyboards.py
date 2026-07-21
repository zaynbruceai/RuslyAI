from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

from app.i18n import t
from app.prompts import LEVELS, PERSONAS


def lang_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇺🇿 O'zbekcha", callback_data="lang:uz"),
                InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang:ru"),
            ]
        ]
    )


def level_kb() -> InlineKeyboardMarkup:
    rows, row = [], []
    for level in LEVELS:
        row.append(InlineKeyboardButton(text=level, callback_data=f"level:{level}"))
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def persona_kb(ui_lang: str) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=cfg.get(ui_lang, cfg["en"]), callback_data=f"persona:{key}")]
        for key, cfg in PERSONAS.items()
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def settings_kb(ui_lang: str) -> InlineKeyboardMarkup:
    labels = {
        "uz": ("📶 Daraja", "🎭 Personaj", "🔊 Ovoz yoq/o'ch", "🧹 Suhbatni tozalash"),
        "ru": ("📶 Уровень", "🎭 Персонаж", "🔊 Голос вкл/выкл", "🧹 Сбросить чат"),
        "en": ("📶 Level", "🎭 Persona", "🔊 Voice on/off", "🧹 Reset chat"),
    }
    lvl, per, voice, reset = labels.get(ui_lang, labels["uz"])
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=lvl, callback_data="settings:level")],
            [InlineKeyboardButton(text=per, callback_data="settings:persona")],
            [InlineKeyboardButton(text=voice, callback_data="settings:voice")],
            [InlineKeyboardButton(text=reset, callback_data="settings:reset")],
        ]
    )


def premium_kb(ui_lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("premium_btn", ui_lang), callback_data="premium:buy")]
        ]
    )


def suggestions_kb(phrases: list[str]):
    """Tappable quick-reply chips: tapping one sends it as the student's message.

    Returns a ReplyKeyboardRemove when there's nothing to suggest, so stale
    chips from a previous turn get cleared.
    """
    phrases = [p for p in (phrases or []) if p][:3]
    if not phrases:
        return ReplyKeyboardRemove()
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=p)] for p in phrases],
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="…",
    )
