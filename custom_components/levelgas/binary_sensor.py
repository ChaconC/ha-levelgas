"""Critical level alarm based on the most recent raw tank reading."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)

from .entity import LevelgasEntity

CRITICAL_LEVEL = BinarySensorEntityDescription(
    key="is_critical_level",
    translation_key="is_critical_level",
    device_class=BinarySensorDeviceClass.PROBLEM,
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([CriticalLevelSensor(entry.runtime_data, CRITICAL_LEVEL)])


class CriticalLevelSensor(LevelgasEntity, BinarySensorEntity):
    @property
    def is_on(self):
        return self.coordinator.data["is_critical_level"]

    @property
    def extra_state_attributes(self):
        return {"threshold_percent": self.coordinator.data["threshold_percent"]}
