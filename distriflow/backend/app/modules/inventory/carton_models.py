"""Individual cartons: identity is never inferred from aggregate legacy balances."""
from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from .models import uid


class SkuLocation(Base):
    __tablename__ = "sku_locations"
    __table_args__ = (UniqueConstraint("warehouse_id", "sku_id", name="uq_sku_home"),)
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    warehouse_id: Mapped[str] = mapped_column(ForeignKey("warehouses.id"))
    sku_id: Mapped[str] = mapped_column(ForeignKey("skus.id"))
    location_id: Mapped[str] = mapped_column(ForeignKey("storage_locations.id"), unique=True)


class Carton(Base):
    __tablename__ = "cartons"
    __table_args__ = (CheckConstraint(
        "state IN ('expected','received','quarantined','stocked','reserved','issued')", name="ck_carton_state"),
        CheckConstraint("slot_id IS NULL OR (location_id IS NOT NULL AND location_id = slot_id AND state IN ('stocked','reserved','quarantined'))", name="ck_carton_active_slot"))
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    code: Mapped[str] = mapped_column(String(80), unique=True)
    sku_id: Mapped[str] = mapped_column(ForeignKey("skus.id"), index=True)
    warehouse_id: Mapped[str] = mapped_column(ForeignKey("warehouses.id"), index=True)
    inbound_line_id: Mapped[str] = mapped_column(ForeignKey("inbound_lines.id"), index=True)
    location_id: Mapped[str | None] = mapped_column(ForeignKey("storage_locations.id"), nullable=True)
    # Active occupancy is unique; historical location_id remains after issue.
    slot_id: Mapped[str | None] = mapped_column(ForeignKey("storage_locations.id"), nullable=True, unique=True)
    balance_id: Mapped[str | None] = mapped_column(ForeignKey("inventory_balances.id"), nullable=True, index=True)
    outbound_line_id: Mapped[str | None] = mapped_column(ForeignKey("outbound_lines.id"), nullable=True, index=True)
    state: Mapped[str] = mapped_column(String, default="expected")
    inbound_scanned_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    inbound_scanned_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    outbound_scanned_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    outbound_scanned_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
