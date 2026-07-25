from app.handlers.admin import router as admin_router
from app.handlers.chat import router as chat_router
from app.handlers.payments import router as payments_router
from app.handlers.settings import router as settings_router
from app.handlers.start import router as start_router
from app.handlers.stats import router as stats_router
from app.handlers.turn import router as turn_router
from app.handlers.vocab import router as vocab_router

# Chat router goes last — it catches all remaining text/voice messages.
routers = [
    admin_router,
    start_router,
    settings_router,
    turn_router,
    vocab_router,
    stats_router,
    payments_router,
    chat_router,
]
