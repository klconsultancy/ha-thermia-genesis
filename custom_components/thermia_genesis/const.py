"""Constants of the Thermia Genesis integration."""

from thermia_genesis import SUBSYSTEMS

DOMAIN = "thermia_genesis"

CONF_UNIT_ID = "unit_id"

DEFAULT_PORT = 502
# The Genesis controller ignores the unit id on Modbus TCP.
DEFAULT_UNIT_ID = 1

MANUFACTURER = "Thermia"
# There is no register for the model; the user renames the device.
MODEL = "Genesis"

# The pump's parts, by their attribute on ThermiaGenesis; each one present gets a device.
# Status belongs to the pump itself, so it has none. Taken from the library, so a part it
# adds gets a device.
PARTS = tuple(part for part in SUBSYSTEMS if part != "status")
