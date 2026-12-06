"""Tests for the rain delay number entity."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from opensprinkler.number import RainDelayNumber, _create_entities

DEVICE_TIME = 1_700_000_000


def make_controller(active=False, stop_time=0, device_time=DEVICE_TIME):
    return SimpleNamespace(
        rain_delay_active=active,
        rain_delay_stop_time=stop_time,
        device_time=device_time,
        set_rain_delay=AsyncMock(),
        programs={},
        stations={},
    )


def make_entity(controller):
    coordinator = SimpleNamespace(async_request_refresh=AsyncMock())
    entry = SimpleNamespace(unique_id="abc123")
    return RainDelayNumber(entry, "OpenSprinkler", controller, coordinator)


def test_value_is_zero_when_no_rain_delay():
    entity = make_entity(make_controller())
    assert entity.native_value == 0


def test_value_is_hours_left_rounded_up():
    controller = make_controller(active=True, stop_time=DEVICE_TIME + 5 * 3600 + 60)
    assert make_entity(controller).native_value == 6


def test_value_exact_hours():
    controller = make_controller(active=True, stop_time=DEVICE_TIME + 24 * 3600)
    assert make_entity(controller).native_value == 24


def test_value_never_negative():
    controller = make_controller(active=True, stop_time=DEVICE_TIME - 30)
    assert make_entity(controller).native_value == 0


def test_identity_and_limits():
    entity = make_entity(make_controller())
    assert entity.name == "OpenSprinkler Rain Delay"
    assert entity.unique_id == "abc123_number_rain_delay"
    assert entity.native_unit_of_measurement == "h"
    assert entity.native_min_value == 0
    assert entity.native_max_value == 32767
    assert entity.native_step == 1


@pytest.mark.asyncio
async def test_set_value_sets_rain_delay_and_refreshes():
    controller = make_controller()
    entity = make_entity(controller)
    await entity.async_set_native_value(12.0)
    controller.set_rain_delay.assert_awaited_once_with(12)
    entity._coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.asyncio
async def test_set_zero_clears_rain_delay():
    controller = make_controller(active=True, stop_time=DEVICE_TIME + 3600)
    entity = make_entity(controller)
    await entity.async_set_native_value(0)
    controller.set_rain_delay.assert_awaited_once_with(0)


def test_entity_is_created_for_controller():
    controller = make_controller()
    entry = SimpleNamespace(
        unique_id="abc123", entry_id="e1", data={"name": "OpenSprinkler"}
    )
    hass = SimpleNamespace(
        data={
            "opensprinkler": {
                "e1": {"controller": controller, "coordinator": SimpleNamespace()}
            }
        }
    )
    entities = _create_entities(hass, entry)
    assert [type(e) for e in entities] == [RainDelayNumber]
