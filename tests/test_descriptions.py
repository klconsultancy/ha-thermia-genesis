"""The entity descriptions cover the library's fields, as docs/design.md (Entities) requires."""

import asyncio
import json
from enum import IntEnum, IntFlag
from pathlib import Path

import pytest
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import EntityCategory, UnitOfPower
from modbus_connection.mock import MockModbusConnection
from thermia_genesis import SUBSYSTEMS, ThermiaGenesis
from thermia_genesis._pump import ENABLE_COILS
from thermia_genesis.subsystem import Between, Field, MemberOf, Subsystem

from custom_components.thermia_genesis import button, climate, water_heater
from custom_components.thermia_genesis.const import PARTS
from custom_components.thermia_genesis.descriptions import UNITS
from custom_components.thermia_genesis.parts import (
    BINARY_SENSORS,
    NUMBERS,
    SELECTS,
    SENSORS,
    SWITCHES,
)

# The parts whose every field has an entity; it grows with each part's pull request.
COMPLETE = [
    "cooling",
    "electric_meter",
    "energy_statistics",
    "heat",
    "heat_pump",
    "hgw",
    "mix_valve_1",
    "pool",
    "status",
    "tap_water",
]


async def _read_every_part() -> dict[str, type[Subsystem]]:
    """The library's class of each part, from a pump that has every optional part."""
    unit = MockModbusConnection().for_unit(1)
    # Every coil on, so every "Enable ..." coil is, whichever the library reads.
    for address in range(10000):
        unit.coil[address] = True
    pump = ThermiaGenesis(unit)
    await pump.async_update()
    return {name: type(value) for name, value in vars(pump).items() if isinstance(value, Subsystem)}


CLASSES = asyncio.run(_read_every_part())

STRINGS = json.loads(
    (
        Path(__file__).parent.parent / "custom_components" / "thermia_genesis" / "strings.json"
    ).read_text(encoding="utf-8")
)


def fields(part: str) -> dict[str, Field[object]]:
    """The library's fields of ``part``, by name."""
    subsystem = CLASSES[part]
    return {
        name: value
        for klass in reversed(subsystem.__mro__)
        for name, value in vars(klass).items()
        if isinstance(value, Field)
    }


def convert(field: Field[object]) -> type | None:
    return getattr(field.field, "convert", None)


def described(part: str) -> list[str]:
    """The field (or field and flag member) each description of ``part`` stands for."""
    names = [d.field or d.key for d in SENSORS.get(part, ())]
    for description in BINARY_SENSORS.get(part, ()):
        name = description.field or description.key
        member = description.member
        names.append(name if member is None else f"{name}.{member.name}")
    names.extend(d.field or d.key for d in SELECTS.get(part, ()))
    names.extend(d.field or d.key for d in NUMBERS.get(part, ()))
    names.extend(d.field or d.key for d in SWITCHES.get(part, ()))
    # A climate or a button stands for the fields it writes (docs/design.md, Entities).
    names.extend(climate.FIELDS.get(part, ()))
    names.extend(button.FIELDS.get(part, ()))
    names.extend(water_heater.FIELDS.get(part, ()))
    return names


def expected(part: str) -> list[str]:
    names: list[str] = []
    for name, field in fields(part).items():
        kind = convert(field)
        if isinstance(kind, type) and issubclass(kind, IntFlag):
            names.extend(f"{name}.{member.name}" for member in kind)
        else:
            names.append(name)
    return names


def test_parts_are_the_library_parts() -> None:
    # A part the library adds without entities here shows as a failure, not as a silent gap.
    assert set(CLASSES) == set(SUBSYSTEMS)
    assert set(PARTS) == set(SUBSYSTEMS) - {"status"}
    assert set(SENSORS) | set(BINARY_SENSORS) <= set(CLASSES)


@pytest.mark.parametrize("part", COMPLETE)
def test_every_field_of_a_complete_part_has_one_entity(part: str) -> None:
    assert sorted(described(part)) == sorted(expected(part))


@pytest.mark.parametrize("part", sorted({*SENSORS, *BINARY_SENSORS}))
def test_descriptions_stand_for_library_fields(part: str) -> None:
    assert set(described(part)) <= set(expected(part))
    assert len(described(part)) == len(set(described(part)))


@pytest.mark.parametrize("part", sorted(SENSORS))
def test_sensor_units_match_the_library(part: str) -> None:
    library = fields(part)
    for description in SENSORS[part]:
        unit = library[description.field or description.key].field.unit  # type: ignore[union-attr]
        assert unit is None or unit in UNITS, unit
        assert description.native_unit_of_measurement == UNITS.get(unit), description.key


@pytest.mark.parametrize("part", sorted(SENSORS))
def test_enum_sensors_offer_the_library_members(part: str) -> None:
    library = fields(part)
    for description in SENSORS[part]:
        kind = convert(library[description.field or description.key])
        if isinstance(kind, type) and issubclass(kind, IntEnum):
            assert description.device_class is SensorDeviceClass.ENUM, description.key
            assert description.options == [member.name.lower() for member in kind]
        else:
            assert description.device_class is not SensorDeviceClass.ENUM, description.key


@pytest.mark.parametrize("part", sorted(BINARY_SENSORS))
def test_binary_sensors_are_bits(part: str) -> None:
    library = fields(part)
    for description in BINARY_SENSORS[part]:
        field = library[description.field or description.key]
        if description.member is None:
            assert field.space in {"coil", "discrete"}, description.key
        else:
            assert isinstance(description.member, convert(field)), description.key  # type: ignore[arg-type]


def test_a_shared_translation_key_means_the_same_kind_of_sensor() -> None:
    kinds: dict[str | None, tuple[object, ...]] = {}
    for descriptions in SENSORS.values():
        for description in descriptions:
            kind = (
                description.device_class,
                description.options,
                description.native_unit_of_measurement,
            )
            assert kinds.setdefault(description.translation_key, kind) == kind, description.key


@pytest.mark.parametrize("part", sorted(SENSORS))
def test_every_enum_option_has_a_translation(part: str) -> None:
    sensors = STRINGS["entity"]["sensor"]
    for description in SENSORS[part]:
        if description.options is not None:
            states = sensors[description.translation_key]["state"]
            assert set(description.options) <= set(states), description.key


@pytest.mark.parametrize("part", sorted({*SENSORS, *BINARY_SENSORS}))
def test_every_entity_has_a_name(part: str) -> None:
    for platform, descriptions in (("sensor", SENSORS), ("binary_sensor", BINARY_SENSORS)):
        names = STRINGS["entity"][platform]
        for description in descriptions.get(part, ()):
            assert "name" in names.get(description.translation_key, {}), description.key


@pytest.mark.parametrize("part", sorted({*SENSORS, *BINARY_SENSORS}))
def test_settings_are_diagnostic(part: str) -> None:
    library = fields(part)
    for description in (*SENSORS.get(part, ()), *BINARY_SENSORS.get(part, ())):
        field = library[description.field or description.key]
        if field.space in {"coil", "holding"}:
            assert description.entity_category is EntityCategory.DIAGNOSTIC, description.key


@pytest.mark.parametrize("part", sorted(SENSORS))
def test_diagnostics_and_settings_stay_out_of_the_statistics(part: str) -> None:
    library = fields(part)
    for description in SENSORS[part]:
        field = library[description.field or description.key]
        if description.entity_category is EntityCategory.DIAGNOSTIC or field.space == "holding":
            assert description.state_class is None, description.key


def test_the_electric_meter_energy_never_goes_down_and_is_disabled() -> None:
    meter = {description.key: description for description in SENSORS["electric_meter"]}
    for key in ("kwh_total", "meter_value"):
        assert meter[key].device_class is SensorDeviceClass.ENERGY, key
        assert meter[key].state_class is SensorStateClass.TOTAL_INCREASING, key
    # The meter measures the house connection, not the heat pump (docs/design.md).
    assert not meter["kwh_total"].entity_registry_enabled_default
    assert not meter["meter_value"].entity_registry_enabled_default


def test_the_energy_statistics_stay_out_of_the_statistics_and_are_disabled() -> None:
    # They roll per month, so they can drop, and a pump without them reads 0 (docs/design.md).
    for description in SENSORS["energy_statistics"]:
        assert description.state_class is None, description.key
        assert not description.entity_registry_enabled_default, description.key
        if description.native_unit_of_measurement is not None:
            assert description.device_class is SensorDeviceClass.ENERGY, description.key
            # The pump counts whole kWh.
            assert description.suggested_display_precision == 0, description.key


@pytest.mark.parametrize("part", sorted(SENSORS))
def test_power_measurements_show_in_watt(part: str) -> None:
    # One unit for every power, so the history puts them in one graph (with P1, in W).
    for description in SENSORS[part]:
        if (
            description.device_class is SensorDeviceClass.POWER
            and description.state_class is SensorStateClass.MEASUREMENT
        ):
            shown = (
                description.suggested_unit_of_measurement or description.native_unit_of_measurement
            )
            assert shown == UnitOfPower.WATT, description.key
            assert description.suggested_display_precision == 0, description.key


@pytest.mark.parametrize("part", sorted(SELECTS))
def test_selects_are_writable_enums(part: str) -> None:
    library = fields(part)
    for description in SELECTS[part]:
        field = library[description.field or description.key]
        assert field.writable, description.key
        assert isinstance(field.validator, MemberOf), description.key


@pytest.mark.parametrize("part", sorted(SELECTS))
def test_every_select_option_has_a_translation(part: str) -> None:
    selects = STRINGS["entity"]["select"]
    library = fields(part)
    for description in SELECTS[part]:
        validator = library[description.field or description.key].validator
        assert isinstance(validator, MemberOf)
        states = selects[description.translation_key]["state"]
        assert {member.name.lower() for member in validator.enum} == set(states)


@pytest.mark.parametrize("part", sorted(NUMBERS))
def test_numbers_are_writable_ranges(part: str) -> None:
    library = fields(part)
    for description in NUMBERS[part]:
        field = library[description.field or description.key]
        assert field.writable, description.key
        assert isinstance(field.validator, Between), description.key
        unit = field.field.unit  # type: ignore[union-attr]
        assert description.native_unit_of_measurement == UNITS.get(unit), description.key


@pytest.mark.parametrize("part", sorted(SWITCHES))
def test_switches_are_writable_coils_with_a_name(part: str) -> None:
    library = fields(part)
    for description in SWITCHES[part]:
        field = library[description.field or description.key]
        assert field.space == "coil", description.key
        assert field.writable, description.key
        assert description.entity_category is EntityCategory.CONFIG, description.key
        assert "name" in STRINGS["entity"]["switch"][description.translation_key], description.key


# The Enable coils that decide whether the library finds an optional part (its PARTS); a
# private name, read here so a coil the library adds is covered too.
PRESENCE_COILS = set(ENABLE_COILS)


@pytest.mark.parametrize("part", sorted(SWITCHES))
def test_no_switch_turns_off_the_coil_that_makes_its_part_present(part: str) -> None:
    # Turned off, the part would vanish at the next setup, and its switch with it.
    library = fields(part)
    for description in SWITCHES[part]:
        address = library[description.field or description.key].field.address
        assert address not in PRESENCE_COILS, description.key


def test_the_presence_coils_stay_readable_as_binary_sensors() -> None:
    keys = {
        (part, description.key)
        for part, descriptions in BINARY_SENSORS.items()
        for description in descriptions
    }
    assert {
        ("mix_valve_1", "enable"),
        ("hgw", "enable"),
        ("cooling", "enable_active_cooling"),
        ("cooling", "enable_passive_cooling"),
        ("pool", "enable_pool"),
        ("electric_meter", "enable_current_limitation"),
    } <= keys
