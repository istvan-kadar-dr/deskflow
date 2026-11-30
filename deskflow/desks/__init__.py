"""Supported desks. To add one: write a driver (see _template.py) and list it here."""
from __future__ import annotations

from typing import Iterable

from .base import DeskDriver, DeskError, DeskNotNearby, FoundDesk, Reading, check_supported, normalise
from .linak import LinakDesk

DRIVERS: list[type[DeskDriver]] = [LinakDesk]
DEFAULT_DRIVER_ID = LinakDesk.id  # for settings saved before there was a choice


def driver_by_id(driver_id: str) -> type[DeskDriver]:
    for d in DRIVERS:
        if d.id == driver_id:
            return d
    raise DeskError(f"This version of Deskflow doesn't know this type of desk ({driver_id}).")


def identify(name: str, service_uuids: Iterable[str]) -> type[DeskDriver] | None:
    """The driver for an advertised device, or None if it isn't a known desk."""
    uuids = normalise(service_uuids)
    for d in DRIVERS:
        if uuids & normalise(d.service_uuids):
            return d
    for d in DRIVERS:
        if d.matches_name(name):
            return d
    return None


__all__ = ["DRIVERS", "DEFAULT_DRIVER_ID", "DeskDriver", "DeskError", "DeskNotNearby", "FoundDesk", "Reading",
           "check_supported", "driver_by_id", "identify"]
