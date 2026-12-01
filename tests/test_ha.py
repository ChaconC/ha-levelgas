from threading import get_ident
from unittest.mock import AsyncMock, patch
from zoneinfo import ZoneInfo, _common

import pytest
from homeassistant import config_entries
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.levelgas.api import ApiError, AuthError

TANK = {
    "tankHash": "abc",
    "tankName": "Tepepan",
    "gasLevel": 69,
    "batteryLevel": 70,
    "lastUpdateInfo": "2026-10-28 18:01:24",
    "status": 1,
    "levelHistory": [
        {"reading": v, "date": f"2026-10-{d} 18:01:24"}
        for d, v in [(24, 72), (25, 71), (26, 30), (27, 70)]
    ],
}
DATA = {
    "email": "user@example.com",
    "password": "secret",
    "tank_hash": "abc",
    "tank_name": "Tepepan",
    "session": {"userHash": "u", "token": "t"},
}


@pytest.mark.parametrize(
    ("zone", "expected_time"),
    [
        ("America/Mexico_City", "2026-10-29T00:01:24+00:00"),
        ("America/New_York", "2026-10-28T22:01:24+00:00"),
    ],
)
async def test_polling_never_loads_timezone_data_on_event_loop(hass, zone, expected_time):
    """A cold/evicted timezone cache must not make a poll read zone data on the loop."""
    entry = MockConfigEntry(
        domain="levelgas", data=DATA, unique_id="abc", options={"timezone": zone}
    )
    entry.add_to_hass(hass)
    loop_thread = get_ident()
    load_data = _common.load_data

    def checked_load_data(file):
        assert get_ident() != loop_thread, "Timezone data loaded on the event loop"
        return load_data(file)

    async def tank_with_cold_timezone_cache(*args):
        ZoneInfo.clear_cache(only_keys=[zone])
        return TANK

    ZoneInfo.clear_cache(only_keys=[zone])
    with (
        patch("zoneinfo._common.load_data", side_effect=checked_load_data),
        patch(
            "custom_components.levelgas.coordinator.LevelgasClient.tank",
            new=tank_with_cold_timezone_cache,
        ),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        registry = er.async_get(hass)
        last_reading = registry.async_get_entity_id("sensor", "levelgas", "abc_last_reading")
        smoothed = registry.async_get_entity_id("sensor", "levelgas", "abc_tank_level_smoothed")
        assert hass.states.get(last_reading).state == expected_time
        assert float(hass.states.get(smoothed).state) == 70
        assert entry.runtime_data.smoother.snapshot()["timezone"] == zone


async def test_invalid_configured_timezone_retries_setup(hass):
    entry = MockConfigEntry(
        domain="levelgas", data=DATA, unique_id="abc", options={"timezone": "Invalid/Zone"}
    )
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is config_entries.ConfigEntryState.SETUP_RETRY


@pytest.mark.parametrize("during_setup", [True, False])
async def test_rejected_credentials_create_repair_and_reauth_clears_it(hass, during_setup):
    entry = MockConfigEntry(domain="levelgas", data=DATA, unique_id="abc", title="Levelgas Tepepan")
    entry.add_to_hass(hass)
    issues = ir.async_get(hass)
    issue_id = f"config_entry_reauth_levelgas_{entry.entry_id}"
    with patch(
        "custom_components.levelgas.coordinator.LevelgasClient.tank",
        new=AsyncMock(return_value=TANK),
    ) as read:
        if during_setup:
            read.side_effect = AuthError()
            assert not await hass.config_entries.async_setup(entry.entry_id)
        else:
            assert await hass.config_entries.async_setup(entry.entry_id)
            await hass.async_block_till_done()
            read.side_effect = AuthError()
            await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()

        issue = issues.async_get_issue("homeassistant", issue_id)
        assert issue is not None
        assert issue.issue_domain == "levelgas"
        assert issue.severity == ir.IssueSeverity.ERROR
        flows = list(entry.async_get_active_flows(hass, {config_entries.SOURCE_REAUTH}))
        assert len(flows) == 1
        assert flows[0]["step_id"] == "reauth_confirm"
        if not during_setup:
            entity_id = er.async_get(hass).async_get_entity_id(
                "sensor", "levelgas", "abc_tank_level"
            )
            assert hass.states.get(entity_id).state == "unavailable"

        with patch(
            "custom_components.levelgas.config_flow.LevelgasClient.login",
            new=AsyncMock(side_effect=AuthError()),
        ):
            result = await hass.config_entries.flow.async_configure(
                flows[0]["flow_id"], {"email": DATA["email"], "password": "incorrect"}
            )
            assert result["errors"]["base"] == "invalid_auth"
            assert issues.async_get_issue("homeassistant", issue_id) is not None

        read.side_effect = None
        with (
            patch("custom_components.levelgas.config_flow.LevelgasClient.login", new=AsyncMock()),
            patch(
                "custom_components.levelgas.config_flow.LevelgasClient.tanks",
                new=AsyncMock(return_value=[{"tankHash": "abc"}]),
            ),
        ):
            result = await hass.config_entries.flow.async_configure(
                flows[0]["flow_id"], {"email": DATA["email"], "password": "corrected"}
            )
            assert result["reason"] == "reauth_successful"
            await hass.async_block_till_done()
        assert issues.async_get_issue("homeassistant", issue_id) is None
        assert entry.data["password"] == "corrected"
        assert entry.state is config_entries.ConfigEntryState.LOADED
        entity_id = er.async_get(hass).async_get_entity_id("sensor", "levelgas", "abc_tank_level")
        assert hass.states.get(entity_id).state == "69"


async def test_user_flow_creates_entry_and_rejects_duplicate(hass):
    with (
        patch("custom_components.levelgas.config_flow.LevelgasClient.login", new=AsyncMock()),
        patch(
            "custom_components.levelgas.config_flow.LevelgasClient.tanks",
            new=AsyncMock(return_value=[{"tankHash": "abc", "name": "Tepepan"}]),
        ),
        patch("custom_components.levelgas.async_setup_entry", return_value=True),
    ):
        result = await hass.config_entries.flow.async_init(
            "levelgas", context={"source": config_entries.SOURCE_USER}
        )
        assert result["step_id"] == "user"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"email": "user@example.com", "password": "secret"}
        )
        assert result["type"] == "create_entry"
        assert result["data"]["tank_hash"] == "abc"
        assert result["result"].unique_id == "abc"
        other = await hass.config_entries.flow.async_init(
            "levelgas",
            context={"source": config_entries.SOURCE_USER},
            data={"email": "user@example.com", "password": "secret"},
        )
        assert other["reason"] == "already_configured"


async def test_setup_four_sensors_updates_unavailable_and_unloads(hass):
    entry = MockConfigEntry(domain="levelgas", data=DATA, unique_id="abc")
    entry.add_to_hass(hass)
    with patch(
        "custom_components.levelgas.coordinator.LevelgasClient.tank",
        new=AsyncMock(return_value=TANK),
    ) as read:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        registry = er.async_get(hass)
        ids = {
            key: registry.async_get_entity_id("sensor", "levelgas", f"abc_{key}")
            for key in ("tank_level", "battery", "last_reading", "tank_level_smoothed")
        }
        assert all(ids.values())
        assert hass.states.get(ids["tank_level"]).state == "69"
        assert hass.states.get(ids["battery"]).state == "70"
        assert float(hass.states.get(ids["tank_level_smoothed"]).state) == 70
        assert hass.states.get(ids["last_reading"]).state == "2026-10-29T00:01:24+00:00"
        assert entry.runtime_data.update_interval.total_seconds() == 7200
        read.side_effect = ApiError("Unavailable")
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert hass.states.get(ids["tank_level"]).state == "unavailable"
        read.side_effect = None
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert hass.states.get(ids["tank_level"]).state == "69"
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_options_validate_odd_window(hass):
    entry = MockConfigEntry(domain="levelgas", data=DATA, unique_id="abc")
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == "form"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"poll_hours": 2, "smoothing_samples": 4, "timezone": "America/Mexico_City"},
    )
    assert result["errors"]["smoothing_samples"] == "invalid_window"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"poll_hours": 2, "smoothing_samples": 7, "timezone": "America/Mexico_City"},
    )
    assert result["type"] == "create_entry"


async def test_session_refresh_does_not_reload_the_integration(hass):
    entry = MockConfigEntry(domain="levelgas", data=DATA, unique_id="abc")
    entry.add_to_hass(hass)
    with patch(
        "custom_components.levelgas.coordinator.LevelgasClient.tank",
        new=AsyncMock(return_value=TANK),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        with patch.object(hass.config_entries, "async_reload", new=AsyncMock()) as reload:
            entry.runtime_data.client.session_token = {"userHash": "u", "token": "new"}
            await entry.runtime_data.async_refresh()
            await hass.async_block_till_done()
            assert entry.data["session"]["token"] == "new"
            reload.assert_not_called()


async def test_invalid_auth_flow_and_empty_account(hass):
    with patch(
        "custom_components.levelgas.config_flow.LevelgasClient.login",
        new=AsyncMock(side_effect=AuthError()),
    ):
        result = await hass.config_entries.flow.async_init(
            "levelgas",
            context={"source": config_entries.SOURCE_USER},
            data={"email": "e", "password": "p"},
        )
        assert result["errors"]["base"] == "invalid_auth"
    with (
        patch("custom_components.levelgas.config_flow.LevelgasClient.login", new=AsyncMock()),
        patch(
            "custom_components.levelgas.config_flow.LevelgasClient.tanks",
            new=AsyncMock(return_value=[]),
        ),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"email": "e", "password": "p"}
        )
        assert result["reason"] == "no_tanks"


async def test_reauth_requires_access_to_same_tank(hass):
    entry = MockConfigEntry(domain="levelgas", data=DATA, unique_id="abc")
    entry.add_to_hass(hass)
    with (
        patch("custom_components.levelgas.config_flow.LevelgasClient.login", new=AsyncMock()),
        patch(
            "custom_components.levelgas.config_flow.LevelgasClient.tanks",
            new=AsyncMock(return_value=[{"tankHash": "different"}]),
        ) as tanks,
        patch.object(hass.config_entries, "async_reload", new=AsyncMock(return_value=True)),
    ):
        result = await hass.config_entries.flow.async_init(
            "levelgas",
            context={"source": config_entries.SOURCE_REAUTH, "entry_id": entry.entry_id},
            data=DATA,
        )
        assert result["step_id"] == "reauth_confirm"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"email": "e", "password": "p"}
        )
        assert result["errors"]["base"] == "wrong_account"
        tanks.return_value = [{"tankHash": "abc"}]
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"email": "e", "password": "p"}
        )
        assert result["reason"] == "reauth_successful"


@pytest.mark.parametrize(
    "active", [None, {"tankHash": "active"}, {"tankHash": "active", "status": 1}]
)
async def test_setup_excludes_inactive_tanks(hass, active):
    tanks = [{"tankHash": "inactive", "status": 0}]
    if active:
        tanks.append(active)
    with (
        patch("custom_components.levelgas.config_flow.LevelgasClient.login", new=AsyncMock()),
        patch(
            "custom_components.levelgas.config_flow.LevelgasClient.tanks",
            new=AsyncMock(return_value=tanks),
        ),
        patch("custom_components.levelgas.async_setup_entry", return_value=True),
    ):
        result = await hass.config_entries.flow.async_init(
            "levelgas",
            context={"source": config_entries.SOURCE_USER},
            data={"email": "e", "password": "p"},
        )
        if active:
            assert result["type"] == "create_entry"
            assert result["data"]["tank_hash"] == "active"
        else:
            assert result["type"] == "abort"
            assert result["reason"] == "no_tanks"


@pytest.mark.parametrize("zone", ["America/Mexico_City/", "x" * 300])
async def test_options_recover_from_malformed_timezone(hass, zone):
    entry = MockConfigEntry(domain="levelgas", data=DATA, unique_id="abc")
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    options = {"poll_hours": 2, "smoothing_samples": 5, "timezone": zone}
    result = await hass.config_entries.options.async_configure(result["flow_id"], options)
    assert result["errors"]["timezone"] == "invalid_timezone"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**options, "timezone": "America/Mexico_City"}
    )
    assert result["type"] == "create_entry"


@pytest.fixture
def state(hass):
    def get_state(key, platform="sensor"):
        entity_id = er.async_get(hass).async_get_entity_id(platform, "levelgas", f"abc_{key}")
        assert entity_id, key
        return hass.states.get(entity_id)

    return get_state


async def save_tank_options(hass, entry, **overrides):
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    options = {"poll_hours": 2, "smoothing_samples": 5, "timezone": "America/Mexico_City"}
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"], {**options, **overrides}
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()


async def test_tank_estimates_and_local_overrides(hass, state):
    tank = {
        **TANK,
        "gasLevel": 20,
        "capacity": 300,
        "criticalLevel": 20,
        "average": {"liters": 3.2},
        "dateCriticalLevel": "2026-11-03 00:00:00",
        "dateOutOfGas": "2026-11-15 00:00:00",
    }
    entry = MockConfigEntry(domain="levelgas", data=DATA, unique_id="abc")
    entry.add_to_hass(hass)

    with patch(
        "custom_components.levelgas.coordinator.LevelgasClient.tank",
        new=AsyncMock(return_value=tank),
    ) as read:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert float(state("remaining_volume").state) == 60
        assert state("average_daily_consumption").state == "3.2"
        assert state("estimated_run_out_date").state == "2026-11-15"
        critical_date = state("estimated_critical_date")
        assert critical_date.state == "2026-11-03"
        assert critical_date.attributes["levelgas_threshold_percent"] == 20
        assert float(state("tank_level_smoothed").state) > 20
        assert state("is_critical_level", "binary_sensor").state == "on"
        assert state("is_critical_level", "binary_sensor").attributes["threshold_percent"] == 20

        await save_tank_options(hass, entry, capacity=100, capacity_unit="gal", critical_level=0)
        assert float(state("remaining_volume").state) == pytest.approx(75.7082, abs=0.001)
        assert state("is_critical_level", "binary_sensor").state == "off"
        assert state("estimated_critical_date").attributes["levelgas_threshold_percent"] == 20
        assert state("average_daily_consumption").state == "3.2"
        assert state("is_critical_level", "binary_sensor").attributes["threshold_percent"] == 0
        await save_tank_options(hass, entry)
        assert float(state("remaining_volume").state) == 60
        assert state("is_critical_level", "binary_sensor").state == "on"
        assert state("is_critical_level", "binary_sensor").attributes["threshold_percent"] == 20
        assert read.await_count == 1

        read.return_value = {**tank, "gasLevel": 21, "average": None, "dateOutOfGas": "bad"}
        await entry.runtime_data.async_refresh()
        assert state("is_critical_level", "binary_sensor").state == "off"
        assert state("average_daily_consumption").state == "unknown"
        assert state("estimated_run_out_date").state == "unknown"
        assert state("estimated_critical_date").state == "2026-11-03"

        read.return_value = {**TANK, "capacity": -1, "criticalLevel": True}
        await entry.runtime_data.async_refresh()
        assert state("remaining_volume").state == "unknown"
        assert state("is_critical_level", "binary_sensor").state == "unknown"
        assert state("tank_level").state == "69"
        await save_tank_options(hass, entry, capacity=100, critical_level=70)
        assert float(state("remaining_volume").state) == 69
        assert state("is_critical_level", "binary_sensor").state == "on"


@pytest.mark.parametrize("capacity", [0, 1e308])
async def test_invalid_capacity_in_us_gallons(hass, capacity):
    entry = MockConfigEntry(domain="levelgas", data=DATA, unique_id="abc")
    entry.add_to_hass(hass)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"],
        {
            "poll_hours": 2,
            "smoothing_samples": 5,
            "timezone": "America/Mexico_City",
            "capacity_unit": "gal",
            "capacity": capacity,
        },
    )
    assert result["type"] == "form"
    assert result["errors"]["capacity"] == "invalid_capacity"


@pytest.mark.parametrize(
    ("options", "remaining", "threshold"),
    [
        ({"capacity": None, "critical_level": 0}, 60, 0),
        ({"capacity": 100, "capacity_unit": "kg", "critical_level": "bad"}, 60, 20),
        ({"capacity": 1e308, "capacity_unit": "gal", "critical_level": True}, 60, 20),
        ({"capacity": 100, "critical_level": 101}, 20, 20),
        ({"capacity": 100, "critical_level": 19.5}, 20, 19.5),
    ],
)
async def test_persisted_overrides_use_each_valid_value(hass, state, options, remaining, threshold):
    entry = MockConfigEntry(domain="levelgas", data=DATA, unique_id="abc", options=options)
    entry.add_to_hass(hass)
    tank = {**TANK, "gasLevel": 20, "capacity": 300, "criticalLevel": 20}
    with patch("custom_components.levelgas.coordinator.LevelgasClient.tank", return_value=tank):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert float(state("remaining_volume").state) == remaining
        actual = state("is_critical_level", "binary_sensor").attributes["threshold_percent"]
        assert actual == threshold
        assert isinstance(actual, float)
        forecast = state("estimated_critical_date")
        assert forecast.state == "unknown"
        assert forecast.attributes["levelgas_threshold_percent"] == 20


async def test_override_during_failed_poll_and_combined_reload(hass, state):
    entry = MockConfigEntry(domain="levelgas", data=DATA, unique_id="abc")
    entry.add_to_hass(hass)
    with patch(
        "custom_components.levelgas.coordinator.LevelgasClient.tank",
        return_value={**TANK, "gasLevel": 0, "capacity": 300},
    ) as read:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert float(state("remaining_volume").state) == 0
        read.side_effect = ApiError("Offline")
        await entry.runtime_data.async_refresh()
        await save_tank_options(hass, entry, capacity=100, critical_level=25)
        assert state("remaining_volume").state == "unavailable"
        assert state("is_critical_level", "binary_sensor").state == "unavailable"
        assert read.await_count == 2

        read.side_effect = None
        read.return_value = {**TANK, "gasLevel": 25}
        await entry.runtime_data.async_refresh()
        assert float(state("remaining_volume").state) == 25
        assert state("is_critical_level", "binary_sensor").state == "on"

        await save_tank_options(hass, entry, poll_hours=4, capacity=200, critical_level=24)
        assert entry.runtime_data.update_interval.total_seconds() == 4 * 3600
        assert float(state("remaining_volume").state) == 50
        assert state("is_critical_level", "binary_sensor").state == "off"


async def test_options_reports_all_invalid_fields(hass):
    entry = MockConfigEntry(domain="levelgas", data=DATA, unique_id="abc")
    entry.add_to_hass(hass)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"],
        {
            "poll_hours": 2,
            "smoothing_samples": 4,
            "capacity": 0,
            "critical_level": float("nan"),
            "timezone": "Invalid/Zone",
        },
    )
    assert result["errors"] == {
        "smoothing_samples": "invalid_window",
        "capacity": "invalid_capacity",
        "critical_level": "invalid_threshold",
        "timezone": "invalid_timezone",
    }


@pytest.mark.parametrize(
    ("saved_unit", "submission", "expected_unit"),
    [("kg", {"capacity": 295}, "L"), ("kg", {}, None), ("gal", {"capacity": 80}, "gal")],
)
async def test_options_save_or_clear_capacity_with_default_unit(
    hass, saved_unit, submission, expected_unit
):
    entry = MockConfigEntry(
        domain="levelgas",
        data=DATA,
        unique_id="abc",
        options={"capacity": 295, "capacity_unit": saved_unit},
    )
    entry.add_to_hass(hass)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(flow["flow_id"], submission)
    assert result["type"] == "create_entry"
    assert entry.options.get("capacity_unit") == expected_unit
    assert entry.options.get("capacity") == submission.get("capacity")
