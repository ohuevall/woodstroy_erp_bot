from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from keyboards.main_menu import main_menu_keyboard
from keyboards.objects import categories_keyboard
from services.finance_service import FinanceService
from states.finance_states import CompanyExpenseStates
from utils.formatters import display_user
from utils.validators import parse_amount

router = Router()


@router.callback_query(F.data == "company_expense:add")
async def start_company_expense(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(CompanyExpenseStates.category)
    if callback.message:
        await callback.message.answer(
            "Выберите категорию расхода компании:",
            reply_markup=categories_keyboard(prefix="comp_exp_cat"),
        )
    await callback.answer()


@router.callback_query(CompanyExpenseStates.category, F.data.startswith("comp_exp_cat:"))
async def pick_company_category(callback: CallbackQuery, state: FSMContext) -> None:
    category = callback.data.split(":", 1)[1]
    await state.update_data(category=category)
    await state.set_state(CompanyExpenseStates.amount)
    if callback.message:
        await callback.message.answer("Введите сумму расхода:")
    await callback.answer()


@router.message(CompanyExpenseStates.category)
async def company_category_text(message: Message, state: FSMContext) -> None:
    await state.update_data(category=message.text.strip())
    await state.set_state(CompanyExpenseStates.amount)
    await message.answer("Введите сумму расхода:")


@router.message(CompanyExpenseStates.amount)
async def company_amount(message: Message, state: FSMContext) -> None:
    try:
        amount = parse_amount(message.text)
    except ValueError as exc:
        await message.answer(str(exc))
        return

    await state.update_data(amount=str(amount))
    await state.set_state(CompanyExpenseStates.comment)
    await message.answer("Комментарий к расходу (или '-' если без комментария):")


@router.message(CompanyExpenseStates.comment)
async def company_comment(
    message: Message,
    state: FSMContext,
    finance_service: FinanceService,
) -> None:
    data = await state.get_data()
    comment = message.text.strip()
    if comment == "-":
        comment = ""

    await finance_service.add_company_expense(
        category=data["category"],
        amount=parse_amount(data["amount"]),
        comment=comment,
        user=display_user(message.from_user.username, message.from_user.full_name),
    )
    await state.clear()

    await message.answer("✅ Расход компании добавлен", reply_markup=main_menu_keyboard())
