import pytest
from pydantic import ValidationError

from quotation.pricing import price
from quotation.schema import QuoteRequest, ServerItem


def request(bandwidth="none", **server):
    spec = {"role": "app", "qty": 1, "vcpu": 4, "ram_gb": 8, "storage_gb": 160} | server
    return QuoteRequest(client="Demo", servers=[ServerItem(**spec)], bandwidth=bandwidth)


def test_basic_total():
    q = price(request())
    assert (q["subtotal"], q["gst"], q["total"]) == (73200, 13176, 86376)


def test_windows_is_charged_per_vcpu():
    q = price(request(os="windows", managed_os=True))
    assert q["lines"][0]["unit_monthly"] == 6100 + 4 * 900


def test_discount_skips_bandwidth():
    q = price(request("10mbps"), discount_percent=10)
    assert q["total"] - q["gst"] == 73200 - 7320 + 120000


def test_discount_limit():
    with pytest.raises(ValueError):
        price(request(), discount_percent=90)


def test_missing_spec():
    with pytest.raises(ValueError, match="ram_gb"):
        price(request(ram_gb=None))


def test_llm_cannot_add_discount():
    with pytest.raises(ValidationError):
        QuoteRequest(client="x", servers=[{"role": "app"}], discount=90)
