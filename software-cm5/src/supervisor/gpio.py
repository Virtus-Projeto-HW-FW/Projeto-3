"""Abstração de GPIO para CM5_HEARTBEAT (GPIO4) e CM5_ARM_REQ (GPIO17)."""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any, Protocol

PIN_CM5_HEARTBEAT = 4
PIN_CM5_ARM_REQ = 17


class GpioDriver(Protocol):
    """Contrato mínimo de controle de saídas digitais do supervisor."""

    def set_output(self, pin: int, value: bool) -> None:
        """Define o nível lógico de saída de um pino BCM."""

    def close(self) -> None:
        """Libera os recursos do driver de GPIO."""


class MemoryGpio:
    """Driver GPIO em memória para testes unitários, PC e modo --mock-pty."""

    def __init__(self) -> None:
        self._pins: dict[int, bool] = {}
        self.history: list[tuple[int, bool]] = []
        self.closed = False

    def set_output(self, pin: int, value: bool) -> None:
        state = bool(value)
        self._pins[pin] = state
        self.history.append((pin, state))

    def get(self, pin: int) -> bool:
        return self._pins.get(pin, False)

    def close(self) -> None:
        self.closed = True


class GpiodGpio:
    """Driver GPIO via libgpiod v2 para Raspberry Pi CM5."""

    def __init__(self, chip_path: str | None = None) -> None:
        try:
            gpiod: Any = importlib.import_module("gpiod")
            line: Any = importlib.import_module("gpiod.line")
        except ModuleNotFoundError as exc:
            raise RuntimeError(
                "Biblioteca 'gpiod' não instalada; instale 'python3-libgpiod' ou use --gpio memory"
            ) from exc

        resolved_chip = chip_path or _find_gpio_chip()
        self._gpiod = gpiod
        self._value_cls = line.Value
        self._request = gpiod.request_lines(
            resolved_chip,
            consumer="projeto3-supervisor",
            config={
                (PIN_CM5_HEARTBEAT, PIN_CM5_ARM_REQ): gpiod.LineSettings(
                    direction=line.Direction.OUTPUT,
                    output_value=line.Value.INACTIVE,
                )
            },
        )

    def set_output(self, pin: int, value: bool) -> None:
        level = self._value_cls.ACTIVE if value else self._value_cls.INACTIVE
        self._request.set_value(pin, level)

    def close(self) -> None:
        self._request.release()


def _find_gpio_chip() -> str:
    for candidate in ("/dev/gpiochip4", "/dev/gpiochip0"):
        if Path(candidate).exists():
            return candidate
    raise RuntimeError("Nenhum /dev/gpiochip* encontrado no sistema")


def create_gpio(backend: str = "auto") -> GpioDriver:
    """Cria o driver GPIO adequado ao ambiente ('auto', 'memory' ou 'gpiod')."""
    if backend == "memory":
        return MemoryGpio()
    if backend == "gpiod":
        return GpiodGpio()
    if backend == "auto":
        try:
            return GpiodGpio()
        except RuntimeError:
            return MemoryGpio()
    raise ValueError(f"Backend GPIO inválido: {backend!r}")
