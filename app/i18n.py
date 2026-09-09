"""UI strings. Target audience: Uzbek speakers learning Russian.

Offered interface languages: Uzbek (default) and Russian.
English entries are kept only as an internal fallback for t().
"""

STRINGS = {
    "choose_lang": {
        "uz": "🌐 Izohlar va tushuntirishlar tilini tanlang:",
        "ru": "🌐 Выбери язык подсказок и объяснений:",
        "en": "🌐 Pick the language for hints and explanations:",
    },
    "choose_level": {
        "uz": "📶 Darajangizni tanlang (odatda men buni o'zim aniqlayman):",
        "ru": "📶 Выбери свой уровень (обычно я определяю его сам):",
        "en": "📶 Pick your level (normally I work this out on my own):",
    },
    # ---- first contact: no questions, straight into the conversation ----
    "greeting": {
        "uz": "Salom, {name}! Men <b>Rusly</b> — rus tilida suhbatlashish uchun do'stingizman 🙂",
        "ru": "Привет, {name}! Я <b>Rusly</b> — твой друг для практики русского 🙂",
        "en": "Hi {name}! I'm <b>Rusly</b>, your Russian practice buddy 🙂",
    },
    "hello_chip": {
        "uz": "Salom, Rusly! 👋",
        "ru": "Привет, Rusly! 👋",
        "en": "Hello, Rusly! 👋",
    },
    "input_placeholder": {
        "uz": "Yozing yoki ovozli xabar yuboring…",
        "ru": "Напиши или отправь голосовое…",
        "en": "Write or send a voice message…",
    },
    # ---- per-message buttons ----
    "btn_explain": {"uz": "Tushuntirish", "ru": "Объяснить", "en": "Explain"},
    "btn_score": {"uz": "Baho ✅", "ru": "Оценка ✅", "en": "Score ✅"},
    "btn_text": {"uz": "Matn", "ru": "Текст", "en": "Text"},
    "btn_translate": {"uz": "Tarjima", "ru": "Перевод", "en": "Translate"},
    "btn_help": {"uz": "Yordam", "ru": "Помощь", "en": "Help"},
    "btn_help_done": {"uz": "Yordam ✅", "ru": "Помощь ✅", "en": "Help ✅"},
    "no_mistakes": {"uz": "✅ Xatosiz!", "ru": "✅ Без ошибок!", "en": "✅ No mistakes!"},
    # ---- "Help": what to answer ----
    "help_what": {"uz": "Nima deyish mumkin", "ru": "Что ответить", "en": "What to answer"},
    "help_phrases": {"uz": "Foydali iboralar", "ru": "Полезные фразы", "en": "Useful phrases"},
    "help_example": {"uz": "Namuna", "ru": "Пример", "en": "Example"},
    "settings": {
        "uz": "⚙️ <b>Sozlamalar</b>\nDaraja: <b>{level}</b> · Personaj: <b>{persona}</b> · Ovozli javoblar: <b>{voice}</b>",
        "ru": "⚙️ <b>Настройки</b>\nУровень: <b>{level}</b> · Персонаж: <b>{persona}</b> · Голосовые ответы: <b>{voice}</b>",
        "en": "⚙️ <b>Settings</b>\nLevel: <b>{level}</b> · Persona: <b>{persona}</b> · Voice replies: <b>{voice}</b>",
    },
    "on": {"uz": "yoniq", "ru": "вкл", "en": "on"},
    "off": {"uz": "o'chiq", "ru": "выкл", "en": "off"},
    "level_set": {
        "uz": "✅ Daraja: <b>{level}</b>",
        "ru": "✅ Уровень: <b>{level}</b>",
        "en": "✅ Level set to <b>{level}</b>",
    },
    "persona_set": {
        "uz": "✅ Personaj: <b>{persona}</b>",
        "ru": "✅ Персонаж: <b>{persona}</b>",
        "en": "✅ Persona: <b>{persona}</b>",
    },
    "voice_toggled": {
        "uz": "✅ Ovozli javoblar: <b>{state}</b>",
        "ru": "✅ Голосовые ответы: <b>{state}</b>",
        "en": "✅ Voice replies: <b>{state}</b>",
    },
    "limit_reached": {
        "uz": (
            "🔒 <b>{limit} ta bepul xabaringiz tugadi.</b>\n\n"
            "Rus tilini tezroq o'rganishda davom eting — <b>Rusly Premium</b> bilan siz olasiz:\n\n"
            "💬 <b>Cheksiz</b> matnli va ovozli suhbatlar — 24/7\n"
            "✏️ Har bir xatoning batafsil tahlili — kelishik, fe'l turi, so'z tartibi\n"
            "🗣 Ovozli mashq — rus tilida gapiring, jonli ovozda javob oling\n"
            "📖 Yangi so'zlar avtomatik saqlanadi — kartochkalar bilan takrorlang\n"
            "🎭 Barcha personajlar — do'st, qattiqqo'l o'qituvchi, barista, psixolog\n"
            "📊 Progress kuzatuvi — ketma-ket kunlar, statistika, so'zlar\n\n"
            "Quyidan o'zingizga mos rejani tanlang 👇"
        ),
        "ru": (
            "🔒 <b>Твои {limit} бесплатных сообщений закончились.</b>\n\n"
            "Продолжай учить русский быстрее — с <b>Rusly Premium</b> ты получишь:\n\n"
            "💬 <b>Безлимитные</b> текстовые и голосовые диалоги — 24/7\n"
            "✏️ Подробный разбор каждой ошибки — падеж, вид глагола, порядок слов\n"
            "🗣 Голосовая практика — говори по-русски, слушай ответ живым голосом\n"
            "📖 Новые слова сохраняются автоматически — повторяй по карточкам\n"
            "🎭 Все персонажи — друг, строгий учитель, бариста, психолог\n"
            "📊 Отслеживание прогресса — дни подряд, статистика, слова\n\n"
            "Выбери подходящий тариф ниже 👇"
        ),
        "en": (
            "🔒 <b>Your {limit} free messages are used up.</b>\n\n"
            "Keep learning Russian faster — with <b>Rusly Premium</b> you get:\n\n"
            "💬 <b>Unlimited</b> text & voice conversations — 24/7\n"
            "✏️ Detailed analysis of every mistake — case, verb aspect, word order\n"
            "🗣 Voice practice — speak Russian, hear a reply in a real voice\n"
            "📖 New words saved automatically — review them as flashcards\n"
            "🎭 All personas — friend, strict teacher, barista, psychologist\n"
            "📊 Progress tracking — day streaks, stats, saved words\n\n"
            "Pick the plan that suits you 👇"
        ),
    },
    "choose_plan": {
        "uz": "⭐ <b>Rusly Premium</b>\nO'zingizga mos rejani tanlang — cheksiz matn va ovozli mashq:",
        "ru": "⭐ <b>Rusly Premium</b>\nВыбери подходящий тариф — безлимитный текст и голос:",
        "en": "⭐ <b>Rusly Premium</b>\nPick a plan — unlimited text and voice practice:",
    },
    "plan_weekly_btn": {"uz": "📅 Haftalik — {price} so'm", "ru": "📅 Неделя — {price} сум", "en": "📅 Weekly — {price} UZS"},
    "plan_monthly_btn": {"uz": "⭐ Oylik — {price} so'm (ommabop)", "ru": "⭐ Месяц — {price} сум (популярно)", "en": "⭐ Monthly — {price} UZS (popular)"},
    "plan_quarterly_btn": {"uz": "💎 3 oy — {price} so'm (arzon)", "ru": "💎 3 месяца — {price} сум (выгодно)", "en": "💎 3 months — {price} UZS (best value)"},
    "plan_weekly_title": {"uz": "Rusly Premium — 1 hafta", "ru": "Rusly Premium — 1 неделя", "en": "Rusly Premium — 1 week"},
    "plan_monthly_title": {"uz": "Rusly Premium — 1 oy", "ru": "Rusly Premium — 1 месяц", "en": "Rusly Premium — 1 month"},
    "plan_quarterly_title": {"uz": "Rusly Premium — 3 oy", "ru": "Rusly Premium — 3 месяца", "en": "Rusly Premium — 3 months"},
    "plan_weekly_desc": {
        "uz": "7 kun: cheksiz suhbatlar, ovozli mashq, xato tahlili, so'z kartochkalari.",
        "ru": "7 дней: безлимитные диалоги, голос, разбор ошибок, карточки слов.",
        "en": "7 days: unlimited chats, voice, error analysis, word flashcards.",
    },
    "plan_monthly_desc": {
        "uz": "30 kun: cheksiz suhbatlar, ovozli mashq, batafsil xato tahlili, so'z kartochkalari va barcha personajlar.",
        "ru": "30 дней: безлимитные диалоги, голос, подробный разбор ошибок, карточки слов и все персонажи.",
        "en": "30 days: unlimited chats, voice, detailed error analysis, word flashcards and all personas.",
    },
    "plan_quarterly_desc": {
        "uz": "90 kun eng arzon narxda: cheksiz suhbatlar, ovozli mashq, xato tahlili va barcha imkoniyatlar.",
        "ru": "90 дней по лучшей цене: безлимитные диалоги, голос, разбор ошибок и все возможности.",
        "en": "90 days at the best price: unlimited chats, voice, error analysis and everything included.",
    },
    "payments_unavailable": {
        "uz": "💳 To'lov tizimi hozircha ulanmoqda. Iltimos, birozdan so'ng qayta urinib ko'ring 🙏",
        "ru": "💳 Оплата сейчас подключается. Пожалуйста, попробуй чуть позже 🙏",
        "en": "💳 Payments are being connected right now. Please try again a bit later 🙏",
    },
    "pay_howto": {
        "uz": (
            "💳 <b>{plan}</b> — <b>{price} so'm</b>\n\n"
            "1️⃣ Shu kartaga <b>{price} so'm</b> o'tkazing:\n"
            "<code>{card}</code>\n"
            "<i>{holder}</i>\n\n"
            "2️⃣ To'lov chekining <b>skrinshotini</b> shu chatga yuboring 📸\n\n"
            "3️⃣ Tekshiramiz va Premium ochiladi — odatda bir necha daqiqada ✅"
        ),
        "ru": (
            "💳 <b>{plan}</b> — <b>{price} сум</b>\n\n"
            "1️⃣ Переведи <b>{price} сум</b> на карту:\n"
            "<code>{card}</code>\n"
            "<i>{holder}</i>\n\n"
            "2️⃣ Пришли <b>скриншот чека</b> сюда, в этот чат 📸\n\n"
            "3️⃣ Мы проверим и откроем Premium — обычно за несколько минут ✅"
        ),
        "en": (
            "💳 <b>{plan}</b> — <b>{price} UZS</b>\n\n"
            "1️⃣ Transfer <b>{price} UZS</b> to this card:\n"
            "<code>{card}</code>\n"
            "<i>{holder}</i>\n\n"
            "2️⃣ Send a <b>screenshot of the receipt</b> to this chat 📸\n\n"
            "3️⃣ We check it and Premium opens — usually within minutes ✅"
        ),
    },
    "pay_contact": {
        "uz": "\n\nSavol bo'lsa: {contact}",
        "ru": "\n\nВопросы: {contact}",
        "en": "\n\nQuestions: {contact}",
    },
    "pay_receipt_ok": {
        "uz": "📸 Rahmat! Chek qabul qilindi — tekshiryapmiz. Tayyor bo'lgach xabar beramiz ⏳",
        "ru": "📸 Спасибо! Чек получен — проверяем. Напишем, как только всё будет готово ⏳",
        "en": "📸 Thank you! Receipt received — we're checking it and will message you shortly ⏳",
    },
    "pay_approved": {
        "uz": "✅ To'lov tasdiqlandi! Premium <b>{date}</b> gacha faol. Davom etamiz 🎉",
        "ru": "✅ Оплата подтверждена! Premium активен до <b>{date}</b>. Продолжаем 🎉",
        "en": "✅ Payment confirmed! Premium is active until <b>{date}</b>. Let's keep going 🎉",
    },
    "pay_rejected": {
        "uz": "❌ Chekni tasdiqlay olmadik. To'lovni tekshiring yoki biz bilan bog'laning.",
        "ru": "❌ Не удалось подтвердить чек. Проверь платёж или напиши нам.",
        "en": "❌ We couldn't confirm the receipt. Please check the payment or contact us.",
    },
    "voice_cap_reached": {
        "uz": "🎙 Bugungi <b>{cap} ta ovozli xabar</b> chegarasiga yetdingiz. Matn bilan cheksiz davom etishingiz mumkin — ovoz ertaga yana ochiladi 😊",
        "ru": "🎙 Ты достиг дневного лимита в <b>{cap} голосовых</b>. Текстом можно продолжать без ограничений — голос снова откроется завтра 😊",
        "en": "🎙 You've hit today's limit of <b>{cap} voice messages</b>. Keep going with text (unlimited) — voice resets tomorrow 😊",
    },
    "premium_btn": {"uz": "⭐ Premium olish", "ru": "⭐ Оформить Premium", "en": "⭐ Get Premium"},
    "premium_title": {
        "uz": "Rusly Premium — 30 kun",
        "ru": "Rusly Premium — 30 дней",
        "en": "Rusly Premium — 30 days",
    },
    "premium_desc": {
        "uz": "30 kun: cheksiz suhbatlar, ovozli mashq, batafsil xato tahlili, so'z kartochkalari va barcha personajlar.",
        "ru": "30 дней: безлимитные диалоги, голосовая практика, подробный разбор ошибок, карточки слов и все персонажи.",
        "en": "30 days: unlimited chats, voice practice, detailed error analysis, word flashcards and all personas.",
    },
    "premium_active": {
        "uz": "⭐ Sizda <b>Premium</b> {date} gacha faol. Cheksiz mashq qiling!",
        "ru": "⭐ У тебя <b>Premium</b> до {date}. Безлимитная практика!",
        "en": "⭐ You have <b>Premium</b> until {date}. Enjoy unlimited practice!",
    },
    "premium_thanks": {
        "uz": "🎉 Rahmat! <b>Premium {date} gacha faol</b>. Cheksiz mashqlar ochildi!",
        "ru": "🎉 Спасибо! <b>Premium активен до {date}</b>. Безлимит открыт!",
        "en": "🎉 Thank you! <b>Premium is active until {date}</b>. Unlimited practice unlocked!",
    },
    "no_words": {
        "uz": "📖 Hozircha saqlangan so'zlar yo'q — suhbat davomida ular shu yerda paydo bo'ladi.",
        "ru": "📖 Пока нет сохранённых слов — они появятся здесь по мере общения.",
        "en": "📖 No saved words yet — they'll appear here as we chat.",
    },
    "your_words": {
        "uz": "📖 <b>Sizning so'zlaringiz</b> (tarjimani ko'rish uchun bosing):",
        "ru": "📖 <b>Твои слова</b> (нажми, чтобы увидеть перевод):",
        "en": "📖 <b>Your words</b> (tap to reveal translation):",
    },
    "stats": {
        "uz": "📊 <b>Sizning natijalaringiz</b>\n\n💬 Xabarlar: <b>{messages}</b>\n🔥 Kunlar ketma-ket: <b>{streak}</b>\n📖 Saqlangan so'zlar: <b>{words}</b>\n⭐ Premium: <b>{premium}</b>",
        "ru": "📊 <b>Твой прогресс</b>\n\n💬 Сообщений: <b>{messages}</b>\n🔥 Дней подряд: <b>{streak}</b>\n📖 Слов сохранено: <b>{words}</b>\n⭐ Premium: <b>{premium}</b>",
        "en": "📊 <b>Your progress</b>\n\n💬 Messages sent: <b>{messages}</b>\n🔥 Day streak: <b>{streak}</b>\n📖 Words saved: <b>{words}</b>\n⭐ Premium: <b>{premium}</b>",
    },
    "yes": {"uz": "ha", "ru": "да", "en": "yes"},
    "no": {"uz": "yo'q", "ru": "нет", "en": "no"},
    "error": {
        "uz": "😔 Nimadir xato ketdi, iltimos qayta urinib ko'ring.",
        "ru": "😔 Что-то пошло не так, попробуй ещё раз.",
        "en": "😔 Something went wrong, please try again.",
    },
    "voice_too_long": {
        "uz": "🎙 Ovozli xabar juda uzun — iltimos, 2 daqiqadan oshmasin.",
        "ru": "🎙 Голосовое слишком длинное — до 2 минут, пожалуйста.",
        "en": "🎙 That voice message is too long — please keep it under 2 minutes.",
    },
    "app_text": {
        "uz": "📱 <b>Rusly ilovasi</b> — natijalar, so'z kartochkalari, sozlamalar va Premium bir joyda:",
        "ru": "📱 <b>Приложение Rusly</b> — прогресс, карточки со словами, настройки и Premium в одном месте:",
        "en": "📱 <b>Rusly App</b> — your progress, word flashcards, settings and Premium in one place:",
    },
    "app_open": {"uz": "🚀 Ilovani ochish", "ru": "🚀 Открыть приложение", "en": "🚀 Open app"},
    "app_disabled": {
        "uz": "📱 Ilova hali sozlanmagan (WEBAPP_URL bo'sh).",
        "ru": "📱 Приложение ещё не настроено (WEBAPP_URL пуст).",
        "en": "📱 The app isn't configured yet (WEBAPP_URL is empty).",
    },
    "reset_done": {
        "uz": "🧹 Suhbat tarixi tozalandi. Yangidan boshlaymiz!",
        "ru": "🧹 История очищена. Начнём заново!",
        "en": "🧹 Conversation history cleared. Let's start fresh!",
    },
    "streak_milestone": {
        "uz": "🔥 <b>{streak} kun ketma-ket!</b> Ajoyib natija — shu ruhda davom eting! 💪",
        "ru": "🔥 <b>{streak} дней подряд!</b> Отличный результат — так держать! 💪",
        "en": "🔥 <b>{streak} days in a row!</b> Amazing — keep it going! 💪",
    },
    "words_milestone": {
        "uz": "📖 <b>{count} ta so'z o'rganildi!</b> Lug'atingiz o'smoqda 🎉 /words orqali takrorlang.",
        "ru": "📖 <b>Выучено {count} слов!</b> Твой словарь растёт 🎉 Повтори их через /words.",
        "en": "📖 <b>{count} words learned!</b> Your vocabulary is growing 🎉 Review them with /words.",
    },
    "nudge": {
        "uz": "👋 Salom! Bugun rus tili uchun 5 daqiqa topamizmi? Men shu yerda, suhbatga tayyorman 😊",
        "ru": "👋 Привет! Найдём 5 минут на русский сегодня? Я тут и готова поболтать 😊",
        "en": "👋 Hey! Got 5 minutes for Russian today? I'm here and ready to chat 😊",
    },
    "nudge_streak": {
        "uz": "🔥 <b>{streak} kunlik seriyangiz</b> uzilib qolmasin! Bugun bitta xabar yozing — davom etamiz 😊",
        "ru": "🔥 Твоя <b>серия из {streak} дней</b> под угрозой! Напиши хоть одно сообщение сегодня — и продолжим 😊",
        "en": "🔥 Your <b>{streak}-day streak</b> is about to break! Send just one message today to keep it alive 😊",
    },
}


def t(key: str, lang: str, **kwargs) -> str:
    entry = STRINGS.get(key, {})
    text = entry.get(lang) or entry.get("uz") or entry.get("en", key)
    return text.format(**kwargs) if kwargs else text
