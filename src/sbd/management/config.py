"""Management settings and the three App YAML sections used at standby."""

from dataclasses import dataclass
from math import isfinite
from pathlib import Path

import yaml

from sbd.core.config.defaults import DEFAULT_CONFIG
from sbd.core.config.loader import _overlay_dict
from sbd.core.config.models import ButtonInputConfig, DisplayConfig, GPIOConfig
from sbd.core.config.validate import (
    ConfigValueError,
    _validate_button_gpio,
    _validate_display_driver,
    _validate_display_profile,
)


@dataclass(frozen=True)
class Settings:
    root: Path
    launcher: Path
    python: Path
    app_config: Path
    ready_seconds: float = 180
    stop_seconds: float = 120


def _mapping(value, name):
    if not isinstance(value, dict):
        raise ConfigValueError(f"{name} must be a mapping")
    return value


def load_settings(path: Path) -> Settings:
    raw = _mapping(yaml.safe_load(path.read_text()), "management")
    paths = ("root", "launcher", "python", "app_config")
    durations = ("ready_seconds", "stop_seconds")
    if not set(paths) <= raw.keys() or raw.keys() - {*paths, *durations}:
        raise ConfigValueError("management requires root, launcher, python and app_config")
    for name in paths:
        if not isinstance(raw[name], str) or not Path(raw[name]).is_absolute():
            raise ConfigValueError(f"management.{name} must be an absolute path")
        raw[name] = Path(raw[name])
    for name in raw.keys() & set(durations):
        value = raw[name]
        if type(value) not in (int, float) or not isfinite(value) or value <= 0:
            raise ConfigValueError(f"management.{name} must be positive and finite")
    return Settings(**raw)


def load_hardware(path: Path) -> tuple[DisplayConfig, GPIOConfig, ButtonInputConfig]:
    raw = yaml.safe_load(path.read_text())
    root = _mapping({} if raw is None else raw, "App YAML")
    core = _mapping(root.get("core", {}), "core")
    inputs = _mapping(root.get("input_sources", {}), "input_sources")
    base = path.resolve().parent
    display = _overlay_dict(DEFAULT_CONFIG.core.display, core.get("display", {}),
                            "root.core.display", DisplayConfig, base)
    gpio = _overlay_dict(DEFAULT_CONFIG.core.gpio, core.get("gpio", {}),
                         "root.core.gpio", GPIOConfig, base)
    button = _overlay_dict(DEFAULT_CONFIG.input_sources.button, inputs.get("button", {}),
                           "root.input_sources.button", ButtonInputConfig, base)
    _validate_display_profile(display)
    _validate_display_driver(display, verify_artifact=False)
    _validate_button_gpio(gpio, button)
    pin = gpio.pins.get(button.conversation_pin)
    if pin is None or pin.pin < 0 or pin.debounce_ms < 0:
        raise ConfigValueError("management requires a valid conversation GPIO pin")
    if button.policy.required and not button.policy.enabled:
        raise ConfigValueError("input_sources.button has a contradictory policy")
    if display.driver not in {"mock", "ssd1351"} or gpio.driver not in {"mock", "gpiod"}:
        raise ConfigValueError("management requires a display and GPIO driver")
    if display.driver == "ssd1351" and pin.pin in {
        display.dc_bcm, display.reset_bcm, 8, 10, 11,
    }:
        raise ConfigValueError("conversation GPIO conflicts with display pin")
    return display, gpio, button
