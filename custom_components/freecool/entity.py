"""Base entity for Freecool."""
from __future__ import annotations

from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import FreecoolCoordinator


class FreecoolEntity(CoordinatorEntity[FreecoolCoordinator]):
    """Base class grouping all Freecool entities under a single device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: FreecoolCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.entry_id)},
            name="Freecool",
            manufacturer="Freecool",
            model="Routine de rafraîchissement naturel",
            entry_type="service",
        )
