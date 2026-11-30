"""The interface between Deskflow and one type of desk.

A driver only translates: it knows the desk's Bluetooth services and how to read,
drive and stop it. When to move, and when to give up, is decided in safe_move.py,
so a driver can't skip the safety checks.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import ClassVar, Iterable

from bleak import BleakClient


class DeskError(Exception):
    """A failure that should be shown to the user."""


class DeskNotNearby(DeskError):
    """The desk isn't advertising: out of range (e.g. at the office) or busy with another device."""


@dataclass(frozen=True)
class Reading:
    height_mm: float  # height of the desktop above the floor
    speed: float      # 0 = standing still, > 0 = going up, < 0 = going down; the unit doesn't matter


@dataclass(frozen=True)
class FoundDesk:
    name: str
    address: str
    driver_id: str


class DeskDriver(ABC):
    # ----- describe the desk -----
    id: ClassVar[str]     # stored in the settings; never change it after a release
    label: ClassVar[str]  # shown to the user

    min_height_mm: ClassVar[int]
    max_height_mm: ClassVar[int]

    # Advertised services that identify the desk. A sure sign, so it wins over the name.
    service_uuids: ClassVar[frozenset[str]] = frozenset()
    # Characteristics the driver uses. Checked after connecting, before anything else.
    required_characteristics: ClassVar[tuple[str, ...]] = ()
    # Reading needs a paired connection, so macOS shows its pairing dialog on the first read.
    needs_pairing: ClassVar[bool] = False
    pairing_hint: ClassVar[str] = "Put the desk in Bluetooth pairing mode, then try again."

    # ----- limits used by safe_move -----
    tolerance_mm: ClassVar[float] = 3         # this close and standing still = arrived
    poll_interval_s: ClassVar[float] = 0.2    # drive() is repeated this often
    start_timeout_s: ClassVar[float] = 2.5    # must be moving by then
    move_timeout_s: ClassVar[float] = 30      # a full move never takes longer

    def __init__(self, client: BleakClient):
        self.client = client

    @classmethod
    def matches_name(cls, name: str) -> bool:
        """Recognise the desk by its Bluetooth name, for desks that don't always advertise their service."""
        return False

    # ----- talk to the desk -----
    async def open(self) -> None:
        """Called once after connecting, e.g. to subscribe to height notifications. Must not move the desk."""

    async def close(self) -> None:
        """Called before disconnecting on purpose."""

    @abstractmethod
    async def read(self, timeout: float | None = None) -> Reading:
        """Current height and speed. Must be fresh: raise if the desk doesn't answer, never repeat an old value."""

    async def prepare_move(self) -> None:
        """Called once before a move, e.g. to wake the desk up."""

    @abstractmethod
    async def drive(self, target_mm: float, now: Reading) -> None:
        """Keep the desk going towards the target. Repeated until the move ends.

        Use a command that the desk stops obeying when it isn't repeated, so the
        desk also stops if the connection or the computer fails.
        """

    @abstractmethod
    async def stop(self) -> None:
        """Stop right away. Sent at the end of every move, also when the desk already stands still."""


def check_supported(driver: DeskDriver) -> None:
    missing = [u for u in driver.required_characteristics
               if driver.client.services.get_characteristic(u) is None]
    if missing:
        raise DeskError("This doesn't look like a desk Deskflow can control.")


def normalise(uuids: Iterable[str]) -> set[str]:
    return {u.lower() for u in uuids}
