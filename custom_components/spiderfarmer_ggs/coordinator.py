from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass

from bleak import BleakClient

from homeassistant.components.bluetooth import async_ble_device_from_address
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import DOMAIN, NOTIFY_CHAR

_LOGGER = logging.getLogger(__name__)

RECONNECT_DELAY = 10


@dataclass
class GGSData:
    temperature: float | None = None
    humidity: float | None = None
    vpd: float | None = None
    fan_on: bool | None = None
    fan_level: int | None = None
    light_on: bool | None = None
    light_level: int | None = None


class GGSCoordinator(DataUpdateCoordinator[GGSData]):
    def __init__(self, hass: HomeAssistant, address: str) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=None)
        self.address = address
        self._buf = ""
        self._client: BleakClient | None = None
        self._task: asyncio.Task | None = None

    async def _async_update_data(self) -> GGSData:
        return self.data or GGSData()

    def _parse(self, data: bytes) -> list[dict]:
        self._buf += data.decode("utf-8", errors="ignore")
        results = []
        while True:
            start = self._buf.find("{")
            if start == -1:
                self._buf = ""
                break
            self._buf = self._buf[start:]
            depth, end = 0, -1
            for i, ch in enumerate(self._buf):
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
            if end == -1:
                break
            try:
                results.append(json.loads(self._buf[:end]))
            except json.JSONDecodeError:
                pass
            self._buf = self._buf[end:]
        return results

    def _handle_notify(self, _sender: int, data: bytearray) -> None:
        for payload in self._parse(bytes(data)):
            if payload.get("code") != 200:
                continue
            d = payload.get("data", {})
            current = GGSData(
                temperature=self.data.temperature if self.data else None,
                humidity=self.data.humidity if self.data else None,
                vpd=self.data.vpd if self.data else None,
                fan_on=self.data.fan_on if self.data else None,
                fan_level=self.data.fan_level if self.data else None,
                light_on=self.data.light_on if self.data else None,
                light_level=self.data.light_level if self.data else None,
            )

            s = d.get("sensor", {})
            if "temp" in s:
                current.temperature = round(s["temp"], 1)
            if "humi" in s:
                current.humidity = round(s["humi"], 1)
            if "vpd" in s:
                current.vpd = round(s["vpd"], 2)

            f = d.get("fan", {})
            if "level" in f:
                current.fan_level = f["level"]
            if "on" in f:
                current.fan_on = bool(f["on"])

            li = d.get("light", {})
            if "level" in li:
                current.light_level = li["level"]
                if "on" not in li:
                    current.light_on = li["level"] > 0
            if "on" in li:
                current.light_on = bool(li["on"])

            self.async_set_updated_data(current)

    async def _connect_loop(self) -> None:
        while True:
            try:
                device = async_ble_device_from_address(
                    self.hass, self.address, connectable=True
                )
                if device is None:
                    _LOGGER.debug("GGS not found, retrying in %ds", RECONNECT_DELAY)
                    await asyncio.sleep(RECONNECT_DELAY)
                    continue

                async with BleakClient(device) as client:
                    self._client = client
                    _LOGGER.info("Connected to GGS controller %s", self.address)
                    await client.start_notify(NOTIFY_CHAR, self._handle_notify)
                    while client.is_connected:
                        await asyncio.sleep(1)
                    _LOGGER.warning("GGS controller disconnected")

            except Exception as err:
                _LOGGER.error("GGS BLE error: %s", err)

            self._client = None
            await asyncio.sleep(RECONNECT_DELAY)

    async def async_start(self) -> None:
        self._task = self.hass.async_create_background_task(
            self._connect_loop(), "spiderfarmer_ggs_ble"
        )

    async def async_stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        if self._client and self._client.is_connected:
            await self._client.disconnect()
