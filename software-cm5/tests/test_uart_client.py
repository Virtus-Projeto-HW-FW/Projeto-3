import sys
from pathlib import Path

import pytest
import serial

common_path = Path(__file__).resolve().parents[2] / "common"
if str(common_path) not in sys.path:
    sys.path.insert(0, str(common_path))

from protocol_defs import CmdId, MsgType, RegAddr, SysState
from supervisor.mock_rp2040 import PtyRP2040Emulator
from supervisor.protocol import ProtocolFrame
from supervisor.uart_client import UartClient, UartNackError, UartTimeoutError


def test_uart_client_read_write_exec_against_pty_emulator():
    with PtyRP2040Emulator() as emu:
        client = UartClient(port=emu.slave_port, baudrate=115200, timeout=0.3)
        client.connect()
        try:
            assert client.is_connected
            assert client.read_register(RegAddr.SYS_STATE) == SysState.IDLE_SAFE

            client.write_register(RegAddr.CH_BIAS_SET_V, (-1.25, 0.0, 2.5))
            bias = client.read_register(RegAddr.CH_BIAS_SET_V)
            assert bias == pytest.approx((-1.25, 0.0, 2.5), rel=1e-6)

            ack = client.exec_command(CmdId.ARM_RELAYS)
            assert ack.msg_type is MsgType.CMD_ACK
            assert client.read_register(RegAddr.SYS_STATE) == SysState.ARMED_MANUAL
        finally:
            client.close()
            assert not client.is_connected


def test_uart_client_handles_nack_and_skips_async_alarms():
    class FakeSerial:
        def __init__(self, responses: list[bytes]) -> None:
            self._buf = bytearray()
            self._responses = responses
            self.is_open = True
            self.written: list[bytes] = []

        def write(self, data: bytes) -> int:
            self.written.append(data)
            if self._responses:
                self._buf.extend(self._responses.pop(0))
            return len(data)

        def read(self, size: int = 1) -> bytes:
            out = bytes(self._buf[:size])
            del self._buf[:size]
            return out

        def close(self) -> None:
            self.is_open = False

    alarm = ProtocolFrame(MsgType.ASYNC_ALARM, seq=0, reg_or_cmd=0x03, payload=b"\x01").encode()
    stale = ProtocolFrame(MsgType.READ_RESP, seq=99, reg_or_cmd=RegAddr.SYS_STATE, payload=b"\x07").encode()
    expected = ProtocolFrame(MsgType.READ_RESP, seq=0, reg_or_cmd=RegAddr.SYS_STATE, payload=b"\x01").encode()

    fake = FakeSerial([alarm + stale + expected])
    client = UartClient(port="/dev/null", serial_factory=lambda *a, **kw: fake)
    client.connect()

    assert client.read_register(RegAddr.SYS_STATE) == SysState.IDLE_SAFE
    assert len(client.async_alarms) == 1

    nack_frame = ProtocolFrame(MsgType.ERROR_NACK, seq=1, reg_or_cmd=RegAddr.SYS_STATE, payload=b"\x03").encode()
    fake._responses.append(nack_frame)
    with pytest.raises(UartNackError):
        client.write_register(RegAddr.SYS_STATE, 1)


def test_uart_client_retries_and_reconnects_on_serial_error_and_timeout():
    class FlakySerial:
        def __init__(self, fail_writes: int, never_reply: bool = False) -> None:
            self.fail_writes = fail_writes
            self.never_reply = never_reply
            self.is_open = True
            self.closed_count = 0

        def write(self, data: bytes) -> int:
            if self.fail_writes > 0:
                self.fail_writes -= 1
                raise serial.SerialException("disconnect")
            return len(data)

        def read(self, size: int = 1) -> bytes:
            return b""

        def close(self) -> None:
            self.is_open = False
            self.closed_count += 1

    # Timeout test
    never = FlakySerial(fail_writes=0, never_reply=True)
    client_timeout = UartClient(
        port="/dev/null",
        timeout=0.02,
        retries=1,
        serial_factory=lambda *a, **kw: never,
    )
    client_timeout.connect()
    with pytest.raises(UartTimeoutError):
        client_timeout.read_register(RegAddr.SYS_STATE)

    # Reconnect test on SerialException against real PTY on second open
    with PtyRP2040Emulator() as emu:
        attempts = {"n": 0}

        def factory(*args, **kwargs):
            attempts["n"] += 1
            if attempts["n"] == 1:
                return FlakySerial(fail_writes=1)
            return serial.Serial(emu.slave_port, baudrate=115200, timeout=0.3)

        client = UartClient(port=emu.slave_port, timeout=0.2, retries=1, serial_factory=factory)
        client.connect()
        try:
            assert client.read_register(RegAddr.SYS_STATE) == SysState.IDLE_SAFE
            assert attempts["n"] == 2
        finally:
            client.close()


def test_uart_client_adr001_defaults():
    client = UartClient()
    assert client.timeout == pytest.approx(0.05)
    assert client.retries == 3
