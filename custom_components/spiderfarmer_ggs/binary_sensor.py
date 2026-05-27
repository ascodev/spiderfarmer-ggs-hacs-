from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import GGSCoordinator, GGSData


@dataclass(frozen=True, kw_only=True)
class GGSBinarySensorDescription(BinarySensorEntityDescription):
    value_fn: Callable[[GGSData], bool | None]


BINARY_SENSORS: tuple[GGSBinarySensorDescription, ...] = (
    GGSBinarySensorDescription(
        key="fan_on",
        name="Fan",
        device_class=BinarySensorDeviceClass.RUNNING,
        icon="mdi:fan",
        value_fn=lambda d: d.fan_on,
    ),
    GGSBinarySensorDescription(
        key="light_on",
        name="Light",
        device_class=BinarySensorDeviceClass.LIGHT,
        icon="mdi:lightbulb",
        value_fn=lambda d: d.light_on,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: GGSCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        GGSBinarySensor(coordinator, entry, desc) for desc in BINARY_SENSORS
    )


class GGSBinarySensor(CoordinatorEntity[GGSCoordinator], BinarySensorEntity):
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: GGSCoordinator,
        entry: ConfigEntry,
        description: GGSBinarySensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.address}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            name=entry.title,
            manufacturer="Spider Farmer",
            model="GGS Controller",
        )

    @property
    def is_on(self) -> bool | None:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
