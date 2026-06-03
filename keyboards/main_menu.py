from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu_keyboard() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🏗 Объекты", callback_data="menu:objects")
    kb.button(text="🪵 База", callback_data="base:menu")
    kb.button(text="➖ Расход компании", callback_data="company_expense:add")
    kb.button(text="📊 Отчеты", callback_data="reports:main")
    kb.button(text="💰 Баланс", callback_data="balance:view")
    kb.button(text="⚙ Настройки", callback_data="settings:view")
    kb.adjust(1)
    return kb.as_markup()
