from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from keyboards.objects import categories_keyboard, object_menu_keyboard, objects_list_keyboard, status_keyboard
from services.finance_service import FinanceService
from states.finance_states import ObjectExpenseStates, ObjectIncomeStates
from states.object_states import CreateObjectStates
from utils.formatters import display_user, format_money
from utils.validators import parse_amount

router = Router()


QUICK_EXPENSE_MAP = {
    "materials": "Материалы",
    "transport": "Бензин",
    "workers": "Рабочие",
}


@router.callback_query(F.data == "menu:objects")
async def show_objects(callback: CallbackQuery, finance_service: FinanceService) -> None:
    objects = await finance_service.list_objects()
    text = "🏗 <b>Объекты строительства</b>\n\nВыберите объект или создайте новый:"

    payload = [
        {
            "id": obj.object_id,
            "name": obj.name,
            "status": obj.status,
        }
        for obj in objects
    ]

    if callback.message:
        await callback.message.edit_text(text, reply_markup=objects_list_keyboard(payload))
    await callback.answer()


@router.callback_query(F.data == "object:create")
async def start_create_object(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(CreateObjectStates.name)
    if callback.message:
        await callback.message.answer("Введите название объекта:")
    await callback.answer()


@router.message(CreateObjectStates.name)
async def create_object_name(message: Message, state: FSMContext) -> None:
    await state.update_data(name=message.text.strip())
    await state.set_state(CreateObjectStates.client)
    await message.answer("Введите клиента:")


@router.message(CreateObjectStates.client)
async def create_object_client(message: Message, state: FSMContext) -> None:
    await state.update_data(client=message.text.strip())
    await state.set_state(CreateObjectStates.address)
    await message.answer("Введите адрес объекта:")


@router.message(CreateObjectStates.address)
async def create_object_address(message: Message, state: FSMContext) -> None:
    await state.update_data(address=message.text.strip())
    await state.set_state(CreateObjectStates.contract_sum)
    await message.answer("Введите сумму договора (например: 1250000):")


@router.message(CreateObjectStates.contract_sum)
async def create_object_contract_sum(message: Message, state: FSMContext) -> None:
    try:
        contract_sum = parse_amount(message.text)
    except ValueError as exc:
        await message.answer(str(exc))
        return

    await state.update_data(contract_sum=str(contract_sum))
    await state.set_state(CreateObjectStates.status)
    await message.answer("Выберите статус объекта:", reply_markup=status_keyboard())


@router.callback_query(CreateObjectStates.status, F.data.startswith("object_status:"))
async def create_object_status_callback(
    callback: CallbackQuery,
    state: FSMContext,
    finance_service: FinanceService,
) -> None:
    status = callback.data.split(":", 1)[1]
    await _finish_create_object(status, callback.message, state, finance_service)
    await callback.answer()


@router.message(CreateObjectStates.status)
async def create_object_status_message(
    message: Message,
    state: FSMContext,
    finance_service: FinanceService,
) -> None:
    await _finish_create_object(message.text.strip(), message, state, finance_service)


async def _finish_create_object(
    status: str,
    message: Message | None,
    state: FSMContext,
    finance_service: FinanceService,
) -> None:
    if message is None:
        return

    data = await state.get_data()
    object_record = await finance_service.create_object(
        name=data["name"],
        client=data["client"],
        address=data["address"],
        contract_sum=parse_amount(data["contract_sum"]),
        status=status,
    )
    await state.clear()

    text = (
        f"✅ <b>Объект создан</b>\n\n"
        f"ID: <code>{object_record.object_id}</code>\n"
        f"Название: {object_record.name}\n"
        f"Клиент: {object_record.client}\n"
        f"Сумма договора: {format_money(object_record.contract_sum)}\n"
        f"Статус: {object_record.status}\n"
        f"Лист: <code>{finance_service.object_sheet_title(object_record)}</code>"
    )
    await message.answer(text, reply_markup=object_menu_keyboard(object_record.object_id))


@router.callback_query(F.data.startswith("object:open:"))
async def open_object(callback: CallbackQuery, finance_service: FinanceService) -> None:
    object_id = callback.data.split(":")[2]
    object_record = await finance_service.get_object(object_id)
    if object_record is None:
        await callback.answer("Объект не найден", show_alert=True)
        return

    text = (
        f"🏗 <b>{object_record.name}</b>\n"
        f"ID: <code>{object_record.object_id}</code>\n"
        f"Клиент: {object_record.client}\n"
        f"Статус: {object_record.status}"
    )

    if callback.message:
        await callback.message.edit_text(text, reply_markup=object_menu_keyboard(object_id))
    await callback.answer()


@router.callback_query(F.data.startswith("object:expense:"))
async def start_object_expense(callback: CallbackQuery, state: FSMContext) -> None:
    object_id = callback.data.split(":")[2]
    await state.update_data(object_id=object_id)
    await state.set_state(ObjectExpenseStates.category)

    if callback.message:
        await callback.message.answer("Выберите категорию расхода:", reply_markup=categories_keyboard(prefix="obj_exp_cat"))
    await callback.answer()


@router.callback_query(F.data.startswith("object:quickexp:"))
async def quick_object_expense(callback: CallbackQuery, state: FSMContext) -> None:
    _, _, object_id, quick_code = callback.data.split(":", 3)
    category = QUICK_EXPENSE_MAP.get(quick_code, "Прочее")

    await state.update_data(object_id=object_id, category=category)
    await state.set_state(ObjectExpenseStates.amount)

    if callback.message:
        await callback.message.answer(
            f"Категория: <b>{category}</b>\nВведите сумму расхода:",
        )
    await callback.answer()


@router.callback_query(ObjectExpenseStates.category, F.data.startswith("obj_exp_cat:"))
async def object_expense_pick_category(callback: CallbackQuery, state: FSMContext) -> None:
    category = callback.data.split(":", 1)[1]
    await state.update_data(category=category)
    await state.set_state(ObjectExpenseStates.amount)
    if callback.message:
        await callback.message.answer("Введите сумму расхода:")
    await callback.answer()


@router.message(ObjectExpenseStates.category)
async def object_expense_category_text(message: Message, state: FSMContext) -> None:
    await state.update_data(category=message.text.strip())
    await state.set_state(ObjectExpenseStates.amount)
    await message.answer("Введите сумму расхода:")


@router.message(ObjectExpenseStates.amount)
async def object_expense_amount(message: Message, state: FSMContext) -> None:
    try:
        amount = parse_amount(message.text)
    except ValueError as exc:
        await message.answer(str(exc))
        return

    await state.update_data(amount=str(amount))
    await state.set_state(ObjectExpenseStates.comment)
    await message.answer("Комментарий к расходу (или '-' если без комментария):")


@router.message(ObjectExpenseStates.comment)
async def object_expense_comment(
    message: Message,
    state: FSMContext,
    finance_service: FinanceService,
) -> None:
    data = await state.get_data()
    comment = message.text.strip()
    if comment == "-":
        comment = ""

    await finance_service.add_object_expense(
        object_id=data["object_id"],
        category=data["category"],
        amount=parse_amount(data["amount"]),
        comment=comment,
        user=display_user(message.from_user.username, message.from_user.full_name),
    )
    await state.clear()

    await message.answer("✅ Расход добавлен", reply_markup=object_menu_keyboard(data["object_id"]))


@router.callback_query(F.data.startswith("object:income:"))
async def start_object_income(callback: CallbackQuery, state: FSMContext) -> None:
    object_id = callback.data.split(":")[2]
    await state.update_data(object_id=object_id)
    await state.set_state(ObjectIncomeStates.amount)

    if callback.message:
        await callback.message.answer("Введите сумму оплаты:")
    await callback.answer()


@router.message(ObjectIncomeStates.amount)
async def object_income_amount(message: Message, state: FSMContext) -> None:
    try:
        amount = parse_amount(message.text)
    except ValueError as exc:
        await message.answer(str(exc))
        return

    await state.update_data(amount=str(amount))
    await state.set_state(ObjectIncomeStates.comment)
    await message.answer("Комментарий к оплате (или '-' если без комментария):")


@router.message(ObjectIncomeStates.comment)
async def object_income_comment(
    message: Message,
    state: FSMContext,
    finance_service: FinanceService,
) -> None:
    data = await state.get_data()
    comment = message.text.strip()
    if comment == "-":
        comment = ""

    await finance_service.add_object_income(
        object_id=data["object_id"],
        amount=parse_amount(data["amount"]),
        comment=comment,
        user=display_user(message.from_user.username, message.from_user.full_name),
    )

    await state.clear()
    await message.answer("✅ Оплата добавлена", reply_markup=object_menu_keyboard(data["object_id"]))


@router.callback_query(F.data.startswith("object:finance:"))
async def show_object_finance(callback: CallbackQuery, finance_service: FinanceService) -> None:
    object_id = callback.data.split(":")[2]
    summary = await finance_service.get_object_finance(object_id)

    text = (
        f"🏗 <b>{summary.object_record.name}</b>\n\n"
        f"💰 <b>Доход:</b>\n{format_money(summary.total_income)}\n\n"
        f"💸 <b>Расход:</b>\n{format_money(summary.total_expense)}\n\n"
        f"📈 <b>Прибыль:</b>\n{format_money(summary.profit)}"
    )

    if callback.message:
        await callback.message.answer(text, reply_markup=object_menu_keyboard(object_id))
    await callback.answer()
