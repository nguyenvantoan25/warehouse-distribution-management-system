from typing import Literal
from pydantic import ConfigDict, Field
from app.core.schemas import VersionedCommand


class CartonScan(VersionedCommand):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    code: str = Field(min_length=1, max_length=80, pattern=r"^[A-Z0-9-]+$")
    condition: Literal["good", "quarantined"] = "good"
