# Thermia Genesis for Home Assistant

A Home Assistant integration for Thermia ground source heat pumps on the Genesis controller
platform (Calibra, Atlas, Diplomat, Mega), read over Modbus TCP. It is built on the
[`thermia-genesis`](https://github.com/klconsultancy/python-thermia-genesis) library and
Home Assistant's own Modbus connection.

> **Status:** the integration reads the pump and writes the settings the library declares
> writable: the comfort wheel and heating on or off (climate), hot water (water heater and
> **Reheat below**), the operational mode, **Reset alarms** and, disabled by default, the
> power consumption control. Every write is yours to trigger; the integration never writes
> on its own. More settings follow as the library makes them writable.

## Requirements

- Home Assistant 2026.12.2 or later
- A heat pump with Genesis firmware 17.1 or 18.0 and Modbus TCP enabled

## Installation

The integration installs through [HACS](https://hacs.xyz/) as a custom repository:

1. In HACS, open the menu (⋮) → **Custom repositories**.
2. Add `https://github.com/klconsultancy/ha-thermia-genesis` with the type **Integration**.
3. Search for **Thermia Genesis**, download it and restart Home Assistant.

## Configuration

1. Go to **Settings → Devices & services → Add integration** and pick **Thermia Genesis**.
2. Enter the heat pump's IP address or host name, and the Modbus TCP port (usually 502).

The integration reads the firmware to check the connection. It connects through Home
Assistant's own Modbus integration, so it shares one connection with Home Assistant's
`modbus` integration, or with another integration built on it, that talks to the same
address. If that one uses other connection settings for the address, setup stops with an
error saying the address is in use. To change the address later, use **Reconfigure** on the
entry: its entities and their history are kept.

## What you get

- A **Thermia Genesis** device with the pump's status (operational mode, running demand)
  and an **Alarm** binary sensor that is on while any alarm input is on, which is the one
  to notify on.
- One device per part the pump has (heat pump unit, heating, mix valve 1, hot water, hot gas
  heat recovery, cooling, pool, electric meter, energy statistics). An optional part the
  pump doesn't have (mix valve 1, hot gas heat recovery, pool, electric meter) gets no
  device.
- An entity for every value the library reads. A curated set is enabled, mainly the
  temperatures, the compressor, the heaters and the operational mode. The rest (settings,
  individual alarms, the refrigerant circuit, the energy statistics) is disabled; enable
  what you need.
- A climate on the main device: the room temperature, the comfort wheel as the target,
  and heating on or off. Cooling is to join it as HVAC modes later.
- A **Hot water** water heater: the temperature at the top of the tank (what the tap
  gives), the stop temperature as the target, and hot water on or off. **Reheat below**
  is a number next to it: the pump heats the water again once it drops below it. It must
  stay below the stop: to raise both, set the stop first; to lower both, reheat-below
  first.
- A **Reset alarms** button on the main device.
- The **Operational mode** (off, standby, on auto) as a select on the main device.
- Settings of the heat pump unit as selects, disabled by default: the **enabled immersion
  heater** (disabled or internal) and the **outdoor temperature source** (PT1000 sensor or
  BMS). Their writes haven't been tried on a pump; with the BMS source the outdoor
  temperature reads 200 °C until a BMS writes it.
- Switches (disabled by default) for the Enable settings of the heat pump unit and its
  parts: the external additional heater and its outdoor-temperature dependence, the fixed
  system supply set point, the outdoor-temperature dependence and brine pump of mix
  valve 1's cooling, and the pool's external additional heater. Switch only what your
  installation has; the pump doesn't check it against its installation. The Enable
  settings that make a part present (mix valve 1, cooling, pool, electric meter) stay
  read-only: turned off, the part would disappear from Home Assistant, and with it the
  switch to turn it on again.
- **Power consumption control** (disabled by default): the control mode (0–3) and the
  input power limit (kW) of the heat pump unit, for an automation that limits the pump's
  power. **Read this before you enable them.** What the mode values mean depends on the
  controller's power consumption control mode, which an installer sets and which can't be
  read over Modbus:
  - SG-Ready: 0 Normal, 1 Load-Up, 2 EVU (blocks the compressor), 3 Boost;
  - PL/LU: 0 Normal, 1 and 3 Power Limit (the input power limit applies), 2 Load-Up.

  So 0 undoes either, but 1 caps power in one mode and asks for more heat in the other.
  On a pump without a configured mode the values probably do nothing. The **Smart grid
  mode** sensor (disabled by default) shows the active SG-Ready mode, and `power_limit`
  while a PL/LU limit applies.

  Measured on a Calibra 7 (firmware 18.0.1) in PL/LU mode
  ([issue 45](https://github.com/klconsultancy/ha-thermia-genesis/issues/45)); other pumps
  may differ:
  - **Write the limit first, then the mode.** The limit reads 0.0 kW out of the box, so
    setting the mode to 1 before a sensible limit caps the pump at 0 kW. Write the input
    power limit, then the control mode.
  - **Both are volatile.** A power cycle of the controller resets the mode to 0 and the
    limit to 0.0 kW, so the pump is back to normal and nothing is worn out by writing
    often. A consumer must write both again after a restart; the Smart grid mode falling
    back from `power_limit` to normal shows it.
  - **Keep the limit above the compressor's lowest gear.** It draws about 0.4 kW on space
    heating and about 0.9 kW on hot water. Below that the compressor stops instead of
    modulating down. It then cannot restart for 5 to 11 minutes (the compressor start
    restriction timer, in seconds), and in that time the 4 kW immersion heater can take
    over a hot water demand, even when no limit is active. A limit that stops the
    compressor can therefore cost more power than it saves. Above the lowest gear the
    compressor settles under the limit within about 30 seconds, though it can overshoot
    for a poll while it starts up.
  - **Lifting a limit may stop a running compressor.** Seen once when the mode went from 1
    to 0, cause unknown. Prefer raising the limit over setting the mode to 0 while the
    compressor runs.
  - Not tested yet: whether an active limit keeps the immersion heater out, how long a
    limit lasts when nothing writes it (it held for at least 18 minutes), Load-Up, and the
    SG-Ready EVU block (its maximum duration, and whether the pump restarts by itself).
- The other settings show as diagnostic sensors until they can be written.
- Entity names in English and Dutch.

The pump is read every 30 seconds. When a register space fails to read, only its entities
become unavailable, and the integration keeps polling without reloading.

## Reporting a problem

Download the diagnostics of the entry (**Settings → Devices & services → Thermia Genesis →
⋮ → Download diagnostics**) and attach them to an issue. They hold every register the pump has, raw and decoded, with the host and the entry's
title redacted: the same JSON as `thermia-genesis dump`. A wrong or missing value, or an
unsupported firmware, belongs in the
[library's issues](https://github.com/klconsultancy/python-thermia-genesis/issues). Report
security issues privately as described in [SECURITY.md](SECURITY.md).

## The older `thermiagenesis` integration

The community `thermiagenesis` integration uses another domain, so both can be installed side
by side while you switch over. Each opens its own connection to the pump, though, and two
Modbus clients at once have not been tested against the pump: disable the old integration
once the new one runs. Entities are not migrated.

## Disclaimer

Not affiliated with Thermia AB. Controlling a heat pump remotely is at your own risk.

## License

[MIT](LICENSE)
