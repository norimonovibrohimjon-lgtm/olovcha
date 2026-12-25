import os
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, CommandObject
from aiogram.types import InlineKeyboardButton as Btn, InlineKeyboardMarkup, Message, PreCheckoutQuery, WebAppInfo
from .db import Payment, Session
from .game import ITEMS, grant, join

bot = Bot(os.environ["BOT_TOKEN"])
dp = Dispatcher()

def keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[[Btn(text="🔥 Olovchani ochish", web_app=WebAppInfo(url=os.environ["WEBAPP_URL"]))]])

@dp.message(CommandStart())
async def start(m: Message, command: CommandObject):
    text = "Har kuni birga — olovingiz o‘chmasin! 🔥"
    arg = command.args or ""
    if arg.startswith("p") and arg[1:].isdigit() and len(arg) < 10:
        async with Session.begin() as s:
            p = await join(s, m.from_user.id, int(arg[1:]))
        if p:
            text = "Juftlik ochildi! Ikkalangizga 50 tangadan 🎁"
            await bot.send_message(p.a, "Sherigingiz qo‘shildi! 🔥", reply_markup=keyboard())
        else:
            text = "Bu taklif havolasi endi ishlamaydi."
    await m.answer(text, reply_markup=keyboard())

@dp.pre_checkout_query()
async def pre(q: PreCheckoutQuery):
    item = ITEMS.get(q.invoice_payload)
    ok = bool(item) and q.currency == "XTR" and q.total_amount == item[4]
    await q.answer(ok=ok, error_message=None if ok else "Narx o‘zgargan, qayta urinib ko‘ring.")

@dp.message(F.successful_payment)
async def paid(m: Message):
    pay = m.successful_payment
    async with Session.begin() as s:
        if await s.get(Payment, pay.telegram_payment_charge_id):
            return
        s.add(Payment(charge_id=pay.telegram_payment_charge_id, user_id=m.from_user.id, item=pay.invoice_payload))
        await grant(s, m.from_user.id, pay.invoice_payload)
    await m.answer("To‘lov qabul qilindi ✅")
