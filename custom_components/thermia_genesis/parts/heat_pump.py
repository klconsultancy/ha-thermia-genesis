"""The heat pump unit (chapter 4): compressor, refrigerant circuit, pumps and heaters."""

from homeassistant.components.sensor import SensorDeviceClass
from thermia_genesis.v17_1.enums import SmartGridMode

from ..descriptions import (
    BinarySensor,
    Number,
    Select,
    Sensor,
    Switch,
    adjustable,
    alarm,
    choice,
    enabled_setting,
    enumeration,
    measurement,
    operating_hours,
    percentage,
    power,
    running,
    setting,
    signal,
    temperature,
    temperature_delta,
    toggle,
)

SENSORS: tuple[Sensor, ...] = (
    # Compressor
    measurement("compressor_available_gears", precision=0),
    measurement("compressor_speed", "rpm", precision=0, enabled=True),
    percentage("compressor_speed_percent"),
    measurement("compressor_start_restriction_timer", "s", SensorDeviceClass.DURATION, precision=0),
    measurement("compressor_current_gear", precision=0, enabled=True),
    operating_hours("compressor_operating_hours", enabled=True),
    percentage("expansion_valve_opening_degree"),
    measurement("inverter_temperature", "°C", SensorDeviceClass.TEMPERATURE, precision=0),
    # Temperatures
    temperature("discharge_pipe_temperature", enabled=True),
    temperature("condenser_in_temperature", enabled=True),
    temperature("condenser_out_temperature", enabled=True),
    temperature("brine_in_temperature", enabled=True),
    temperature("brine_out_temperature", enabled=True),
    temperature("outdoor_temperature", enabled=True),
    temperature("room_temperature", enabled=True),
    # Refrigerant circuit
    temperature("liquid_line_temperature"),
    temperature("suction_gas_temperature"),
    temperature("bubble_point_high_pressure_temperature"),
    temperature("dew_point_high_pressure_temperature"),
    temperature("dew_point_low_pressure_temperature"),
    temperature_delta("superheat_temperature"),
    temperature_delta("sub_cooling_temperature"),
    measurement("low_pressure_side_pressure", "bar(g)", SensorDeviceClass.PRESSURE, precision=1),
    measurement("high_pressure_side_pressure", "bar(g)", SensorDeviceClass.PRESSURE, precision=1),
    # Pumps and heaters
    percentage("condenser_circulation_pump_speed"),
    percentage("brine_circulation_pump_speed"),
    percentage("external_additional_heater_current_demand"),
    operating_hours("external_additional_heater_operating_hours"),
    measurement("internal_immersion_heater_active_step", precision=0, enabled=True),
    # Power
    power("current_power_output", enabled=True),
    power("current_consumed_power", enabled=True),
    # Control
    measurement("cooling_season_integral_value", precision=0),
    measurement("heating_season_integral_value", precision=0),
    enumeration("smart_grid_mode", SmartGridMode),
    # Cascade
    measurement("available_secondaries", precision=0, diagnostic=True),
    measurement("total_distributed_gears", precision=0, diagnostic=True),
    measurement("maximum_requested_gear", precision=0, diagnostic=True),
    measurement("secondaries_class_d_alarm", precision=0, diagnostic=True),
    measurement("secondaries_communication_alarm", precision=0, diagnostic=True),
    measurement("secondaries_class_a_alarm", precision=0, diagnostic=True),
    measurement("secondaries_class_b_alarm", precision=0, diagnostic=True),
    # Firmware, also the device's software version
    measurement("software_version_major", precision=0, diagnostic=True),
    measurement("software_version_minor", precision=0, diagnostic=True),
    measurement("software_version_micro", precision=0, diagnostic=True),
    # Settings
    setting("minimum_allowed_gear_in_heating"),
    setting("maximum_allowed_gear_in_heating"),
    setting("gear_shift_delay_heating", "s"),
    setting("brine_in_high_alarm_limit", "°C", precision=1),
    setting("brine_in_low_alarm_limit", "°C", precision=1),
    setting("brine_out_low_alarm_limit", "°C", precision=1),
    setting("brine_max_delta_limit", "K", precision=1),
    setting("external_additional_heater_start"),
    setting("external_additional_heater_stop", precision=2),
    setting("external_heater_outdoor_temperature_limit", "°C", precision=1),
    setting("condenser_pump_lowest_allowed_speed", "%", precision=0),
    setting("brine_pump_lowest_allowed_speed", "%", precision=0),
    setting("condenser_pump_highest_allowed_speed", "%", precision=0),
    setting("brine_pump_highest_allowed_speed", "%", precision=0),
    setting("condenser_pump_standby_speed", "%", precision=0),
    setting("brine_pump_standby_speed", "%", precision=0),
    setting("bms_outdoor_temperature", "°C", precision=1),
    setting("maximum_phase_current", "A"),
    setting("compressor_current_hysteresis", "A"),
)

# Power consumption control (docs/design.md): what 124 means depends on a mode an installer
# sets, which Modbus can't read, so it is a number, not a select.
NUMBERS: tuple[Number, ...] = (
    adjustable("power_consumption_control_mode"),
    adjustable("input_power_limit", "kW"),
)

BINARY_SENSORS: tuple[BinarySensor, ...] = (
    # Settings
    enabled_setting("enable_flow_pressure_switch"),
    enabled_setting("enable_brine_out_monitoring"),
    enabled_setting("enable_brine_pump_continuous_operation"),
    enabled_setting("enable_system_circulation_pump"),
    enabled_setting("enable_additional_heater_only"),
    enabled_setting("enable_variable_speed_condenser_pump"),
    enabled_setting("enable_variable_speed_brine_pump"),
    enabled_setting("enable_brine_in_monitoring"),
    enabled_setting("enable_evaporator_freeze_protection"),
    enabled_setting("enable_continuous_condenser_pump"),
    enabled_setting("current_limiter_restricts_external_additional_heater"),
    enabled_setting("current_limiter_restricts_secondary_units"),
    # Alarms
    alarm("alarm_class_a"),
    alarm("alarm_class_b"),
    alarm("alarm_class_c"),
    alarm("alarm_class_d"),
    alarm("high_pressure_switch_alarm"),
    alarm("low_pressure_level_alarm"),
    alarm("high_discharge_pipe_temperature_alarm"),
    alarm("discharge_pipe_sensor_alarm"),
    alarm("liquid_line_sensor_alarm"),
    alarm("suction_gas_sensor_alarm"),
    alarm("flow_pressure_switch_alarm"),
    alarm("power_input_phase_detection_alarm"),
    alarm("inverter_unit_alarm"),
    alarm("compressor_low_speed_alarm"),
    alarm("low_super_heat_alarm"),
    alarm("pressure_ratio_out_of_range_alarm"),
    alarm("compressor_pressure_outside_envelope_alarm"),
    alarm("brine_temperature_out_of_range_alarm"),
    alarm("brine_in_sensor_alarm"),
    alarm("brine_out_sensor_alarm"),
    alarm("condenser_in_sensor_alarm"),
    alarm("condenser_out_sensor_alarm"),
    alarm("outdoor_sensor_alarm"),
    alarm("brine_delta_out_of_range_alarm"),
    alarm("brine_in_high_temperature_alarm"),
    alarm("brine_in_low_temperature_alarm"),
    alarm("brine_out_low_temperature_alarm"),
    alarm("sum_alarm"),
    alarm("inverter_unit_communication_alarm"),
    alarm("secondary_unit_communication_alarm"),
    alarm("other_primary_units_alarm"),
    alarm("missing_secondary_units_alarm"),
    alarm("tap_water_top_sensor_alarm"),
    alarm("external_alarm_input"),
    # Running
    running("compressor_control_signal", enabled=True),
    running("external_additional_heater_active", enabled=True),
    running("condenser_pump_on"),
    running("brine_pump_on"),
    running("external_heater_circulation_pump_control_signal"),
    running("oil_boost_in_progress"),
    # Signals
    # Chapter 3 documents it as On/Off, where the alarms read active/inactive: the pump
    # limits its operating pressure under load, which is no fault, so not an alarm.
    signal("operating_pressure_limit_indication"),
    signal("external_relay_brine_ground_water_pump"),
    signal("smart_grid_1_evu_input"),
    signal("smart_grid_2"),
    signal("external_additional_heater_control_signal"),
    signal("stopping"),
    signal("ok_to_start"),
    signal("compressor_unable_to_speed_up"),
)

SELECTS: tuple[Select, ...] = (
    choice("enabled_immersion_heater", enabled=True),
    choice("outdoor_temperature_source", enabled=True),
)

SWITCHES: tuple[Switch, ...] = (
    toggle("enable_external_additional_heater"),
    toggle("enable_outdoor_temperature_dependent_external_heater"),
)
