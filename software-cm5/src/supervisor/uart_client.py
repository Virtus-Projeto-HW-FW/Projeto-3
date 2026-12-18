"""Cliente UART síncrono com CRC-16, retentativas e reconexão automática."""

from __future__ import annotations

import sys
import threading
import time
from collections import deque
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import serial

try:
    import protocol_defs
except ModuleNotFoundError:  # pragma: no cover
    _common_dir = Path(__file__).resolve().parents[3] / "common"
    if str(_common_dir) not in sys.path:
        sys.path.insert(0, str(_common_dir))
    import protocol_defs

from supervisor.protocol import (
    FrameStreamParser,
    ProtocolFrame,
    RegisterValue,
    build_exec_cmd,
    build_read_reg,
    build_write_reg,
    decode_register_value,
)


class UartClientError(RuntimeError):
    """Erro base de comunicação UART com o RP2040."""


class UartTimeoutError(UartClientError):
    """Tempo limite excedido aguardando resposta do RP2040."""


class UartNackError(UartClientError):
    """RP2040 respondeu com quadro ERROR_NACK."""

    def __init__(self, frame: ProtocolFrame) -> None:
        code = frame.payload[0] if frame.payload else None
        super().__init__(
            f"RP2040 retornou ERROR_NACK para 0x{frame.reg_or_cmd:02X} (code={code})"
        )
        self.frame = frame
        self.code = code


class UartClient:
    """Cliente mestre UART para troca de quadros binários com o RP2040."""

    def __init__(
        self,
        port: str = "/dev/ttyAMA0",
        baudrate: int = 115200,
        timeout: float = 0.05,
        retries: int = 3,
        serial_factory: Callable[..., Any] | None = None,
    ) -> None:
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.retries = retries
        self._serial_factory = serial_factory or serial.Serial
        self._serial: Any = None
        self._parser = FrameStreamParser()
        self._seq = 0
        self._lock = threading.Lock()
        self.async_alarms: deque[ProtocolFrame] = deque(maxlen=100)
        self.telemetry_frames: deque[ProtocolFrame] = deque(maxlen=100)

    @property
    def is_connected(self) -> bool:
        return self._serial is not None and bool(getattr(self._serial, "is_open", True))

    def connect(self) -> None:
        """Abre a porta serial se ainda não estiver conectada."""
        if self.is_connected:
            return
        self._parser.reset()
        self._serial = self._serial_factory(
            self.port,
            baudrate=self.baudrate,
            timeout=min(self.timeout, 0.05),
        )

    def close(self) -> None:
        """Fecha a porta serial com segurança."""
        if self._serial is not None:
            try:
                self._serial.close()
            finally:
                self._serial = None

    def reconnect(self) -> None:
        """Reinicia a conexão serial após falha de I/O."""
        self.close()
        self.connect()

    def _next_seq(self) -> int:
        seq = self._seq
        self._seq = (self._seq + 1) & 0xFF
        return seq

    def _transact(
        self,
        frame_builder: Callable[[int], ProtocolFrame],
        expected_type: protocol_defs.MsgType,
    ) -> ProtocolFrame:
        with self._lock:
            seq = self._next_seq()
            request = frame_builder(seq)
            encoded = request.encode()
            last_error: Exception | None = None

            for attempt in range(self.retries + 1):
                try:
                    if not self.is_connected:
                        self.connect()
                    self._serial.write(encoded)
                    return self._wait_reply(seq, expected_type)
                except UartNackError:
                    raise
                except (serial.SerialException, OSError) as exc:
                    last_error = exc
                    self.close()
                    if attempt < self.retries:
                        try:
                            self.connect()
                        except (serial.SerialException, OSError) as conn_exc:
                            last_error = conn_exc
                except UartTimeoutError as exc:
                    last_error = exc

            if isinstance(last_error, UartTimeoutError):
                raise last_error
            raise UartClientError(f"Falha na comunicação UART em {self.port}: {last_error}") from last_error

    def _wait_reply(self, seq: int, expected_type: protocol_defs.MsgType) -> ProtocolFrame:
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            chunk = self._serial.read(64)
            if not chunk:
                continue
            for frame in self._parser.feed(chunk):
                if frame.msg_type == protocol_defs.MsgType.ASYNC_ALARM:
                    self.async_alarms.append(frame)
                    continue
                if frame.msg_type == protocol_defs.MsgType.TELEMETRY_STREAM:
                    self.telemetry_frames.append(frame)
                    continue
                if frame.seq != seq:
                    continue
                if frame.msg_type == protocol_defs.MsgType.ERROR_NACK:
                    raise UartNackError(frame)
                if frame.msg_type == expected_type:
                    return frame

        raise UartTimeoutError(
            f"Timeout ({self.timeout:.2f}s) aguardando {expected_type.name} (seq={seq})"
        )

    def read_register(self, reg: protocol_defs.RegAddr | int) -> RegisterValue:
        """Lê e decodifica um registrador do RP2040."""
        reply = self._transact(
            lambda seq: build_read_reg(seq, reg),
            protocol_defs.MsgType.READ_RESP,
        )
        return decode_register_value(reg, reply.payload)

    def write_register(
        self,
        reg: protocol_defs.RegAddr | int,
        value: float | Sequence[float],
    ) -> None:
        """Escreve um valor escalar ou vetorial em um registrador do RP2040."""
        self._transact(
            lambda seq: build_write_reg(seq, reg, value),
            protocol_defs.MsgType.WRITE_ACK,
        )

    def exec_command(
        self,
        cmd: protocol_defs.CmdId | int,
        payload: bytes = b"",
    ) -> ProtocolFrame:
        """Envia comando EXEC_CMD e aguarda CMD_ACK."""
        return self._transact(
            lambda seq: build_exec_cmd(seq, cmd, payload=payload),
            protocol_defs.MsgType.CMD_ACK,
        )
