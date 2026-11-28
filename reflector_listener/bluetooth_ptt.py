"""Opt-in BLE PTT using the observed FFE0/FFE1 notification profile."""

import asyncio
from dataclasses import dataclass
from importlib.util import find_spec
import sys
import threading


PTT_SERVICE = "0000ffe0-0000-1000-8000-00805f9b34fb"
PTT_CHARACTERISTIC = "0000ffe1-0000-1000-8000-00805f9b34fb"
INSTALL_BLEAK = ("This executable was built without Bluetooth support. Use a build packaged with Bleak."
                 if getattr(sys, "frozen", False) else
                 "Install Bluetooth support with python -m pip install -r requirements-bluetooth.txt (using the app's Python).")


@dataclass(frozen=True)
class PttDevice:
    address: str
    name: str


async def discover_ptt_devices() -> list[PttDevice]:
    """List peripherals advertising the supported service for explicit selection."""
    if find_spec("bleak") is None:
        raise OSError(INSTALL_BLEAK)
    from bleak import BleakScanner

    advertisements = await BleakScanner.discover(timeout=5, return_adv=True, service_uuids=[PTT_SERVICE])
    devices = [PttDevice(device.address, ad.local_name or device.name or "Unnamed BLE device")
               for device, ad in advertisements.values()
               if PTT_SERVICE in {uuid.lower() for uuid in ad.service_uuids}]
    return sorted(devices, key=lambda device: (device.name.casefold(), device.address))


class BleButtonState:
    """Translate exact wire states into one unique token per physical hold."""

    def __init__(self):
        self.hold = None
        self._needs_release = False

    def notify(self, payload: bytes | bytearray) -> None:
        if payload == b"\x00":
            self.hold = None
            self._needs_release = False
        elif payload == b"\x01" and self.hold is None and not self._needs_release:
            self.hold = object()

    def disconnected(self) -> None:
        if self.hold is not None:
            self._needs_release = True
        self.hold = None


class BluetoothPtt:
    """Listen and reconnect on an asyncio worker while the UI polls the hold state."""

    def __init__(self, address: str):
        if find_spec("bleak") is None:
            raise OSError(INSTALL_BLEAK)
        self.address = address
        self.status = "Looking for the selected Bluetooth device…"
        self._button = BleButtonState()
        self._stop = threading.Event()
        self._loop = self._task = None
        threading.Thread(target=self._run, name="bluetooth-ptt", daemon=True).start()

    @property
    def hold(self):
        return None if self._stop.is_set() else self._button.hold

    def close(self) -> None:
        self._stop.set()
        if self._task is not None:
            try:
                self._loop.call_soon_threadsafe(self._task.cancel)
            except RuntimeError:
                pass  # The worker already closed its event loop.

    def _run(self) -> None:
        try:
            asyncio.run(self._listen())
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            self.status = f"Bluetooth PTT unavailable · {exc}"
        finally:
            self._button.disconnected()

    async def _listen(self) -> None:
        from bleak import BleakClient, BleakScanner

        self._loop = asyncio.get_running_loop()
        self._task = asyncio.current_task()
        while not self._stop.is_set():
            try:
                device = await BleakScanner.find_device_by_address(
                    self.address, timeout=5, service_uuids=[PTT_SERVICE])
                if device is None:
                    self.status = "Bluetooth device out of range · retrying…"
                else:
                    await self._monitor_device(BleakClient, device)
            except Exception as exc:
                self.status = f"Bluetooth PTT · {exc} · retrying…"
            await asyncio.sleep(3)

    async def _monitor_device(self, client_type, device) -> None:
        disconnected = asyncio.Event()

        def link_lost(_client):
            if not disconnected.is_set():
                self._button.disconnected()
                disconnected.set()

        def notify(_characteristic, data):
            if not self._stop.is_set() and not disconnected.is_set():
                self._button.notify(data)

        try:
            self.status = "Connecting Bluetooth PTT…"
            async with client_type(device, disconnected_callback=link_lost,
                                   services=[PTT_SERVICE], timeout=10) as client:
                service = client.services.get_service(PTT_SERVICE)
                characteristic = service.get_characteristic(PTT_CHARACTERISTIC) if service is not None else None
                if characteristic is None or "notify" not in characteristic.properties:
                    raise OSError("The selected device does not expose FFE1 notifications")
                await asyncio.wait_for(client.start_notify(characteristic, notify), timeout=10)
                self.status = "Bluetooth PTT connected"
                await disconnected.wait()
                self.status = "Bluetooth PTT disconnected · reconnecting…"
        finally:
            link_lost(None)
