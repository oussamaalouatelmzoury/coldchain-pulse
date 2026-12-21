from __future__ import annotations

import random

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import Device, Shipment, User
from app.services.auth import hash_password

HUBS = {
    "Jebel Ali Port": (25.011, 55.061),
    "DXB Cargo Village": (25.2532, 55.3657),
    "Dubai CommerCity": (25.2405, 55.3768),
    "KEZAD Abu Dhabi": (24.7896, 54.6731),
    "Sharjah Airport Free Zone": (25.3286, 55.5172),
}
DESTINATIONS = {
    "Cleveland Clinic Abu Dhabi": (24.4996, 54.3895),
    "Rashid Hospital": (25.2353, 55.3166),
    "Al Ain Hospital": (24.2167, 55.7440),
    "Sheikh Khalifa Hospital, Fujairah": (25.1288, 56.3265),
    "Al Qassimi Hospital, Sharjah": (25.3440, 55.4210),
    "Saqr Hospital, Ras Al Khaimah": (25.7770, 55.9440),
}
PRODUCTS = ["COVID-19 vaccines", "Insulin", "Biologics", "Blood plasma", "Oncology drugs"]


def build_route(a: tuple[float, float], b: tuple[float, float], rnd: random.Random) -> list:
    """Straight line with slight jitter so routes look less synthetic (no road routing yet)."""
    steps = 12
    pts = []
    for i in range(steps + 1):
        f = i / steps
        jitter = 0 if i in (0, steps) else rnd.uniform(-0.01, 0.01)
        pts.append([a[0] + (b[0] - a[0]) * f + jitter, a[1] + (b[1] - a[1]) * f + jitter])
    return pts


async def init_db(session: AsyncSession) -> None:
    await session.execute(text("CREATE EXTENSION IF NOT EXISTS timescaledb"))
    await session.execute(
        text("SELECT create_hypertable('readings', 'time', if_not_exists => TRUE)")
    )
    await session.commit()


async def seed(session: AsyncSession, n: int) -> None:
    existing = await session.scalar(select(func.count()).select_from(Shipment))
    if existing:
        return
    rnd = random.Random(42)
    hubs, dests = list(HUBS.items()), list(DESTINATIONS.items())
    for i in range(n):
        (o_name, o), (d_name, d) = rnd.choice(hubs), rnd.choice(dests)
        device = Device(serial=f"RF-{1000 + i}")
        session.add(device)
        await session.flush()
        session.add(
            Shipment(
                device_id=device.id,
                product=rnd.choice(PRODUCTS),
                origin=o_name,
                destination=d_name,
                route=build_route(o, d, rnd),
            )
        )
    await session.commit()


DEMO_USERS = (
    ("operator@coldchain.demo", "operator"),
    ("viewer@coldchain.demo", "viewer"),
)


async def seed_users(session: AsyncSession) -> None:
    """Demo accounts so visitors can try both roles without signing up."""
    passwords = {
        "operator": settings.demo_operator_password,
        "viewer": settings.demo_viewer_password,
    }
    for email, role in DEMO_USERS:
        if await session.scalar(select(User).where(User.email == email)) is None:
            session.add(User(email=email, password_hash=hash_password(passwords[role]), role=role))
    await session.commit()
