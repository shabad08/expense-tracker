import os
from pathlib import Path

from sqlalchemy import (Column, Float, ForeignKey, Integer, MetaData, String,
                        Table, create_engine, text)

url = os.getenv("DATABASE_URL") or f"sqlite:///{Path(__file__).parent / 'tracker.db'}"
for prefix in ("postgres://", "postgresql://"):
    if url.startswith(prefix):
        url = "postgresql+psycopg://" + url[len(prefix):]
engine = create_engine(url, pool_pre_ping=True)
meta = MetaData()

Table("users", meta,
      Column("id", Integer, primary_key=True),
      Column("username", String(30), unique=True, nullable=False),
      Column("password_hash", String(255), nullable=False))
Table("expenses", meta,
      Column("id", Integer, primary_key=True),
      Column("user_id", ForeignKey("users.id"), nullable=False, index=True),
      Column("date", String(10), nullable=False),
      Column("description", String(200), nullable=False),
      Column("amount", Float, nullable=False),
      Column("category", String(30), nullable=False),
      Column("auto", Integer, nullable=False, default=0))
Table("budgets", meta,
      Column("user_id", ForeignKey("users.id"), primary_key=True),
      Column("category", String(30), primary_key=True),
      Column("amount", Float, nullable=False))
meta.create_all(engine)


def query(sql, **params):
    with engine.begin() as con:
        return [dict(r) for r in con.execute(text(sql), params).mappings()]


def execute(sql, **params):
    """Run a write and return the number of rows changed."""
    with engine.begin() as con:
        return con.execute(text(sql), params).rowcount
