from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from services.finance_service import FinanceService
from states.finance_states import BaseSaleStates
from utils.formatters import display_user, format_money
from utils.validators import parse_amount

router = Router()


def base_menu_keyboard() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Продажа доски", callback_data="base:sale:add")
    kb.button(text="📊 Отчет по базе", callback_data="base:report")
    kb.button(text="🔙 В главное меню", callback_data="menu:main")
    kb.adjust(1)
    return kb.as_markup()


@router.callback_query(F.data == "base:menu")
async def show_base_menu(callback: CallbackQuery) -> None:
    text = (
        "🪵 <b>База</b>\n\n"
        "Здесь учитываем продажи доски: покупатель, тип доски, количество и сумму."
    )
    if callback.message:
        await callback.message.edit_text(text, reply_markup=base_menu_keyboard())
    await callback.answer()


@router.callback_query(F.data == "base:sale:add")
async def start_base_sale(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(BaseSaleStates.customer)
    if callback.message:
        await callback.message.answer("Введите покупателя:")
    await callback.answer()


@router.message(BaseSaleStates.customer)
async def base_sale_customer(message: Message, state: FSMContext) -> None:
    await state.update_data(customer=message.text.strip())
    await state.set_state(BaseSaleStates.board_type)
    await message.answer("Какая доска? Например: <b>40x150, сухая</b>")


@router.message(BaseSaleStates.board_type)
async def base_sale_board_type(message: Message, state: FSMContext) -> None:
    await state.update_data(board_type=message.text.strip())
    await state.set_state(BaseSaleStates.quantity)
    await message.answer("Сколько? Введите количество числом (например: 2.5 или 120):")


@router.message(BaseSaleStates.quantity)
async def base_sale_quantity(message: Message, state: FSMContext) -> None:
    try:
        quantity = parse_amount(message.text)
    except ValueError as exc:
        await message.answer(str(exc))
        return

    await state.update_data(quantity=str(quantity))
    await state.set_state(BaseSaleStates.unit_price)
    await message.answer("Введите цену за единицу:")


@router.message(BaseSaleStates.unit_price)
async def base_sale_unit_price(message: Message, state: FSMContext) -> None:
    try:
        unit_price = parse_amount(message.text)
    except ValueError as exc:
        await message.answer(str(exc))
        return

    await state.update_data(unit_price=str(unit_price))
    await state.set_state(BaseSaleStates.comment)
    await message.answer("Комментарий к продаже (или '-' если без комментария):")


@router.message(BaseSaleStates.comment)
async def base_sale_comment(
    message: Message,
    state: FSMContext,
    finance_service: FinanceService,
) -> None:
    data = await state.get_data()
    comment = message.text.strip()
    if comment == "-":
        comment = ""

    quantity = parse_amount(data["quantity"])
    unit_price = parse_amount(data["unit_price"])
    amount = quantity * unit_price

    await finance_service.add_base_sale(
        customer=data["customer"],
        board_type=data["board_type"],
        quantity=quantity,
        unit_price=unit_price,
        comment=comment,
        user=display_user(message.from_user.username, message.from_user.full_name),
    )
    await state.clear()

    text = (
        "✅ <b>Продажа базы добавлена</b>\n\n"
        f"Покупатель: {data['customer']}\n"
        f"Доска: {data['board_type']}\n"
        f"Количество: {quantity}\n"
        f"Сумма: {format_money(amount)}"
    )
    await message.answer(text, reply_markup=base_menu_keyboard())


@router.callback_query(F.data == "base:report")
async def show_base_report(callback: CallbackQuery, finance_service: FinanceService) -> None:
    summary = await finance_service.get_base_sales_summary()
    text = (
        "📊 <b>Отчет по базе</b>\n\n"
        f"🧾 Продаж: {summary.sales_count}\n"
        f"📦 Количество: {summary.total_quantity}\n"
        f"💰 Выручка: {format_money(summary.total_income)}"
    )
    if callback.message:
        await callback.message.answer(text, reply_markup=base_menu_keyboard())
    await callback.answer()
