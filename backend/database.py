from __future__ import annotations

import os
from pathlib import Path
from typing import Generator

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{(BASE_DIR / 'radclean.db').as_posix()}"

engine_kwargs = {
    "future": True,
    "echo": os.getenv("SQL_ECHO", "false").lower() == "true",
}

if DATABASE_URL.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **engine_kwargs)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, future=True)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def seed_machines() -> None:
    from .models import Machine

    default_machines = [
        ("Lavadora 1", "lavar"),
        ("Lavadora 2", "lavar"),
        ("Lavadora 3", "lavar"),
        ("Lavadora 4", "lavar"),
        ("Secadora 1", "secar"),
        ("Secadora 2", "secar"),
    ]

    db = SessionLocal()
    try:
        if db.query(Machine).count() == 0:
            db.add_all([Machine(nome=nome, tipo=tipo) for nome, tipo in default_machines])
            db.commit()
    finally:
        db.close()


def init_db() -> None:
    from . import models  # noqa: F401 - registra modelos no metadata

    Base.metadata.create_all(bind=engine)
    seed_machines()
