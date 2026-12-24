"""Kitchen Orders – the kitchen orders ingredients from the cellar."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
import homeassistant.helpers.config_validation as cv
from homeassistant.helpers.typing import ConfigType

from . import websocket
from .const import CONF_TITLE, DOMAIN, PANEL_ELEMENT, PANEL_URL, URL_STATIC
from .core import KitchenOrders

PLATFORMS = [Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type KitchenOrdersConfigEntry = ConfigEntry[KitchenOrders]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register what cannot be unregistered again (once per run)."""
    websocket.async_register(hass)
    await hass.http.async_register_static_paths([
        StaticPathConfig(URL_STATIC, str(Path(__file__).parent / "frontend"), True)])
    return True


async def async_setup_entry(hass: HomeAssistant, entry: KitchenOrdersConfigEntry) -> bool:
    """Set up from a config entry."""
    manager = KitchenOrders(hass, entry)
    await manager.async_setup()
    hass.data[DOMAIN] = entry.runtime_data = manager
    title = entry.data[CONF_TITLE]
    await panel_custom.async_register_panel(
        hass, frontend_url_path=PANEL_URL, webcomponent_name=PANEL_ELEMENT, module_url=f"{URL_STATIC}/panel.js",
        sidebar_title=title, sidebar_icon="mdi:elevator", require_admin=False, config={"title": title})
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: KitchenOrdersConfigEntry) -> bool:
    """Unload a config entry."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    frontend.async_remove_panel(hass, PANEL_URL)
    await entry.runtime_data.async_unload()
    hass.data.pop(DOMAIN, None)
    return True
