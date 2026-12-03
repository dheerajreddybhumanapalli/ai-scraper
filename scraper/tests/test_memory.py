import fakeredis

from scraper.services.memory import Memory


def test_memory_roundtrip_and_keys():
    memory = Memory(client=fakeredis.FakeRedis(decode_responses=True))
    memory.set(7, "current_html", {"html": "<p>x</p>"})
    assert memory.get(7, "current_html") == {"html": "<p>x</p>"}
    memory.set(7, "rows", [1, 2, 3])
    assert memory.keys(7) == ["current_html", "rows"]
    assert memory.get(7, "missing", default="none") == "none"
    memory.clear(7)
    assert memory.keys(7) == []
