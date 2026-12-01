"""Validate tank overrides from the options form or a saved config entry."""

from homeassistant.const import UnitOfVolume
from homeassistant.util.unit_conversion import VolumeConverter

from .model import positive_volume


def capacity_override_liters(options):
    value = positive_volume(options.get("capacity"))
    unit = options.get("capacity_unit", UnitOfVolume.LITERS)
    if value is None or unit not in (UnitOfVolume.LITERS, UnitOfVolume.GALLONS):
        return None
    return positive_volume(VolumeConverter.convert(value, unit, UnitOfVolume.LITERS))


def threshold_percent(value):
    if type(value) in (int, float) and 0 <= value <= 100:
        return float(value)
    return None
