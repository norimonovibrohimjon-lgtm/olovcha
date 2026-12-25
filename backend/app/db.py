import os
from datetime import date, datetime
from sqlalchemy import BigInteger, DateTime, func
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

url = os.environ["DATABASE_URL"].split("?")[0].replace("postgresql://", "postgresql+asyncpg://", 1)
local = "localhost" in url or "127.0.0.1" in url
engine = create_async_engine(url, pool_pre_ping=True,
    connect_args={"statement_cache_size": 0, **({} if local else {"ssl": True})})
Session = async_sessionmaker(engine, expire_on_commit=False)

class Base(DeclarativeBase): pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    coins: Mapped[int] = mapped_column(default=0)
    taps: Mapped[int] = mapped_column(default=0)
    tap_day: Mapped[date | None]
    spin_day: Mapped[date | None]

class Pair(Base):
    __tablename__ = "pairs"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int] = mapped_column(BigInteger)
    b: Mapped[int | None] = mapped_column(BigInteger)
    name: Mapped[str]
    species: Mapped[str]
    hat: Mapped[str | None]
    bg: Mapped[str | None]
    streak: Mapped[int] = mapped_column(default=0)
    freezes: Mapped[int] = mapped_column(default=0)
    last_day: Mapped[date | None]
    a_day: Mapped[date | None]
    b_day: Mapped[date | None]
    reminded: Mapped[date | None]

class Inventory(Base):
    __tablename__ = "inventory"
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    item: Mapped[str] = mapped_column(primary_key=True)

class Note(Base):
    __tablename__ = "notes"
    id: Mapped[int] = mapped_column(primary_key=True)
    pair_id: Mapped[int]
    user_id: Mapped[int] = mapped_column(BigInteger)
    text: Mapped[str]
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class Payment(Base):
    __tablename__ = "payments"
    charge_id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger)
    item: Mapped[str]
