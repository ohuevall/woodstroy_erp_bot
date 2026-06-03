from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

router = Router()


@router.callback_query(F.data == "settings:view")
async def show_settings(callback: CallbackQuery) -> None:
    text = (
        "⚙ <b>Настройки</b>\n\n"
        "MVP-версия использует:\n"
        "• Google Sheets как хранилище\n"
        "• предустановленные категории расходов\n"
        "• автообновление dashboard\n\n"
        "Из этого меню позже можно добавить роли, права и конфигурации."
    )

    if callback.message:
        await callback.message.answer(text)
    await callback.answer()
