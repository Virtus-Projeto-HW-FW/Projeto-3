"""Emulador de RP2040 em memória e via PTY para desenvolvimento sem placa."""

from __future__ import annotations

import os
import pty
import select
import sys
import threading
import time
import tty
from pathlib import Path
from typing import Self

try:
    import protocol_defs
except ModuleNotFoundError:  # pragma: no cover
    _common_dir = Path(__file__).resolve().parents[3] / "common"
    if str(_common_dir) not in sys.path:
        sys.path.insert(0, str(_common_dir))
    import protocol_defs

from supervisor.protocol import (
    FrameStreamParser,
    ProtocolError,
    ProtocolFrame,
    RegisterValue,
    decode_register_value,
    encode_register_value,
)

_READ_ONLY_REGS = frozenset(
    {
        protocol_defs.RegAddr.SYS_FW_VERSION,
        protocol_defs.RegAddr.SYS_UPTIME_MS,
        protocol_defs.RegAddr.SYS_STATE,
        protocol_defs.RegAddr.SYS_FAULT_FLAGS,
        protocol_defs.RegAddr.SYS_GPIO_STATUS,
        protocol_defs.RegAddr.OPT_PHOTO_V,
        protocol_defs.RegAddr.OPT_CURRENT_UA,
        protocol_defs.RegAddr.OPT_POWER_UW,
        protocol_defs.RegAddr.CH_BIAS_MON_V,
        protocol_defs.RegAddr.CH_DAC_CODE,
        protocol_defs.RegAddr.DEMOD_ERR_1F,
        protocol_defs.RegAddr.DEMOD_ERR_2F,
    }
)


class MockRP2040Device:
    """Modelo em memória dos registradores e máquina de estados do RP2040."""

    def __init__(self, *, arm_request: bool = True, fault_n: bool = True) -> None:
        self._start_time = time.monotonic()
        self.arm_request = arm_request
        self.fault_n = fault_n
        self.sim_mode_active = False
        self.mcu_arm = False
        self.state = protocol_defs.SysState.IDLE_SAFE
        self.fault_flags = 0
        self._last_req_key: tuple[int, int, int, bytes] | None = None
        self._last_reply: ProtocolFrame | None = None

        self.registers: dict[protocol_defs.RegAddr, RegisterValue] = {
            protocol_defs.RegAddr.SYS_FW_VERSION: 0x00010000,
            protocol_defs.RegAddr.SYS_UPTIME_MS: 0,
            protocol_defs.RegAddr.SYS_STATE: int(self.state),
            protocol_defs.RegAddr.SYS_FAULT_FLAGS: 0,
            protocol_defs.RegAddr.SYS_GPIO_STATUS: 0,
            protocol_defs.RegAddr.OPT_PHOTO_V: 0.2478,
            protocol_defs.RegAddr.OPT_VDARK_V: 0.2478,
            protocol_defs.RegAddr.OPT_CURRENT_UA: 0.0,
            protocol_defs.RegAddr.OPT_POWER_UW: 0.0,
            protocol_defs.RegAddr.OPT_LOS_THRESH_UA: 0.2,
            protocol_defs.RegAddr.CH_MODE: (0, 0, 0),
            protocol_defs.RegAddr.CH_BIAS_SET_V: (0.0, 0.0, 0.0),
            protocol_defs.RegAddr.CH_BIAS_MON_V: (0.0, 0.0, 0.0),
            protocol_defs.RegAddr.CH_DAC_CODE: (32768, 32768, 32768),
            protocol_defs.RegAddr.CH_LIMIT_MIN_V: (-5.0, -5.0, -5.0),
            protocol_defs.RegAddr.CH_LIMIT_MAX_V: (5.0, 5.0, 5.0),
            protocol_defs.RegAddr.DITHER_EN: (0, 0, 0),
            protocol_defs.RegAddr.DITHER_FREQ_HZ: (17.0, 42.0, 45.0),
            protocol_defs.RegAddr.DITHER_AMP_V: (0.02, 0.02, 0.02),
            protocol_defs.RegAddr.DITHER_PHASE_DEG: (-5.77, -14.0, -15.0),
            protocol_defs.RegAddr.DEMOD_ERR_1F: (0.0, 0.0, 0.0),
            protocol_defs.RegAddr.DEMOD_ERR_2F: (0.0, 0.0, 0.0),
            protocol_defs.RegAddr.CTRL_KP: (0.5, 0.5, 0.5),
            protocol_defs.RegAddr.CTRL_KI: (2.0, 2.0, 2.0),
            protocol_defs.RegAddr.CTRL_KD: (0.0, 0.0, 0.0),
            protocol_defs.RegAddr.CTRL_SLEW_V_S: (1.0, 1.0, 1.0),
        }

    def _sync_dynamic_registers(self) -> None:
        uptime_ms = int((time.monotonic() - self._start_time) * 1000)
        gpio_status = (
            (1 if self.mcu_arm else 0)
            | (2 if self.fault_n else 0)
            | (4 if self.arm_request else 0)
            | (8 if self.sim_mode_active else 0)
        )
        self.registers[protocol_defs.RegAddr.SYS_UPTIME_MS] = uptime_ms
        self.registers[protocol_defs.RegAddr.SYS_STATE] = int(self.state)
        self.registers[protocol_defs.RegAddr.SYS_FAULT_FLAGS] = self.fault_flags
        self.registers[protocol_defs.RegAddr.SYS_GPIO_STATUS] = gpio_status

    def handle_frame(self, frame: ProtocolFrame) -> ProtocolFrame:
        """Processa um quadro recebido da CM5 com deduplicação por SEQ."""
        req_key = (int(frame.msg_type), frame.seq, frame.reg_or_cmd, frame.payload)
        if req_key == self._last_req_key and self._last_reply is not None:
            return self._last_reply

        self._sync_dynamic_registers()

        if frame.msg_type == protocol_defs.MsgType.READ_REG:
            reply = self._handle_read_reg(frame)
        elif frame.msg_type == protocol_defs.MsgType.WRITE_REG:
            reply = self._handle_write_reg(frame)
        elif frame.msg_type == protocol_defs.MsgType.EXEC_CMD:
            reply = self._handle_exec_cmd(frame)
        else:
            reply = self._nack(frame.seq, frame.reg_or_cmd, code=0x01)

        self._last_req_key = req_key
        self._last_reply = reply
        return reply

    def _handle_read_reg(self, frame: ProtocolFrame) -> ProtocolFrame:
        try:
            reg = protocol_defs.RegAddr(frame.reg_or_cmd)
            payload = encode_register_value(reg, self.registers[reg])
        except (ValueError, KeyError, ProtocolError):
            return self._nack(frame.seq, frame.reg_or_cmd, code=0x02)
        return ProtocolFrame(
            msg_type=protocol_defs.MsgType.READ_RESP,
            seq=frame.seq,
            reg_or_cmd=int(reg),
            payload=payload,
        )

    def _handle_write_reg(self, frame: ProtocolFrame) -> ProtocolFrame:
        try:
            reg = protocol_defs.RegAddr(frame.reg_or_cmd)
        except ValueError:
            return self._nack(frame.seq, frame.reg_or_cmd, code=0x02)

        if reg in _READ_ONLY_REGS:
            return self._nack(frame.seq, int(reg), code=0x03)

        try:
            value = decode_register_value(reg, frame.payload)
        except ProtocolError:
            return self._nack(frame.seq, int(reg), code=0x04)

        self.registers[reg] = value
        return ProtocolFrame(
            msg_type=protocol_defs.MsgType.WRITE_ACK,
            seq=frame.seq,
            reg_or_cmd=int(reg),
        )

    def _handle_exec_cmd(self, frame: ProtocolFrame) -> ProtocolFrame:
        try:
            cmd = protocol_defs.CmdId(frame.reg_or_cmd)
        except ValueError:
            return self._nack(frame.seq, frame.reg_or_cmd, code=0x05)

        if cmd == protocol_defs.CmdId.ARM_RELAYS:
            if not (self.fault_n and self.arm_request) or self.state == protocol_defs.SysState.FAULT_LATCHED:
                return self._nack(frame.seq, int(cmd), code=0x10)
            self.mcu_arm = True
            self.state = protocol_defs.SysState.ARMED_MANUAL
        elif cmd == protocol_defs.CmdId.DISARM_SAFE:
            self.mcu_arm = False
            self.state = protocol_defs.SysState.IDLE_SAFE
            self.registers[protocol_defs.RegAddr.CH_BIAS_SET_V] = (0.0, 0.0, 0.0)
            self.registers[protocol_defs.RegAddr.CH_DAC_CODE] = (32768, 32768, 32768)
        elif cmd == protocol_defs.CmdId.CLEAR_FAULT:
            if not self.fault_n:
                return self._nack(frame.seq, int(cmd), code=0x11)
            self.fault_flags = 0
            self.state = protocol_defs.SysState.IDLE_SAFE
        elif cmd == protocol_defs.CmdId.START_SWEEP:
            if not self.mcu_arm:
                return self._nack(frame.seq, int(cmd), code=0x12)
            self.state = protocol_defs.SysState.SWEEPING
        elif cmd == protocol_defs.CmdId.HOLD_FREEZE:
            if self.state == protocol_defs.SysState.TRACKING:
                self.state = protocol_defs.SysState.HOLD
            elif self.state == protocol_defs.SysState.HOLD:
                self.state = protocol_defs.SysState.TRACKING
            else:
                return self._nack(frame.seq, int(cmd), code=0x13)
        elif cmd == protocol_defs.CmdId.SET_SIM_MODE:
            self.sim_mode_active = bool(frame.payload and frame.payload[0])
        elif cmd in (
            protocol_defs.CmdId.CAL_DARK,
            protocol_defs.CmdId.DIAG_READ_MON,
            protocol_defs.CmdId.ENTER_BOOTLOADER,
        ):
            pass

        self._sync_dynamic_registers()
        return ProtocolFrame(
            msg_type=protocol_defs.MsgType.CMD_ACK,
            seq=frame.seq,
            reg_or_cmd=int(cmd),
        )

    @staticmethod
    def _nack(seq: int, reg_or_cmd: int, code: int) -> ProtocolFrame:
        return ProtocolFrame(
            msg_type=protocol_defs.MsgType.ERROR_NACK,
            seq=seq,
            reg_or_cmd=reg_or_cmd,
            payload=bytes((code,)),
        )


class PtyRP2040Emulator:
    """Servidor emulador do RP2040 exposto em um pseudo-terminal Linux (/dev/pts/*)."""

    def __init__(self, device: MockRP2040Device | None = None) -> None:
        self.device = device or MockRP2040Device()
        self._master_fd: int | None = None
        self._slave_fd: int | None = None
        self.slave_port: str = ""
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._parser = FrameStreamParser()

    def start(self) -> str:
        """Abre o PTY em modo raw e inicia a thread de atendimento UART."""
        if self._thread is not None:
            return self.slave_port
        master_fd, slave_fd = pty.openpty()
        tty.setraw(master_fd)
        tty.setraw(slave_fd)
        self._master_fd = master_fd
        self._slave_fd = slave_fd
        self.slave_port = os.ttyname(slave_fd)
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._serve_loop, daemon=True)
        self._thread.start()
        return self.slave_port

    def _serve_loop(self) -> None:
        assert self._master_fd is not None
        while not self._stop_event.is_set():
            readable, _, _ = select.select([self._master_fd], [], [], 0.05)
            if not readable:
                continue
            try:
                chunk = os.read(self._master_fd, 256)
            except OSError:
                break
            if not chunk:
                continue
            for frame in self._parser.feed(chunk):
                reply = self.device.handle_frame(frame)
                try:
                    os.write(self._master_fd, reply.encode())
                except OSError:
                    return

    def stop(self) -> None:
        """Encerra a thread e fecha os descritores do PTY."""
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            self._thread = None
        for fd_attr in ("_master_fd", "_slave_fd"):
            fd = getattr(self, fd_attr)
            if fd is not None:
                try:
                    os.close(fd)
                except OSError:
                    pass
                setattr(self, fd_attr, None)

    def __enter__(self) -> Self:
        self.start()
        return self

    def __exit__(self, *args: object) -> None:
        self.stop()
