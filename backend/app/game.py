import re
from datetime import datetime, timedelta, timezone
from sqlalchemy import or_, select
from .db import Inventory, Pair, User

def today():
    return datetime.now(timezone(timedelta(hours=5))).date()

# id: (turi, nomi, belgi, tanga, stars)
ITEMS = {
    "penguin": ("species", "Pingvincha", "🐧", 0, 0), "fox": ("species", "Tulkicha", "🦊", 0, 0),
    "panda": ("species", "Panda", "🐼", 300, 30), "wolf": ("species", "Bo‘ri", "🐺", 400, 40),
    "lion": ("species", "Arslon", "🦁", 600, 60), "dragon": ("species", "Ajdarcha", "🐉", 900, 90),
    "emperor": ("species", "Imperator", "👑", 1200, 120), "phoenix": ("species", "Feniks", "✨", 1500, 150),
    "cap": ("hat", "Kepka", "🧢", 100, 10), "crown": ("hat", "Toj", "👑", 500, 50),
    "phones": ("hat", "Quloqchin", "🎧", 200, 20), "santa": ("hat", "Yangi yil shapkasi", "🎅", 150, 15),
    "night": ("bg", "Tun", "🌙", 100, 10), "snow": ("bg", "Qor", "❄️", 150, 15),
    "space": ("bg", "Kosmos", "🪐", 300, 30),
    "freeze": ("freeze", "Olov muzlatish", "🧊", 200, 20),
}
BAD = re.compile(r"(@\w|t\.me|https?:|www\.|(\d[\s\-()]*){7,}|\b(jalab|qo[‘'`]?toq|dalbayob|haromi|fuck|bitch|бля|сука|хуй))", re.I)

async def pair_of(s, uid, lock=False):
    q = select(Pair).where(or_(Pair.a == uid, Pair.b == uid))
    return await s.scalar(q.with_for_update() if lock else q)

async def user_of(s, uid):
    u = await s.get(User, uid, with_for_update=True)
    if not u:
        u = User(id=uid, coins=0, taps=0)
        s.add(u)
        await s.flush()
    return u

def alive(p):
    ok = p.last_day and (today() - p.last_day).days - 1 <= p.freezes
    return p.streak if ok else 0

def mark_note(p, uid):
    t = today()
    if p.a == uid: p.a_day = t
    else: p.b_day = t
    if p.a_day == t and p.b_day == t and p.last_day != t:
        missed = (t - p.last_day).days - 1 if p.last_day else 0
        if alive(p):
            p.freezes -= max(missed, 0)
            p.streak += 1
        else:
            p.streak = 1
        p.last_day = t

async def grant(s, uid, item):
    if item == "freeze":
        p = await pair_of(s, uid, True)
        if p: p.freezes += 1
        else: (await user_of(s, uid)).coins += ITEMS[item][3]
    elif not await s.get(Inventory, (uid, item)):
        s.add(Inventory(user_id=uid, item=item))

async def join(s, uid, pid):
    await user_of(s, uid)
    p = await s.get(Pair, pid, with_for_update=True)
    if not p or p.b or p.a == uid:
        return None
    old = await pair_of(s, uid, True)
    if old:
        if old.b: return None
        await s.delete(old)
        await s.flush()
    p.b = uid
    for i in (p.a, uid):
        (await user_of(s, i)).coins += 50
    return p
