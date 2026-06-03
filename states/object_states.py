from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class CreateObjectStates(StatesGroup):
    name = State()
    client = State()
    address = State()
    contract_sum = State()
    status = State()
