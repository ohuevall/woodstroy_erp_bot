from __future__ import annotations

import logging

from aiogram import Router
from aiogram.types import ErrorEvent

router = Router()
LOGGER = logging.getLogger(__name__)


@router.error()
async def on_error(event: ErrorEvent) -> None:
    LOGGER.exception("Unhandled update error", exc_info=event.exception)
    if event.update.message:
        await event.update.message.answer(
            "Произошла ошибка при обработке запроса. Попробуйте еще раз.",
        )
    elif event.update.callback_query and event.update.callback_query.message:
        await event.update.callback_query.message.answer(
            "Произошла ошибка при обработке запроса. Попробуйте еще раз.",
        )
