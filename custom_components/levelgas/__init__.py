"""Native Home Assistant support for Levelgas."""

from homeassistant.const import Platform

from .const import DEFAULT_POLL_HOURS, DEFAULT_SMOOTHING_SAMPLES, DEFAULT_TIMEZONE
from .coordinator import LevelgasCoordinator

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]


async def async_setup_entry(hass, entry):
    coordinator = LevelgasCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_update_options))
    return True


async def async_update_options(hass, entry):
    coordinator = entry.runtime_data
    previous = coordinator.configured_options
    if entry.options == previous:
        return
    for key, default in (
        ("poll_hours", DEFAULT_POLL_HOURS),
        ("smoothing_samples", DEFAULT_SMOOTHING_SAMPLES),
        ("timezone", DEFAULT_TIMEZONE),
    ):
        if entry.options.get(key, default) != previous.get(key, default):
            await hass.config_entries.async_reload(entry.entry_id)
            return
    coordinator.configured_options = dict(entry.options)
    coordinator.data = coordinator.apply_tank_options(coordinator.data)
    coordinator.async_update_listeners()


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass, entry):
    from homeassistant.helpers.storage import Store

    await Store(hass, 1, f"levelgas.{entry.entry_id}.history").async_remove()
