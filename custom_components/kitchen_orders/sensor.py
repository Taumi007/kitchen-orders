"""Number of open orders."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_add_entities([OpenOrders(entry)])


class OpenOrders(SensorEntity):
    """Orders the kitchen is still waiting for."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "open_orders"
    _attr_icon = "mdi:elevator"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, entry) -> None:
        self._manager = entry.runtime_data
        self._attr_unique_id = f"{entry.entry_id}_open_orders"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name="Kitchen Orders",
                                            entry_type=DeviceEntryType.SERVICE)

    @property
    def native_value(self) -> int:
        return sum(not o["closed"] for o in self._manager.orders.values())

    async def async_added_to_hass(self) -> None:
        @callback
        def _changed(parts: set[str]) -> None:
            if "orders" in parts:
                self.async_write_ha_state()

        self.async_on_remove(self._manager.add_listener(_changed))
