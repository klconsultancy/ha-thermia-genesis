"""The entities as Home Assistant shows them, on the reference pump."""

from datetime import timedelta
from typing import TYPE_CHECKING, Any
from unittest.mock import patch

import pytest
from homeassistant.const import CONF_HOST, CONF_PORT, STATE_UNAVAILABLE, STATE_UNKNOWN, Platform
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from modbus_connection.exceptions import IllegalDataAddressError, ServerDeviceBusyError
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed,
    snapshot_platform,
)

from custom_components.thermia_genesis.const import CONF_UNIT_ID, DOMAIN

if TYPE_CHECKING:
    from unittest.mock import MagicMock

    from freezegun.api import FrozenDateTimeFactory
    from homeassistant.core import HomeAssistant
    from modbus_connection.mock import MockModbusUnit
    from syrupy.assertion import SnapshotAssertion


@pytest.fixture
def entry(hass: HomeAssistant, unit: MagicMock) -> MockConfigEntry:
    del unit
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Thermia Genesis",
        data={CONF_HOST: "10.64.30.14", CONF_PORT: 502, CONF_UNIT_ID: 1},
        entry_id="01JTHERMIAGENESIS000000000",
    )
    entry.add_to_hass(hass)
    return entry


def state(hass: HomeAssistant, entity_id: str) -> str:
    found = hass.states.get(entity_id)
    assert found is not None, entity_id
    return found.state


async def setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
@pytest.mark.parametrize(
    "platform",
    [
        Platform.SENSOR,
        Platform.BINARY_SENSOR,
        Platform.BUTTON,
        Platform.CLIMATE,
        Platform.NUMBER,
        Platform.SELECT,
        Platform.SWITCH,
        Platform.WATER_HEATER,
    ],
)
async def test_entities(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
    platform: Platform,
) -> None:
    with patch("custom_components.thermia_genesis.PLATFORMS", [platform]):
        await setup(hass, entry)

    await snapshot_platform(hass, entity_registry, snapshot, entry.entry_id)


async def test_entities_use_no_deprecated_api(
    hass: HomeAssistant, entry: MockConfigEntry, caplog: pytest.LogCaptureFixture
) -> None:
    await setup(hass, entry)

    deprecated = [
        record.getMessage()
        for record in caplog.records
        if record.name.startswith("custom_components.thermia_genesis")
        and "deprecated" in record.getMessage()
    ]
    assert deprecated == []


async def test_enabled_by_default(
    hass: HomeAssistant, entry: MockConfigEntry, entity_registry: er.EntityRegistry
) -> None:
    await setup(hass, entry)

    enabled = sorted(
        entity.entity_id
        for entity in er.async_entries_for_config_entry(entity_registry, entry.entry_id)
        if not entity.disabled
    )
    assert enabled == [
        "binary_sensor.heat_pump_unit_compressor",
        "binary_sensor.heat_pump_unit_external_additional_heater",
        "binary_sensor.thermia_genesis_alarm",
        "binary_sensor.thermia_genesis_running_demand_anti_legionella",
        "binary_sensor.thermia_genesis_running_demand_heating",
        "binary_sensor.thermia_genesis_running_demand_hot_water",
        "button.thermia_genesis_reset_alarms",
        "climate.thermia_genesis",
        "number.hot_water_reheat_below",
        "select.heat_pump_unit_enabled_immersion_heater",
        "select.heat_pump_unit_outdoor_temperature_source",
        "select.thermia_genesis_operational_mode",
        "sensor.heat_pump_unit_brine_in_temperature",
        "sensor.heat_pump_unit_brine_out_temperature",
        "sensor.heat_pump_unit_compressor_gear",
        "sensor.heat_pump_unit_compressor_operating_hours",
        "sensor.heat_pump_unit_compressor_speed",
        "sensor.heat_pump_unit_condenser_in_temperature",
        "sensor.heat_pump_unit_condenser_out_temperature",
        "sensor.heat_pump_unit_discharge_pipe_temperature",
        "sensor.heat_pump_unit_heat_output",
        "sensor.heat_pump_unit_immersion_heater_step",
        "sensor.heat_pump_unit_outdoor_temperature",
        "sensor.heat_pump_unit_power_consumption",
        "sensor.heat_pump_unit_room_temperature",
        "sensor.thermia_genesis_running_demand_1",
        "switch.cooling_active_cooling_enabled",
        "switch.cooling_passive_cooling_enabled",
        "water_heater.hot_water",
    ]


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_a_failing_register_space_makes_only_its_entities_unavailable(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    pump_unit: MockModbusUnit,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup(hass, entry)
    pump_unit.fail_read(0, ServerDeviceBusyError(), register_type="holding")

    freezer.tick(timedelta(seconds=31))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert state(hass, "select.thermia_genesis_operational_mode") == STATE_UNAVAILABLE
    assert state(hass, "sensor.thermia_genesis_running_demand_1") == "no_demand"


async def test_an_unknown_enum_value_reads_as_unknown(
    hass: HomeAssistant, entry: MockConfigEntry, pump_unit: MockModbusUnit
) -> None:
    pump_unit.input[1] = 0  # no Demand

    await setup(hass, entry)

    assert state(hass, "sensor.thermia_genesis_running_demand_1") == STATE_UNKNOWN


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_a_refused_field_reads_as_unknown(
    hass: HomeAssistant, entry: MockConfigEntry, pump_unit: MockModbusUnit
) -> None:
    pump_unit.fail_read(2, IllegalDataAddressError(), register_type="input")

    await setup(hass, entry)

    assert state(hass, "binary_sensor.thermia_genesis_running_demand_no_demand") == STATE_UNKNOWN


# The registers of each optional part the reference pump lacks: its Enable coil and values.
OPTIONAL_PARTS: dict[str, dict[str, dict[int, int | bool]]] = {
    "mix_valve_1": {
        "coil": {11: True},
        "input": {40: 3150, 43: 4200, 147: 3200},
        "holding": {
            298: 2,  # auto
            **dict(enumerate((2000, 4500, 4100, 3800, 3500, 3200, 2900, 2600, 2300), 107)),
            302: 1800,
            303: 2200,
        },
    },
    "hgw": {
        "coil": {6: True},
        "discrete": {223: True},
        "input": {45: 5520},
    },
    "electric_meter": {
        "coil": {26: True},
        "input": {
            **dict(zip(range(69, 72), (512, 230, 1), strict=True)),
            **dict(zip(range(72, 75), (23010, 22980, 23120), strict=True)),
            **dict(zip(range(75, 78), (3990, 3985, 4002), strict=True)),
            78: 1180,
            79: 530,
            80: 65436,  # -100 W: the house exports on L3
            81: 1234,
            # 123456.7 kWh, least significant word first
            83: 1234567 & 0xFFFF,
            84: 1234567 >> 16,
        },
    },
    "pool": {
        "coil": {28: True},
        "discrete": {235: True},
        "input": {119: 2850, 120: 2610, 142: 2},
        "holding": {58: 2600, 299: 270, 300: 10, 62: 600, 85: 1, 86: 5},
    },
}


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
@pytest.mark.parametrize("part", list(OPTIONAL_PARTS))
async def test_an_optional_part_gets_its_entities(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    device_registry: dr.DeviceRegistry,
    pump_unit: MockModbusUnit,
    snapshot: SnapshotAssertion,
    part: str,
) -> None:
    stores: dict[str, dict[int, Any]] = {
        "coil": pump_unit.coil,
        "discrete": pump_unit.discrete,
        "input": pump_unit.input,
        "holding": pump_unit.holding,
    }
    for space, registers in OPTIONAL_PARTS[part].items():
        stores[space].update(registers)

    await setup(hass, entry)

    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, f"{entry.entry_id}_{part}"), entry.entry_id
    )
    assert device is not None
    entities = er.async_entries_for_device(entity_registry, device.id)
    assert {entity.entity_id: state(hass, entity.entity_id) for entity in entities} == snapshot


async def test_an_older_entry_enables_the_demands_the_integration_had_disabled(
    hass: HomeAssistant, unit: MagicMock, entity_registry: er.EntityRegistry
) -> None:
    del unit
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Thermia Genesis",
        data={CONF_HOST: "192.0.2.10", CONF_PORT: 502, CONF_UNIT_ID: 1},
        minor_version=2,
    )
    entry.add_to_hass(hass)

    def demand(member: str, disabled_by: er.RegistryEntryDisabler) -> str:
        return entity_registry.async_get_or_create(
            "binary_sensor",
            DOMAIN,
            f"{entry.entry_id}_status_running_demands_{member}",
            config_entry=entry,
            disabled_by=disabled_by,
        ).entity_id

    by_integration = demand("hot_water", er.RegistryEntryDisabler.INTEGRATION)
    by_user = demand("heat", er.RegistryEntryDisabler.USER)
    other = demand("defrost", er.RegistryEntryDisabler.INTEGRATION)

    await setup(hass, entry)

    assert entity_registry.async_get(by_integration).disabled_by is None  # type: ignore[union-attr]
    # The user's choice stays, and so do the members that stay disabled.
    assert entity_registry.async_get(by_user).disabled_by is er.RegistryEntryDisabler.USER  # type: ignore[union-attr]
    assert entity_registry.async_get(other).disabled_by is er.RegistryEntryDisabler.INTEGRATION  # type: ignore[union-attr]
