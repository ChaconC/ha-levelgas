"""Levelgas readings, tank volume and provider estimates."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfVolume

from .entity import LevelgasEntity

SENSORS = (
    SensorEntityDescription(
        key="tank_level",
        translation_key="tank_level",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:propane-tank",
    ),
    SensorEntityDescription(
        key="battery",
        translation_key="battery",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        device_class=SensorDeviceClass.BATTERY,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key="last_reading", translation_key="last_reading", device_class=SensorDeviceClass.TIMESTAMP
    ),
    SensorEntityDescription(
        key="tank_level_smoothed",
        translation_key="tank_level_smoothed",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:chart-bell-curve-cumulative",
        suggested_display_precision=1,
    ),
    SensorEntityDescription(
        key="remaining_volume",
        translation_key="remaining_volume",
        native_unit_of_measurement=UnitOfVolume.LITERS,
        device_class=SensorDeviceClass.VOLUME_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    SensorEntityDescription(
        key="average_daily_consumption",
        translation_key="average_daily_consumption",
        native_unit_of_measurement="L/day",
        icon="mdi:chart-line",
        suggested_display_precision=1,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="estimated_run_out_date",
        translation_key="estimated_run_out_date",
        device_class=SensorDeviceClass.DATE,
    ),
    SensorEntityDescription(
        key="estimated_critical_date",
        translation_key="estimated_critical_date",
        device_class=SensorDeviceClass.DATE,
    ),
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(LevelgasSensor(entry.runtime_data, description) for description in SENSORS)


class LevelgasSensor(LevelgasEntity, SensorEntity):
    @property
    def native_value(self):
        return self.coordinator.data[self.entity_description.key]

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data
        if self.entity_description.key == "tank_level_smoothed":
            return {
                "sample_count": data["smoothing_sample_count"],
                "window_start": data["smoothing_window_start"],
                "window_size": self.coordinator.smoother.count,
                "method": "median",
                "last_reading": data["last_reading"].isoformat(),
            }
        if self.entity_description.key == "estimated_critical_date":
            return {"levelgas_threshold_percent": data["levelgas_threshold_percent"]}
        return None
