import asyncio
from datetime import datetime
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.kitchen_orders import engine, ticket
from custom_components.kitchen_orders.const import DOMAIN
from homeassistant import config_entries
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

LINES = [{"cat": "Salate", "name": "Mozzarella", "n": 3}, {"cat": "Tiefkühl", "name": "Grüne Muscheln", "n": 1}]


@pytest.fixture
async def entry(hass, hass_storage):
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain=DOMAIN, data={"title": "Test"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.fixture
def manager(entry):
    return entry.runtime_data


@pytest.fixture
async def ws(hass, entry, hass_ws_client):
    client = await hass_ws_client(hass)

    async def call(kind, **data):
        await client.send_json_auto_id({"type": f"{DOMAIN}/{kind}", **data})
        while (msg := await client.receive_json())["type"] != "result":
            pass
        return msg

    call.client = client
    return call


@pytest.fixture
def phone(hass, manager):
    manager.config["notify"] = "mobile_app_test"
    return async_mock_service(hass, "notify", "mobile_app_test")


async def test_flow(hass):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    with patch(f"custom_components.{DOMAIN}.async_setup_entry", return_value=True), patch(f"custom_components.{DOMAIN}.async_setup", return_value=True):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"title": " "})
        await hass.async_block_till_done()
    assert result["data"] == {"title": "Küchenbestellung"}


async def test_order_to_phone(hass, ws, manager, phone):
    first = (await ws("order", order_id="order-0001", lines=[*LINES, {"cat": "Sonstiges", "name": "Bier\x1b@ dunkel", "n": 1}]))["result"]
    assert first["no"] == 1
    # the same order again (answer got lost): no second ticket
    assert (await ws("order", order_id="order-0001", lines=LINES))["result"]["no"] == 1
    await hass.async_block_till_done()
    assert len(phone) == 1
    assert phone[0].data["title"].startswith("Bon 1 · ")
    assert phone[0].data["message"] == "— Salate —\n3x Mozzarella\n— Tiefkühl —\n1x Grüne Muscheln\n— Sonstiges —\n1x Bier @ dunkel"
    assert manager.orders["order-0001"]["out"] == {"state": "ok", "error": None}
    assert hass.states.get("sensor.kitchen_orders_open_orders").state == "1"


async def test_invalid(ws, manager):
    for lines in ([], [{"cat": "A", "name": "", "n": 1}], [{"cat": "A", "name": "x", "n": 0}], [{"cat": "A", "name": "x" * 41, "n": 1}]):
        assert (await ws("order", order_id="order-0001", lines=lines))["error"]["code"] == "invalid"
    assert not manager.orders


async def test_check_and_reorder(hass, ws, manager, phone):
    await ws("order", order_id="order-0001", lines=LINES)
    assert (await ws("receive", order_id="order-0001", line=0, got=2))["success"]
    assert not (await ws("receive", order_id="order-0001", line=0, got=4))["success"]
    assert not (await ws("receive", order_id="order-0001", line=-1, got=1))["success"]
    assert (await ws("close", order_id="order-0001", reorder="order-0002"))["success"]
    new = manager.orders["order-0002"]
    assert (new["no"], new["ref"]) == (2, 1)
    assert [(li["name"], li["n"], li["got"]) for li in new["lines"]] == [("Mozzarella", 1, 0), ("Grüne Muscheln", 1, 0)]
    # a second tap does not order again
    assert (await ws("close", order_id="order-0001", reorder="order-0003"))["error"]["code"] == "closed"
    assert (await ws("close", order_id="order-0002", complete=True))["success"]
    await hass.async_block_till_done()
    assert len(phone) == 2
    assert "Nachlieferung zu Bon 1" in phone[1].data["message"]
    assert hass.states.get("sensor.kitchen_orders_open_orders").state == "0"
    assert (await ws("reopen", order_id="order-0002"))["success"]
    assert manager.orders["order-0002"]["closed"] is None


async def test_failure_is_visible(hass, ws, manager):
    await ws("order", order_id="order-0001", lines=LINES)
    await hass.async_block_till_done()
    assert "Weder Drucker noch Handy" in manager.orders["order-0001"]["out"]["error"]
    manager.config["notify"] = "mobile_app_gibt_es_nicht"
    await ws("reprint", order_id="order-0001")
    await hass.async_block_till_done()
    assert manager.orders["order-0001"]["out"]["state"] == "error"
    calls = async_mock_service(hass, "notify", "mobile_app_gibt_es_nicht")
    await ws("reprint", order_id="order-0001")
    await hass.async_block_till_done()
    assert manager.orders["order-0001"]["out"]["state"] == "ok"
    assert calls[0].data["title"].endswith("Kopie")


async def test_unexpected_error_is_visible(hass, ws, manager, phone):
    with patch.object(ticket, "as_text", side_effect=KeyError):
        await ws("order", order_id="order-0001", lines=LINES)
        await hass.async_block_till_done()
    assert manager.orders["order-0001"]["out"]["state"] == "error"


async def test_numbers_and_cleanup(hass, manager, phone):
    tz = dt_util.get_default_time_zone()
    def at(day, hour):
        return patch("custom_components.kitchen_orders.core.dt_util.now", return_value=datetime(2026, 5, day, hour, tzinfo=tz))
    with at(1, 23):
        assert manager.order("order-0001", LINES)["no"] == 1
        manager.close("order-0001")
    with at(2, 1):  # same shift
        assert manager.order("order-0002", LINES)["no"] == 2
    with at(2, 10):
        assert manager.order("order-0003", LINES)["no"] == 1
    with at(20, 10):
        manager.order("order-0004", LINES)
    assert list(manager.orders) == ["order-0002", "order-0003", "order-0004"]  # open ones stay
    await hass.async_block_till_done()


async def test_restart(hass, entry, manager, phone):
    manager.order("order-0001", LINES)
    await hass.async_block_till_done()
    manager.orders["order-0001"]["out"]["state"] = "sending"
    assert await hass.config_entries.async_reload(entry.entry_id)
    order = entry.runtime_data.orders["order-0001"]
    assert order["out"]["state"] == "error"
    assert entry.runtime_data.config["notify"] == "mobile_app_test"
    assert entry.runtime_data.order("order-0002", LINES)["no"] == 2
    await hass.async_block_till_done()


async def test_config(hass, ws, manager):
    await ws("subscribe")
    cfg = (await ws.client.receive_json())["event"]["config"]
    assert [c["name"] for c in cfg["catalog"]] == ["Pizza", "Salate", "Tiefkühl", "Verpackungen"]
    assert (await ws("config", config={**cfg, "catalog": [{"name": "A", "items": ["x", "x "]}]}))["success"]
    assert manager.config["catalog"] == [{"name": "A", "items": ["x"]}]
    assert (await ws("config", config=cfg))["error"]["code"] == "outdated"
    assert (await ws("config", config={**cfg, "rev": 1, "host": "a b"}))["error"]["code"] == "invalid"


async def test_without_check(hass, ws, manager, phone):
    await ws("order", order_id="order-0001", lines=LINES)
    await hass.async_block_till_done()
    assert manager.orders["order-0001"]["closed"] is None
    assert (await ws("config", config={**manager.config, "check": False}))["success"]
    assert manager.orders["order-0001"]["closed"]  # nobody could close it any more
    await ws("order", order_id="order-0002", lines=LINES)
    await hass.async_block_till_done()
    order = manager.orders["order-0002"]
    assert order["closed"] and order["checked"] is False
    # a failed ticket stays until it is out or dismissed
    manager.config["notify"] = "mobile_app_weg"
    for oid in ("order-0003", "order-0004"):
        await ws("order", order_id=oid, lines=LINES)
    await hass.async_block_till_done()
    assert manager.orders["order-0003"]["closed"] is None
    manager.config["notify"] = "mobile_app_test"
    assert (await ws("reprint", order_id="order-0003"))["success"]
    await hass.async_block_till_done()
    assert manager.orders["order-0003"]["closed"]
    assert (await ws("close", order_id="order-0004"))["success"]
    assert manager.orders["order-0004"]["checked"] is False


def test_config_of_first_version():
    old = engine.default_config()
    del old["check"]
    assert engine.CONFIG(old)["check"] is True


async def test_staff(ws, phone, hass_admin_user):
    hass_admin_user.groups = []
    assert (await ws("order", order_id="order-0001", lines=LINES))["success"]
    assert (await ws("config", config={}))["error"]["code"] == "unauthorized"
    assert (await ws("test"))["error"]["code"] == "unauthorized"


# ---------------------------------------------------------------- printer
class Printer:
    """Answers like a TM-T88V."""

    def __init__(self, offline=0x12, paper=0x12, done=True, silent=False):
        self.offline, self.paper, self.done, self.silent, self.got = offline, paper, done, silent, b""

    async def __aenter__(self):
        self.server = await asyncio.start_server(self._client, "127.0.0.1", 0)
        self.port = self.server.sockets[0].getsockname()[1]
        return self

    async def __aexit__(self, *_):
        self.server.close()

    async def _client(self, reader, writer):
        while data := await reader.read(4096):
            self.got += data
            if self.silent:
                continue
            if ticket.ASK_OFFLINE in data:
                writer.write(bytes([self.offline]))
            if ticket.ASK_PAPER in data:
                writer.write(bytes([self.paper]))
            if ticket.ASK_DONE in data and self.done:
                writer.write(b"\x00")
        writer.close()


@pytest.mark.usefixtures("socket_enabled")
async def test_printer(hass, ws, manager):
    async with Printer() as p:
        manager.config.update(host="127.0.0.1", port=p.port)
        assert (await ws("test"))["success"]
        await ws("order", order_id="order-0001", lines=LINES)
        await hass.async_block_till_done()
        assert manager.orders["order-0001"]["out"]["state"] == "ok"
        assert p.got.count(ticket.CUT) == 2
        assert "Grüne Muscheln".encode("cp1252") in p.got
        assert "äöü ÄÖÜ ß".encode("cp1252") in p.got


@pytest.mark.usefixtures("socket_enabled")
@pytest.mark.parametrize(("kw", "text"), [
    ({"offline": 0x16}, "Deckel"), ({"offline": 0x32}, "Papier"), ({"paper": 0x72}, "Papier"),
    ({"offline": 0x52}, "Störung"), ({"done": False}, "nicht bestätigt"),
])
async def test_printer_problems(kw, text):
    real = asyncio.timeout
    async with Printer(**kw) as p:
        with patch.object(ticket.asyncio, "timeout", lambda s: real(min(s, 0.3))), pytest.raises(ticket.PrintError, match=text):
            await ticket.async_print("127.0.0.1", p.port, b"x")


@pytest.mark.usefixtures("socket_enabled")
async def test_printer_without_answers_and_gone():
    real = asyncio.timeout
    with patch.object(ticket.asyncio, "timeout", lambda s: real(min(s, 0.3))):
        async with Printer(silent=True) as p:
            await ticket.async_print("127.0.0.1", p.port, b"bon")
            await asyncio.sleep(0.05)
            assert b"bon" in p.got
        with pytest.raises(ticket.PrintError, match="nicht erreichbar"):
            await ticket.async_print("127.0.0.1", p.port, b"bon")


def test_layout():
    order = {"no": 7, "at": "2026-05-01T18:05:00+02:00", "ref": 3, "lines": [
        {"cat": "Tiefkühl", "name": "Scampi groß mit Schale", "n": 12, "got": 0}]}
    text = ticket.as_escpos(order, copy=True).decode("cp1252")
    assert "BON 7" in text and "NACHLIEFERUNG zu Bon 3" in text and "KOPIE" in text
    assert "12x Scampi groß mit\n    Schale\n" in text  # wrapped at 21 characters
