from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


class CatalogCommand(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class PartnerCreate(CatalogCommand):
    name: str = Field(min_length=2, max_length=150)
    kind: Literal["RETAILER", "SUPPLIER"]


class SkuCreate(CatalogCommand):
    code: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=2, max_length=150)
    base_unit: str = Field(min_length=1, max_length=30)
    owner_id: str


class SupplyCreate(CatalogCommand):
    supplier_id: str
    owner_id: str
    sku_id: str


class SupplyCodeCreate(CatalogCommand):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    supplier_id: str = Field(min_length=1)
    sku_code: str | None = Field(
        default=None, min_length=1, max_length=60,
        description="Omit or null to generate an internal SP-<12 uppercase hex> SKU; provide an existing code to reuse a product. Blank strings are invalid.",
    )
    product_name: str | None = Field(default=None, min_length=2, max_length=150)
    storage_grade: int | None = Field(default=None, ge=1, le=5, strict=True)


class LocationCreate(CatalogCommand):
    warehouse_id: str
    code: str = Field(min_length=1, max_length=40)


class WarehouseCreate(CatalogCommand):
    name: str = Field(min_length=2, max_length=150)
