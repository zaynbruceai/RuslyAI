from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    WebAppInfo,
)

from app.config import settings
from app.i18n import t
from app.plans import PLAN_ORDER, PLANS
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
        "uz": ("📶 Daraja", "🎭 Personaj", "🔊 Ovoz yoq/o'ch", "🌐 Til", "🧹 Suhbatni tozalash"),
        "ru": ("📶 Уровень", "🎭 Персонаж", "🔊 Голос вкл/выкл", "🌐 Язык", "🧹 Сбросить чат"),
        "en": ("📶 Level", "🎭 Persona", "🔊 Voice on/off", "🌐 Language", "🧹 Reset chat"),
    }
    lvl, per, voice, lang, reset = labels.get(ui_lang, labels["uz"])
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=lvl, callback_data="settings:level")],
            [InlineKeyboardButton(text=per, callback_data="settings:persona")],
            [InlineKeyboardButton(text=voice, callback_data="settings:voice")],
            [InlineKeyboardButton(text=lang, callback_data="settings:lang")],
            [InlineKeyboardButton(text=reset, callback_data="settings:reset")],
        ]
    )


def plans_kb(ui_lang: str) -> InlineKeyboardMarkup:
    """One button per premium plan, e.g. "📅 Weekly — 79 000 so'm". Callback: buy:<plan_id>."""
    rows = [
        [
            InlineKeyboardButton(
                text=t(f"plan_{pid}_btn", ui_lang, price=PLANS[pid].price_label),
                callback_data=f"buy:{pid}",
            )
        ]
        for pid in PLAN_ORDER
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def receipt_review_kb(user_id: int, plan_id: str) -> InlineKeyboardMarkup:
    """Approve / reject buttons sent to admins with a student's payment receipt."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Approve", callback_data=f"paid:{user_id}:{plan_id}"),
                InlineKeyboardButton(text="❌ Reject", callback_data=f"unpaid:{user_id}"),
            ]
        ]
    )


def hello_kb(ui_lang: str) -> ReplyKeyboardMarkup:
    """The single tappable chip under the very first greeting.

    A new student shouldn't have to think of an opening line (or even type one) —
    one tap and the conversation is already running.
    """
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t("hello_chip", ui_lang))]],
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder=t("input_placeholder", ui_lang),
    )


def _panel(view: str, turn_id: int) -> WebAppInfo | None:
    """Mini App deep link for one of the per-message panels (see webapp/static)."""
    base = settings.mini_app_url
    return WebAppInfo(url=f"{base}?v={view}&t={turn_id}") if base else None


def correction_kb(
    turn_id: int, ui_lang: str, with_score: bool, with_explain: bool = True
) -> InlineKeyboardMarkup | None:
    """Buttons under a correction: the "why", and — for voice — the scorecard.

    Flawless speech has nothing to explain, so it only gets the scorecard.
    """
    row = []
    explain = _panel("explain", turn_id) if with_explain else None
    if explain:
        row.append(InlineKeyboardButton(text=t("btn_explain", ui_lang), web_app=explain))
    score = _panel("score", turn_id) if with_score else None
    if score:
        row.append(InlineKeyboardButton(text=t("btn_score", ui_lang), web_app=score))
    return InlineKeyboardMarkup(inline_keyboard=[row]) if row else None


def reply_kb(
    turn_id: int, ui_lang: str, voice: bool, help_used: bool = False
) -> InlineKeyboardMarkup:
    """Buttons under Rusly's reply.

    After a voice reply, "Text" reveals the transcript in the Mini App (tap any
    word for its meaning) — listening first, reading second. "Help" is always
    there for students who don't know what to answer.
    """
    row = []
    panel = _panel("text", turn_id)
    if panel:
        label = t("btn_text", ui_lang) if voice else t("btn_translate", ui_lang)
        row.append(InlineKeyboardButton(text=label, web_app=panel))
    row.append(
        InlineKeyboardButton(
            text=t("btn_help_done" if help_used else "btn_help", ui_lang),
            callback_data=f"help:{turn_id}",
        )
    )
    return InlineKeyboardMarkup(inline_keyboard=[row])
