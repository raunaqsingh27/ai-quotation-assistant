from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    # Unknown fields are rejected, so an LLM cannot slip in a price or discount.
    model_config = ConfigDict(extra="forbid")


class ServerItem(Strict):
    role: str
    qty: int | None = Field(None, ge=1)
    vcpu: int | None = Field(None, ge=1)
    ram_gb: int | None = Field(None, ge=1)
    storage_gb: int | None = Field(None, ge=1)
    os: Literal["linux", "windows"] | None = None
    managed_os: bool = False
    antivirus: bool = False
    backup: bool = False
    managed_database: bool = False
    source: str = ""       # sentence or Excel row it came from
    assumed: bool = False  # True if specs were suggested, not stated

    def missing(self) -> list[str]:
        fields = ["qty", "vcpu", "ram_gb", "storage_gb"]
        if self.managed_os:
            fields.append("os")
        return [f for f in fields if getattr(self, f) is None]


class QuoteRequest(Strict):
    client: str
    servers: list[ServerItem] = Field(min_length=1)
    bandwidth: Literal["none", "10mbps", "100mbps", "250mbps"] = "none"
