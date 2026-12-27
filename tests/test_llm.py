import pytest

from quotation.llm import extract

GOOD = '{"client": "Demo", "servers": [{"role": "app"}]}'


def test_falls_back_on_bad_output():
    providers = [("first", lambda s, t: "not json"), ("second", lambda s, t: GOOD)]
    result, used = extract("x", providers)
    assert used == "second" and result.servers[0].missing()


def test_raises_when_all_fail():
    with pytest.raises(RuntimeError):
        extract("x", [("only", lambda s, t: "{}")])
