"""Switches: the Enable coils a user turns on and off."""

from datetime import timedelta
from typing import TYPE_CHECKING

import pytest
from homeassistant.components.switch.const import DOMAIN as SWITCH_DOMAIN
from homeassistant.const import (
    ATTR_ENTITY_ID,
    CONF_HOST,
    CONF_PORT,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_ON,
    STATE_UNAVAILABLE,
    EntityCategory,
)
from homeassistant.exceptions import HomeAssistantError
from modbus_connection.exceptions import ServerDeviceBusyError, ServerDeviceFailureError
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.thermia_genesis.const import CONF_UNIT_ID, DOMAIN

if TYPE_CHECKING:
    from freezegun.api import FrozenDateTimeFactory
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers import entity_registry as er
    from modbus_connection.mock import MockModbusUnit

# Part, field and coil address of every switch.
SWITCHES = [
    ("heat_pump", "enable_external_additional_heater", 5),
    ("heat_pump", "enable_outdoor_temperature_dependent_external_heater", 39),
    ("heat", "enable_fixed_system_supply_set_point", 41),
    ("mix_valve_1", "enable_outdoor_temperature_dependent_cooling", 37),
    ("mix_valve_1", "enable_internal_brine_pump_when_cooling", 38),
    ("pool", "enable_external_additional_heater", 31),
]
# The coil that tells the pump has an optional part.
PRESENT = {"mix_valve_1": 11, "pool": 28}
IDS = [f"{part}-{field}" for part, field, _ in SWITCHES]


@pytest.fixture
def entry(hass: HomeAssistant, unit: object) -> MockConfigEntry:
    del unit
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Thermia Genesis",
        data={CONF_HOST: "192.0.2.10", CONF_PORT: 502, CONF_UNIT_ID: 1},
    )
    entry.add_to_hass(hass)
    return entry


async def setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def entity_id_of(
    entity_registry: er.EntityRegistry, entry: MockConfigEntry, part: str, field: str
) -> str:
    found = entity_registry.async_get_entity_id(
        "switch", DOMAIN, f"{entry.entry_id}_{part}_{field}"
    )
    assert found is not None
    return found


async def call(hass: HomeAssistant, service: str, entity_id: str) -> None:
    await hass.services.async_call(
        SWITCH_DOMAIN, service, {ATTR_ENTITY_ID: entity_id}, blocking=True
    )


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
@pytest.mark.parametrize(("part", "field", "address"), SWITCHES, ids=IDS)
async def test_turns_a_coil_on_and_off(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    pump_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
    part: str,
    field: str,
    address: int,
) -> None:
    pump_unit.coil[address] = True
    pump_unit.coil[PRESENT.get(part, address)] = True
    await setup(hass, entry)
    entity_id = entity_id_of(entity_registry, entry, part, field)
    assert hass.states.get(entity_id).state == STATE_ON  # type: ignore[union-attr]

    await call(hass, SERVICE_TURN_OFF, entity_id)
    assert pump_unit.coil[address] is False

    await call(hass, SERVICE_TURN_ON, entity_id)
    assert pump_unit.coil[address] is True


@pytest.mark.parametrize(("part", "field", "address"), SWITCHES, ids=IDS)
async def test_is_a_disabled_setting(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    pump_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
    part: str,
    field: str,
    address: int,
) -> None:
    pump_unit.coil[address] = True
    pump_unit.coil[PRESENT.get(part, address)] = True
    await setup(hass, entry)

    entity = entity_registry.async_get(entity_id_of(entity_registry, entry, part, field))
    assert entity is not None
    assert entity.entity_category is EntityCategory.CONFIG
    assert entity.translation_key == field
    # Installer settings: disabled until a user asks for them.
    assert entity.disabled


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_reports_a_pump_that_fails_the_write(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    pump_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    pump_unit.coil[5] = True
    await setup(hass, entry)
    pump_unit.fail_write(5, ServerDeviceFailureError(5), register_type="coil")

    with pytest.raises(HomeAssistantError) as raised:
        await call(
            hass,
            SERVICE_TURN_OFF,
            entity_id_of(entity_registry, entry, "heat_pump", "enable_external_additional_heater"),
        )

    assert raised.value.translation_key == "write_failed"


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_is_unavailable_while_the_coils_fail(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    pump_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
    freezer: FrozenDateTimeFactory,
) -> None:
    pump_unit.coil[5] = True
    await setup(hass, entry)
    pump_unit.fail_read(5, ServerDeviceBusyError(), register_type="coil")

    freezer.tick(timedelta(seconds=31))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    entity_id = entity_id_of(
        entity_registry, entry, "heat_pump", "enable_external_additional_heater"
    )
    assert hass.states.get(entity_id).state == STATE_UNAVAILABLE  # type: ignore[union-attr]


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_a_switch_never_removes_its_part(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    pump_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    # The pool is present while its Enable coil (28) is on; the switch beside it (31) is not it.
    pump_unit.coil[28] = True
    pump_unit.coil[31] = True
    await setup(hass, entry)
    entity_id = entity_id_of(entity_registry, entry, "pool", "enable_external_additional_heater")

    await call(hass, SERVICE_TURN_OFF, entity_id)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert pump_unit.coil[31] is False
    assert hass.states.get(entity_id) is not None
    assert hass.states.get(entity_id).state != STATE_UNAVAILABLE  # type: ignore[union-attr]


async def test_an_entry_from_before_the_switches_drops_the_binary_sensors_they_replace(
    hass: HomeAssistant, unit: object, entity_registry: er.EntityRegistry
) -> None:
    del unit
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Thermia Genesis",
        data={CONF_HOST: "192.0.2.10", CONF_PORT: 502, CONF_UNIT_ID: 1},
        minor_version=3,
    )
    entry.add_to_hass(hass)
    unique_ids = [f"{entry.entry_id}_{part}_{field}" for part, field, _ in SWITCHES]
    for unique_id in unique_ids:
        entity_registry.async_get_or_create("binary_sensor", DOMAIN, unique_id, config_entry=entry)
    other = entity_registry.async_get_or_create(
        "binary_sensor",
        DOMAIN,
        f"{entry.entry_id}_pool_enable_pool",
        config_entry=entry,
    )

    await setup(hass, entry)

    for unique_id in unique_ids:
        assert entity_registry.async_get_entity_id("binary_sensor", DOMAIN, unique_id) is None
    assert entity_registry.async_get(other.entity_id) is not None
