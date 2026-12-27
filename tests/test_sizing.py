import pytest

from quotation.schema import ServerItem
from quotation.sizing import SECTIONS, retrieve, suggest


def no_embed(text):
    raise RuntimeError("offline")


def reply(section):
    return [("fake", lambda s, u: '{"vcpu": 8, "ram_gb": 32, "storage_gb": 500, '
                                  f'"section": "{section}", "reason": "r"}}')]


def test_only_blanks_are_filled():
    found, _ = retrieve("database server", embed=no_embed)
    new, _ = suggest(ServerItem(role="database server", vcpu=16), "x",
                     reply(found[0]), no_embed)
    assert (new.vcpu, new.ram_gb, new.assumed) == (16, 32, True)


def test_made_up_citation_is_rejected():
    with pytest.raises(RuntimeError):
        suggest(ServerItem(role="db"), "x", reply("Nope"), no_embed)


def test_all_tiers_of_the_server_type_are_retrieved():
    found, _ = retrieve("app server", embed=no_embed)
    assert len(found) == 3 and all(t.startswith("Web or app") for t in found)
