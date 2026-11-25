"""Unit tests for Sigenergy number entities."""

from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from dataclasses import dataclass
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
COMPONENT = REPO_ROOT / "custom_components" / "sigenergy"


class _Names(type):
    """Return the attribute name for any enum-like constant."""

    def __getattr__(cls, name: str) -> str:
        return name


class _Enum(metaclass=_Names):
    pass


@dataclass(frozen=True, kw_only=True)
class _NumberEntityDescription:
    key: str
    translation_key: str | None = None
    device_class: str | None = None
    native_unit_of_measurement: str | None = None
    native_min_value: float | None = None
    native_max_value: float | None = None
    native_step: float | None = None
    mode: str | None = None
    icon: str | None = None


def _load_number() -> types.ModuleType:
    """Import number.py against minimal stubs, then restore sys.modules."""
    package = types.ModuleType("custom_components.sigenergy")
    package.__path__ = [str(COMPONENT)]
    number = types.ModuleType("homeassistant.components.number")
    number.NumberDeviceClass = _Enum
    number.NumberEntity = object
    number.NumberEntityDescription = _NumberEntityDescription
    number.NumberMode = _Enum
    ha_const = types.ModuleType("homeassistant.const")
    ha_const.PERCENTAGE = "%"
    ha_const.UnitOfElectricCurrent = _Enum
    ha_const.UnitOfPower = _Enum
    ha_const.UnitOfTime = _Enum
    sigenergy_cloud = types.ModuleType("sigenergy_cloud")
    sigenergy_cloud.BatteryLevelSettings = object
    sigenergy_cloud.PeakShavingSlot = object
    entity = types.ModuleType("custom_components.sigenergy.entity")
    entity.SigenDCChargerSettingsEntity = type("DCEntity", (), {})
    entity.SigenSettingsEntity = type("SettingsEntity", (), {})

    stubs = {
        "custom_components": types.ModuleType("custom_components"),
        "custom_components.sigenergy": package,
        "custom_components.sigenergy.entity": entity,
        "homeassistant": types.ModuleType("homeassistant"),
        "homeassistant.components": types.ModuleType("homeassistant.components"),
        "homeassistant.components.number": number,
        "homeassistant.const": ha_const,
        "sigenergy_cloud": sigenergy_cloud,
    }
    with mock.patch.dict(sys.modules, stubs):
        for name in ("const", "number"):
            spec = importlib.util.spec_from_file_location(
                f"custom_components.sigenergy.{name}", COMPONENT / f"{name}.py"
            )
            assert spec is not None and spec.loader is not None
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
    return module


number = _load_number()


def _power_limit(limit_data: dict) -> number.SigenPowerLimitNumber:
    entity = number.SigenPowerLimitNumber.__new__(number.SigenPowerLimitNumber)
    entity.coordinator = types.SimpleNamespace(data={"export_limit": limit_data})
    entity.entity_description = number.POWER_LIMIT_NUMBERS[0]
    return entity


class PowerLimitNumberTest(unittest.TestCase):
    """Regression test for issue #36 (empty owner grid limit)."""

    def test_unset_owner_limit_is_none(self) -> None:
        self.assertIsNone(_power_limit({"maxLimitationOwner": ""}).native_value)

    def test_owner_limit_parses(self) -> None:
        entity = _power_limit({"maxLimitationOwner": "11.500"})
        self.assertEqual(entity.native_value, 11.5)

    def test_zero_owner_limit_is_zero(self) -> None:
        self.assertEqual(
            _power_limit({"maxLimitationOwner": "0.000"}).native_value, 0.0
        )


if __name__ == "__main__":
    unittest.main()
