"""Asset repository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.enums import AssetType
from app.models.asset import Asset


def create(db: Session, asset: Asset) -> Asset:
    db.add(asset)
    db.flush()
    return asset


def get(db: Session, asset_id: str) -> Asset | None:
    return db.get(Asset, asset_id)


def get_with_relations(db: Session, asset_id: str) -> Asset | None:
    stmt = (
        select(Asset)
        .where(Asset.id == asset_id)
        .options(
            selectinload(Asset.findings),
            selectinload(Asset.metric_signals),
        )
    )
    return db.execute(stmt).scalar_one_or_none()


def list_all(db: Session, *, limit: int = 100, offset: int = 0) -> list[Asset]:
    stmt = select(Asset).order_by(Asset.created_at.desc()).limit(limit).offset(offset)
    return list(db.execute(stmt).scalars().all())


def find_by_natural_key(db: Session, name: str, asset_type: AssetType) -> Asset | None:
    """Dedupe key used by the ingest pipeline — same (name, asset_type) is one asset."""
    stmt = select(Asset).where(Asset.name == name, Asset.asset_type == asset_type)
    return db.execute(stmt).scalar_one_or_none()
