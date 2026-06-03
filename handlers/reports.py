from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from services.finance_service import FinanceService
from utils.formatters import format_money

router = Router()


def reports_keyboard(objects: list[tuple[str, str]]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for object_id, name in objects:
        kb.button(text=f"🏗 {name}", callback_data=f"report:object:{object_id}")

    kb.button(text="💰 Показать баланс", callback_data="balance:view")
    kb.button(text="🔙 В главное меню", callback_data="menu:main")
    kb.adjust(1)
    return kb.as_markup()


@router.callback_query(F.data == "reports:main")
async def show_reports_menu(callback: CallbackQuery, finance_service: FinanceService) -> None:
    objects = await finance_service.list_objects()
    payload = [(obj.object_id, obj.name) for obj in objects]

    text = "📊 <b>Отчеты</b>\n\nВыберите объект для просмотра финансов или откройте общий баланс."

    if callback.message:
        await callback.message.edit_text(text, reply_markup=reports_keyboard(payload))
    await callback.answer()


@router.callback_query(F.data.startswith("report:object:"))
async def report_object_finance(callback: CallbackQuery, finance_service: FinanceService) -> None:
    object_id = callback.data.split(":")[2]
    summary = await finance_service.get_object_finance(object_id)

    text = (
        f"🏗 <b>{summary.object_record.name}</b>\n\n"
        f"💰 <b>Доход:</b>\n{format_money(summary.total_income)}\n\n"
        f"💸 <b>Расход:</b>\n{format_money(summary.total_expense)}\n\n"
        f"📈 <b>Прибыль:</b>\n{format_money(summary.profit)}"
    )

    if callback.message:
        await callback.message.answer(text)
    await callback.answer()


@router.callback_query(F.data == "balance:view")
async def show_balance(callback: CallbackQuery, finance_service: FinanceService) -> None:
    balance = await finance_service.get_company_balance()

    text = (
        "💰 <b>Баланс компании</b>\n\n"
        f"📥 Доход по объектам:\n{format_money(balance.total_object_income)}\n\n"
        f"🪵 Выручка базы:\n{format_money(balance.total_base_income)}\n\n"
        f"💰 Общий доход:\n{format_money(balance.total_income)}\n\n"
        f"🏗 Расход по объектам:\n{format_money(balance.total_object_expense)}\n\n"
        f"🏢 Общие расходы компании:\n{format_money(balance.total_company_expense)}\n\n"
        f"🧾 Все расходы:\n{format_money(balance.total_expense)}\n\n"
        f"📈 Чистая прибыль:\n{format_money(balance.net_profit)}"
    )

    if callback.message:
        await callback.message.answer(text)
    await callback.answer()
