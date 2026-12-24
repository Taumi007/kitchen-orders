"""WebSocket commands of the panel. Everybody may order, the settings are admin-only."""

from __future__ import annotations

from collections.abc import Callable
import functools
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN, VERSION
from .core import KitchenOrders, OrdersError, get_manager


@callback
def async_register(hass: HomeAssistant) -> None:
    for handler in (ws_subscribe, ws_order, ws_receive, ws_close, ws_reopen, ws_reprint, ws_config, ws_test):
        websocket_api.async_register_command(hass, handler)


def _command(schema: dict, admin: bool = False) -> Callable:
    """Register a command; refused changes are sent as readable errors."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
            try:
                await func(hass, connection, msg)
            except OrdersError as err:
                connection.send_error(msg["id"], err.code, str(err))
        handler = websocket_api.async_response(wrapper)
        if admin:
            handler = websocket_api.require_admin(handler)
        return websocket_api.websocket_command(schema)(handler)
    return decorator


def _payload(manager: KitchenOrders, parts: set[str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    if "config" in parts:
        out["config"] = manager.config
    if "orders" in parts:
        out["orders"] = list(manager.orders.values())
    return out


@_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
async def ws_subscribe(hass, connection, msg) -> None:
    """Send everything once, then only the changed parts."""
    manager = get_manager(hass)

    @callback
    def _changed(parts: set[str]) -> None:
        connection.send_message(websocket_api.event_message(msg["id"], _payload(manager, parts)))

    connection.subscriptions[msg["id"]] = manager.add_listener(_changed)
    connection.send_result(msg["id"])
    connection.send_message(websocket_api.event_message(
        msg["id"], {**_payload(manager, {"config", "orders"}), "version": VERSION}))


@_command({vol.Required("type"): f"{DOMAIN}/order", vol.Required("order_id"): str,
           vol.Required("lines"): [dict]})
async def ws_order(hass, connection, msg) -> None:
    connection.send_result(msg["id"], get_manager(hass).order(msg["order_id"], msg["lines"]))


@_command({vol.Required("type"): f"{DOMAIN}/receive", vol.Required("order_id"): str,
           vol.Required("line"): int, vol.Required("got"): int})
async def ws_receive(hass, connection, msg) -> None:
    get_manager(hass).receive(msg["order_id"], msg["line"], msg["got"])
    connection.send_result(msg["id"])


@_command({vol.Required("type"): f"{DOMAIN}/close", vol.Required("order_id"): str,
           vol.Optional("complete", default=False): bool, vol.Optional("reorder"): str})
async def ws_close(hass, connection, msg) -> None:
    get_manager(hass).close(msg["order_id"], msg["complete"], msg.get("reorder"))
    connection.send_result(msg["id"])


@_command({vol.Required("type"): f"{DOMAIN}/reopen", vol.Required("order_id"): str})
async def ws_reopen(hass, connection, msg) -> None:
    get_manager(hass).reopen(msg["order_id"])
    connection.send_result(msg["id"])


@_command({vol.Required("type"): f"{DOMAIN}/reprint", vol.Required("order_id"): str})
async def ws_reprint(hass, connection, msg) -> None:
    get_manager(hass).reprint(msg["order_id"])
    connection.send_result(msg["id"])


@_command({vol.Required("type"): f"{DOMAIN}/config", vol.Required("config"): dict}, admin=True)
async def ws_config(hass, connection, msg) -> None:
    get_manager(hass).save_config(msg["config"])
    connection.send_result(msg["id"])


@_command({vol.Required("type"): f"{DOMAIN}/test"}, admin=True)
async def ws_test(hass, connection, msg) -> None:
    await get_manager(hass).async_test()
    connection.send_result(msg["id"])
