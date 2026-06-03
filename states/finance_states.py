from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class CompanyExpenseStates(StatesGroup):
    category = State()
    amount = State()
    comment = State()


class ObjectExpenseStates(StatesGroup):
    category = State()
    amount = State()
    comment = State()


class ObjectIncomeStates(StatesGroup):
    amount = State()
    comment = State()


class BaseSaleStates(StatesGroup):
    customer = State()
    board_type = State()
    quantity = State()
    unit_price = State()
    comment = State()
