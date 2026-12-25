from pydantic import BaseModel, Field, ConfigDict
from app.core.schemas import VersionedCommand


class ScanInput(VersionedCommand):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    code: str = Field(min_length=1, max_length=80, pattern=r"^[A-Z0-9-]+$")


class ScanProgress(BaseModel):
    scanned: int = Field(ge=0)
    total: int = Field(ge=0)


class ScanDocument(BaseModel):
    id: str
    code: str
    version: int
    status: str
    supplierName: str
    progress: ScanProgress
    canScan: bool


class ScanDocuments(BaseModel):
    items: list[ScanDocument]
    total: int
    offset: int
    limit: int


class ScanHistoryItem(BaseModel):
    code: str
    skuCode: str
    skuName: str
    scannedAt: str


class ScanHistory(BaseModel):
    items: list[ScanHistoryItem]
    total: int
    offset: int
    limit: int
