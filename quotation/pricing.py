import json
from math import ceil
from pathlib import Path

from .schema import QuoteRequest, ServerItem

RATES = json.loads((Path(__file__).parent.parent / "data" / "ratecard.json").read_text())


def compute_cost(s: ServerItem) -> int:
    """Cheapest monthly price for one VM: try every base plus add-ons."""
    a = RATES["addons"]
    return min(
        b["price"]
        + max(0, s.vcpu - b["vcpu"]) * a["vcpu"]
        + max(0, s.ram_gb - b["ram_gb"]) * a["ram_gb"]
        + ceil(max(0, s.storage_gb - b["storage_gb"]) / 50) * a["storage_50gb"]
        for b in RATES["bases"]
    )


def management_cost(s: ServerItem) -> int:
    """Monthly management charges for one VM."""
    m = RATES["management"]
    total = 0
    if s.managed_os:
        total += m["linux_per_vm"] if s.os == "linux" else m["windows_per_vcpu"] * s.vcpu
    total += m["antivirus_per_vm"] * s.antivirus
    total += m["backup_per_vm"] * s.backup
    total += m["database_per_vm"] * s.managed_database
    return total


def price(request: QuoteRequest, discount_percent: int = 0) -> dict:
    """Annual quotation. The discount comes from the reviewer, never from the LLM."""
    limit = RATES["max_discount_percent"]
    if not 0 <= discount_percent <= limit:
        raise ValueError(f"Discount must be between 0 and {limit}%")

    lines = []
    for s in request.servers:
        if s.missing():
            raise ValueError(f"{s.role}: missing {', '.join(s.missing())}")
        unit = compute_cost(s) + management_cost(s)
        lines.append({"role": s.role, "qty": s.qty, "unit_monthly": unit,
                      "annual": unit * s.qty * 12, "assumed": s.assumed})

    subtotal = sum(line["annual"] for line in lines)
    discount = round(subtotal * discount_percent / 100)
    bandwidth = RATES["bandwidth_annual"][request.bandwidth]
    taxable = subtotal - discount + bandwidth  # no discount on bandwidth
    gst = round(taxable * RATES["gst_percent"] / 100)
    return {"lines": lines, "subtotal": subtotal, "discount": discount,
            "bandwidth": bandwidth, "gst": gst, "total": taxable + gst}
