import asyncio, hashlib, hmac, json, os, random, time
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qsl
from aiogram.types import LabeledPrice, Update
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import select
from .bot import bot, dp, keyboard
from .db import Inventory, Note, Pair, Session
from .game import BAD, ITEMS, alive, grant, mark_note, pair_of, today, user_of

async def reminders():
    while True:
        try:
            if datetime.now(timezone(timedelta(hours=5))).hour >= 21:
                async with Session.begin() as s:
                    q = select(Pair).where(Pair.last_day == today() - timedelta(1), Pair.b.is_not(None))
                    for p in await s.scalars(q.with_for_update()):
                        if p.reminded == today(): continue
                        p.reminded = today()
                        for uid in (p.a, p.b):
                            with suppress(Exception):
                                await bot.send_message(uid, f"⏳ {p.name} olovi o‘chishiga 3 soatdan kam qoldi!", reply_markup=keyboard())
        except Exception as e:
            print("reminder:", e)
        await asyncio.sleep(600)

@asynccontextmanager
async def lifespan(_):
    tasks = [asyncio.create_task(reminders())]
    hook = os.getenv("WEBHOOK_URL")
    if hook:
        await bot.set_webhook(hook.rstrip("/") + "/webhook", secret_token=os.environ["WEBHOOK_SECRET"])
    else:
        await bot.delete_webhook()
        tasks.append(asyncio.create_task(dp.start_polling(bot, handle_signals=False)))
    yield
    for t in tasks: t.cancel()
    await bot.session.close()

app = FastAPI(lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[os.environ["WEBAPP_URL"].rstrip("/")], allow_methods=["*"], allow_headers=["*"])

def auth(x_init_data: str = Header("")) -> int:
    d = dict(parse_qsl(x_init_data))
    given = d.pop("hash", "")
    key = hmac.new(b"WebAppData", os.environ["BOT_TOKEN"].encode(), hashlib.sha256).digest()
    check = "\n".join(f"{k}={v}" for k, v in sorted(d.items()))
    good = hmac.new(key, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(good.encode(), given.encode()) or time.time() - int(d.get("auth_date", 0)) > 86400:
        raise HTTPException(401, "Telegram orqali qayta kiring")
    return json.loads(d["user"])["id"]

def fail(msg): raise HTTPException(400, msg)

@app.api_route("/health", methods=["GET", "HEAD"])
def health(): return {"ok": True}

@app.post("/webhook")
async def webhook(r: Request, x_telegram_bot_api_secret_token: str = Header("")):
    secret = os.getenv("WEBHOOK_SECRET", "")
    if not secret or x_telegram_bot_api_secret_token != secret: raise HTTPException(403)
    await dp.feed_update(bot, Update.model_validate(await r.json()))
    return {}

@app.get("/api/me")
async def me(uid: int = Depends(auth)):
    async with Session.begin() as s:
        u, p = await user_of(s, uid), await pair_of(s, uid)
        owned = list(await s.scalars(select(Inventory.item).where(Inventory.user_id == uid)))
        notes = list(await s.scalars(select(Note).where(Note.pair_id == p.id).order_by(Note.id.desc()).limit(50))) if p else []
        t = today()
        return {
            "coins": u.coins, "taps": u.taps if u.tap_day == t else 0, "spun": u.spin_day == t,
            "owned": owned + ["penguin", "fox"],
            "items": [dict(zip(("id", "type", "name", "icon", "coins", "stars"), (k, *v))) for k, v in ITEMS.items()],
            "pair": p and {"name": p.name, "species": p.species, "hat": p.hat, "bg": p.bg, "streak": alive(p),
                "freezes": p.freezes, "joined": bool(p.b),
                "invite": f"https://t.me/{os.environ['BOT_USERNAME']}?start=p{p.id}"},
            "notes": [{"id": n.id, "mine": n.user_id == uid, "text": n.text} for n in notes],
        }

class PairIn(BaseModel):
    name: str = Field(min_length=2, max_length=20)
    species: str

@app.put("/api/pair")
async def save_pair(body: PairIn, uid: int = Depends(auth)):
    if BAD.search(body.name): fail("Bu nom mumkin emas")
    async with Session.begin() as s:
        await user_of(s, uid)
        p = await pair_of(s, uid, True)
        if p: p.name = body.name
        elif body.species in ("penguin", "fox"): s.add(Pair(a=uid, name=body.name, species=body.species))
        else: fail("Bepul turni tanlang")
    return {}

class NoteIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)

@app.post("/api/note")
async def note(body: NoteIn, uid: int = Depends(auth)):
    if BAD.search(body.text): fail("So‘kinish, raqam, username va havola mumkin emas")
    async with Session.begin() as s:
        p = await pair_of(s, uid, True)
        if not p or not p.b: fail("Avval sherik taklif qiling")
        s.add(Note(pair_id=p.id, user_id=uid, text=body.text))
        mark_note(p, uid)
        other = p.b if p.a == uid else p.a
    with suppress(Exception):
        await bot.send_message(other, f"💌 Yangi zapiska:\n{body.text}", reply_markup=keyboard())
    return {}

@app.post("/api/tap")
async def tap(uid: int = Depends(auth)):
    async with Session.begin() as s:
        u = await user_of(s, uid)
        if u.tap_day != today(): u.tap_day, u.taps = today(), 0
        if u.taps >= 100: fail("Bugungi energiya tugadi")
        u.taps += 1
        u.coins += 1
    return {}

@app.post("/api/spin")
async def spin(uid: int = Depends(auth)):
    async with Session.begin() as s:
        u = await user_of(s, uid)
        if u.spin_day == today(): fail("Ertaga qayta aylantiring")
        u.spin_day = today()
        prize = random.choices([10, 25, 50, 100, "freeze"], [40, 30, 15, 5, 10])[0]
        if prize == "freeze": await grant(s, uid, "freeze")
        else: u.coins += prize
    return {"prize": "🧊 Muzlatish" if prize == "freeze" else f"{prize} tanga"}

@app.post("/api/shop/{item}/{how}")
async def shop(item: str, how: str, uid: int = Depends(auth)):
    if item not in ITEMS: fail("Buyum topilmadi")
    kind, title, _, coins, stars = ITEMS[item]
    async with Session.begin() as s:
        u, p = await user_of(s, uid), await pair_of(s, uid, True)
        if not p: fail("Avval olovcha oching")
        owned = item in ("penguin", "fox") or await s.get(Inventory, (uid, item))
        if how == "equip":
            if not owned or kind == "freeze": fail("Avval sotib oling")
            setattr(p, kind, item)
            return {}
        if owned: fail("Sizda bor")
        if how == "coins":
            if u.coins < coins: fail("Tanga yetarli emas")
            u.coins -= coins
            await grant(s, uid, item)
            return {}
    if how != "stars" or not stars: fail("Noto‘g‘ri so‘rov")
    return {"link": await bot.create_invoice_link(title=title, description=title, payload=item,
        currency="XTR", prices=[LabeledPrice(label=title, amount=stars)])}

@app.get("/api/top")
async def top(_: int = Depends(auth)):
    async with Session() as s:
        rows = [{"name": p.name, "streak": alive(p)} for p in await s.scalars(select(Pair))]
    return sorted((r for r in rows if r["streak"]), key=lambda r: -r["streak"])[:20]
