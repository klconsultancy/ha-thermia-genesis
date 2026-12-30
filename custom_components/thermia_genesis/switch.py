"""Switches: the Enable coils of the pump that a user turns on and off."""

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity

from .entity import ThermiaGenesisEntity
from .parts import SWITCHES

if TYPE_CHECKING:
    from typing import Any

    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from .coordinator import ThermiaGenesisConfigEntry
    from .descriptions import ThermiaGenesisSwitchEntityDescription

# Coordinator-based, so no updates of its own; one write at a time.
PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001
    entry: ThermiaGenesisConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a switch for each writable coil of the parts the pump has."""
    coordinator = entry.runtime_data
    async_add_entities(
        ThermiaGenesisSwitch(coordinator, part, description)
        for part, descriptions in SWITCHES.items()
        if getattr(coordinator.pump, part) is not None
        for description in descriptions
    )


class ThermiaGenesisSwitch(ThermiaGenesisEntity, SwitchEntity):
    """An Enable coil of the pump."""

    entity_description: ThermiaGenesisSwitchEntityDescription

    @property
    def is_on(self) -> bool | None:
        """Whether the pump has the coil on."""
        return self._value  # type: ignore[no-any-return]

    async def async_turn_on(self, **kwargs: Any) -> None:  # noqa: ANN401, ARG002
        """Turn the coil on."""
        await self.coordinator.async_write(self._subsystem, self._field, True)  # noqa: FBT003

    async def async_turn_off(self, **kwargs: Any) -> None:  # noqa: ANN401, ARG002
        """Turn the coil off."""
        await self.coordinator.async_write(self._subsystem, self._field, False)  # noqa: FBT003
