"""Common identity and availability for Levelgas tank entities."""

from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


class LevelgasEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, description):
        super().__init__(coordinator)
        self.entity_description = description
        tank_hash = coordinator.entry.data["tank_hash"]
        self._attr_unique_id = f"{tank_hash}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, tank_hash)},
            name=f"Levelgas {coordinator.data['tank_name']}",
            manufacturer="Levelgas",
            model="Tank monitor",
        )

    @property
    def available(self):
        return super().available and self.coordinator.data[self.entity_description.key] is not None
