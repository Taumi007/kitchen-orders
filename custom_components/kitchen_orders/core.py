"""Orders, catalogue and their way to the cellar."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import timedelta
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import engine, ticket
from .const import DAY_START, DOMAIN, KEEP_DAYS, STORAGE_KEY, STORAGE_VERSION

_LOGGER = logging.getLogger(__name__)


class OrdersError(HomeAssistantError):
    """Refused change; code is passed on to the panel."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class KitchenOrders:
    """Everything the panel works with."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY, atomic_writes=True)
        self.config: dict[str, Any] = {}
        self.orders: dict[str, dict[str, Any]] = {}
        self._counter = {"day": "", "no": 0}
        self._listeners: set[Callable[[set[str]], None]] = set()
        self._lock = asyncio.Lock()  # one ticket after the other

    async def async_setup(self) -> None:
        if data := await self._store.async_load():
            self.config = engine.CONFIG(data["config"])
            self.orders = {o["id"]: o for o in data["orders"]}
            self._counter = data["counter"]
        else:
            self.config = engine.default_config()
        for order in self.orders.values():
            if order["out"]["state"] == "sending":  # Home Assistant was stopped in between
                order["out"] = {"state": "error", "error": "Unterbrochen – bitte prüfen, ob der Bon da ist"}

    async def async_unload(self) -> None:
        await self._store.async_save(self._data())

    def _data(self) -> dict[str, Any]:
        return {"config": self.config, "orders": list(self.orders.values()), "counter": self._counter}

    @callback
    def add_listener(self, listener: Callable[[set[str]], None]) -> CALLBACK_TYPE:
        """listener(parts) with parts of {config, orders}."""
        self._listeners.add(listener)
        return lambda: self._listeners.discard(listener)

    @callback
    def _save(self, part: str) -> None:
        self._store.async_delay_save(self._data, 1)
        for listener in list(self._listeners):
            listener({part})

    # -------------------------------------------------------------- orders
    @callback
    def order(self, oid: str, lines: list[dict[str, Any]], ref: int | None = None) -> dict[str, Any]:
        """Take an order and send it down. Sending the same id again (bad Wi-Fi) changes nothing."""
        if existing := self.orders.get(oid):
            return existing
        try:
            engine.ORDER_ID(oid)
            lines = engine.LINES(lines)
        except vol.Invalid as err:
            raise OrdersError("invalid", f"Ungültige Bestellung: {err}") from err
        now = dt_util.now()
        self._prune()
        day = (now - timedelta(hours=DAY_START)).date().isoformat()
        self._counter = {"day": day, "no": self._counter["no"] + 1 if self._counter["day"] == day else 1}
        new = self.orders[oid] = {
            "id": oid, "no": self._counter["no"], "at": now.isoformat(), "ref": ref,
            "lines": [{**li, "got": 0} for li in lines], "closed": None, "out": {"state": "sending", "error": None}}
        self._send(new, copy=False)
        return new

    def _open(self, oid: str) -> dict[str, Any]:
        order = self.orders.get(oid)
        if order is None or order["closed"]:
            raise OrdersError("closed", "Diese Bestellung ist schon abgeschlossen")
        return order

    @callback
    def receive(self, oid: str, line: int, got: int) -> None:
        """Tick off what came up."""
        order = self._open(oid)
        if not 0 <= line < len(order["lines"]) or not 0 <= got <= order["lines"][line]["n"]:
            raise OrdersError("invalid", "Ungültige Menge")
        order["lines"][line]["got"] = got
        self._save("orders")

    @callback
    def close(self, oid: str, complete: bool = False, reorder: str | None = None) -> None:
        """Finish an order; reorder is the id of a new order for what is missing."""
        order = self._open(oid)
        if complete:
            for line in order["lines"]:
                line["got"] = line["n"]
        if reorder:
            rest = engine.missing(order)
            if not rest:
                raise OrdersError("invalid", "Es fehlt nichts")
            self.order(reorder, rest, ref=order["no"])
        order["closed"] = dt_util.now().isoformat()
        order["checked"] = self.config["check"]
        self._save("orders")

    @callback
    def _finish_unchecked(self) -> None:
        """Without the check an order is done as soon as the ticket is out; failed ones stay open."""
        if self.config["check"]:
            return
        for order in self.orders.values():
            if not order["closed"] and order["out"]["state"] == "ok":
                order["closed"] = dt_util.now().isoformat()
                order["checked"] = False

    @callback
    def reopen(self, oid: str) -> None:
        if oid not in self.orders:
            raise OrdersError("invalid", "Diese Bestellung gibt es nicht mehr")
        self.orders[oid]["closed"] = None
        self._save("orders")

    def _prune(self) -> None:
        limit = dt_util.now() - timedelta(days=KEEP_DAYS)
        self.orders = {k: o for k, o in self.orders.items()
                       if not o["closed"] or dt_util.parse_datetime(o["closed"], raise_on_error=True) > limit}

    # -------------------------------------------------------------- output
    @callback
    def reprint(self, oid: str) -> None:
        order = self._open(oid)
        if order["out"]["state"] != "sending":
            self._send(order, copy=True)

    @callback
    def _send(self, order: dict[str, Any], copy: bool) -> None:
        order["out"] = {"state": "sending", "error": None}
        self._save("orders")
        self._entry.async_create_task(self.hass, self._async_send(order, copy), f"{DOMAIN} ticket")

    async def _async_send(self, order: dict[str, Any], copy: bool) -> None:
        error: str | None = "Unerwarteter Fehler"
        try:
            await self.async_output(order, copy)
            error = None
        except ticket.PrintError as err:
            error = str(err)
            _LOGGER.warning("Bon %s: %s", order["no"], error)
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Bon %s", order["no"])
        finally:
            # whatever happens: the kitchen must see that the cellar knows nothing
            order["out"] = {"state": "error" if error else "ok", "error": error}
            self._finish_unchecked()
            self._save("orders")

    async def async_output(self, order: dict[str, Any], copy: bool = False) -> None:
        """Printer and/or phone; raises PrintError if one of them failed."""
        cfg = dict(self.config)
        if not cfg["host"] and not cfg["notify"]:
            raise ticket.PrintError("Weder Drucker noch Handy eingestellt")
        errors = []
        async with self._lock:
            if cfg["notify"]:
                title, message = ticket.as_text(order, copy)
                try:
                    await self.hass.services.async_call("notify", cfg["notify"], {"title": title, "message": message}, blocking=True)
                except (HomeAssistantError, vol.Invalid, TimeoutError) as err:
                    _LOGGER.debug("notify.%s: %s", cfg["notify"], err)
                    errors.append("Nachricht ans Handy fehlgeschlagen")
            if cfg["host"]:
                try:
                    await ticket.async_print(cfg["host"], cfg["port"], ticket.as_escpos(order, copy))
                except ticket.PrintError as err:
                    errors.append(str(err))
        if errors:
            raise ticket.PrintError(", ".join(errors))

    async def async_test(self) -> None:
        """A sample ticket."""
        cat = self.config["catalog"][0]
        order = {"no": 0, "at": dt_util.now().isoformat(), "ref": None, "lines": [
            *({"cat": cat["name"], "name": n, "n": i + 1, "got": 0} for i, n in enumerate(cat["items"][:3])),
            {"cat": "Testbon", "name": "Umlaute äöü ÄÖÜ ß", "n": 1, "got": 0}]}
        try:
            await self.async_output(order)
        except ticket.PrintError as err:
            raise OrdersError("output", str(err)) from err

    # -------------------------------------------------------------- configuration
    @callback
    def save_config(self, raw: dict[str, Any]) -> None:
        """Replace the configuration. rev guards against overwriting changes of another device."""
        if raw.get("rev", 0) != self.config["rev"]:
            raise OrdersError("outdated", "Die Einstellungen wurden inzwischen auf einem anderen Gerät geändert")
        try:
            cfg = engine.CONFIG(raw)
        except vol.Invalid as err:
            raise OrdersError("invalid", f"Ungültige Einstellungen: {err}") from err
        cfg["rev"] += 1
        self.config = cfg
        self._finish_unchecked()
        self._save("config")
        self._save("orders")


def get_manager(hass: HomeAssistant) -> KitchenOrders:
    """Return the running instance."""
    if (manager := hass.data.get(DOMAIN)) is None:
        raise OrdersError("not_loaded", "Kitchen Orders ist nicht eingerichtet")
    return manager
