from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from sheets.schema import OBJECT_STATUSES, PRESET_CATEGORIES


def objects_list_keyboard(objects: list[dict[str, str]]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()

    for obj in objects:
        obj_id = obj.get("id", "")
        name = obj.get("name", "Без названия")
        status = obj.get("status", "")
        kb.button(text=f"🏗 {obj_id} | {name} ({status})", callback_data=f"object:open:{obj_id}")

    kb.button(text="➕ Создать объект", callback_data="object:create")
    kb.button(text="🔙 В главное меню", callback_data="menu:main")
    kb.adjust(1)
    return kb.as_markup()


def object_menu_keyboard(object_id: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="➖ Добавить расход", callback_data=f"object:expense:{object_id}")
    kb.button(text="➕ Добавить оплату", callback_data=f"object:income:{object_id}")
    kb.button(text="📊 Финансы объекта", callback_data=f"object:finance:{object_id}")
    kb.button(text="📦 Материалы", callback_data=f"object:quickexp:{object_id}:materials")
    kb.button(text="⛽ Транспорт", callback_data=f"object:quickexp:{object_id}:transport")
    kb.button(text="👷 Рабочие", callback_data=f"object:quickexp:{object_id}:workers")
    kb.button(text="🔙 Назад", callback_data="menu:objects")
    kb.adjust(1)
    return kb.as_markup()


def categories_keyboard(prefix: str = "expense_category") -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for category in PRESET_CATEGORIES:
        kb.button(text=category, callback_data=f"{prefix}:{category}")

    kb.button(text="❌ Отмена", callback_data="menu:main")
    kb.adjust(2)
    return kb.as_markup()


def status_keyboard() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for status in OBJECT_STATUSES:
        kb.button(text=status, callback_data=f"object_status:{status}")

    kb.button(text="❌ Отмена", callback_data="menu:main")
    kb.adjust(1)
    return kb.as_markup()
