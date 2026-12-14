import sys
from pathlib import Path

import pytest
import serial

common_path = Path(__file__).resolve().parents[2] / "common"
if str(common_path) not in sys.path:
    sys.path.insert(0, str(common_path))

from protocol_defs import CmdId, MsgType, RegAddr, SysState
from supervisor.mock_rp2040 import MockRP2040Device, PtyRP2040Emulator
from supervisor.protocol import (
    FrameStreamParser,
    build_exec_cmd,
    build_read_reg,
    build_write_reg,
    decode_register_value,
)


def test_mock_rp2040_device_read_write_registers():
    dev = MockRP2040Device()

    resp = dev.handle_frame(build_read_reg(seq=1, reg=RegAddr.SYS_STATE))
    assert resp.msg_type is MsgType.READ_RESP
    assert resp.seq == 1
    assert decode_register_value(RegAddr.SYS_STATE, resp.payload) == SysState.IDLE_SAFE

    ack = dev.handle_frame(build_write_reg(seq=2, reg=RegAddr.OPT_VDARK_V, value=0.25))
    assert ack.msg_type is MsgType.WRITE_ACK
    assert ack.seq == 2

    read_back = dev.handle_frame(build_read_reg(seq=3, reg=RegAddr.OPT_VDARK_V))
    assert decode_register_value(RegAddr.OPT_VDARK_V, read_back.payload) == pytest.approx(0.25)

    # Read-only register rejects writes
    nack = dev.handle_frame(build_write_reg(seq=4, reg=RegAddr.SYS_STATE, value=SysState.TRACKING))
    assert nack.msg_type is MsgType.ERROR_NACK
    assert nack.seq == 4


def test_mock_rp2040_device_arm_disarm_and_sim_mode():
    dev = MockRP2040Device(arm_request=False)
    nack = dev.handle_frame(build_exec_cmd(seq=1, cmd=CmdId.ARM_RELAYS))
    assert nack.msg_type is MsgType.ERROR_NACK

    dev.arm_request = True
    ack = dev.handle_frame(build_exec_cmd(seq=2, cmd=CmdId.ARM_RELAYS))
    assert ack.msg_type is MsgType.CMD_ACK
    state_resp = dev.handle_frame(build_read_reg(seq=3, reg=RegAddr.SYS_STATE))
    assert decode_register_value(RegAddr.SYS_STATE, state_resp.payload) == SysState.ARMED_MANUAL

    sim_ack = dev.handle_frame(build_exec_cmd(seq=4, cmd=CmdId.SET_SIM_MODE, payload=b"\x01"))
    assert sim_ack.msg_type is MsgType.CMD_ACK
    gpio_resp = dev.handle_frame(build_read_reg(seq=5, reg=RegAddr.SYS_GPIO_STATUS))
    assert decode_register_value(RegAddr.SYS_GPIO_STATUS, gpio_resp.payload) & 0x08

    disarm_ack = dev.handle_frame(build_exec_cmd(seq=6, cmd=CmdId.DISARM_SAFE))
    assert disarm_ack.msg_type is MsgType.CMD_ACK
    state_after = dev.handle_frame(build_read_reg(seq=7, reg=RegAddr.SYS_STATE))
    assert decode_register_value(RegAddr.SYS_STATE, state_after.payload) == SysState.IDLE_SAFE


def test_pty_rp2040_emulator_roundtrip_over_real_pty():
    with PtyRP2040Emulator() as emu:
        assert emu.slave_port.startswith("/dev/pts/")
        with serial.Serial(emu.slave_port, baudrate=115200, timeout=0.5) as ser:
            req = build_read_reg(seq=15, reg=RegAddr.SYS_FW_VERSION)
            ser.write(req.encode())

            parser = FrameStreamParser()
            frames = []
            for _ in range(10):
                chunk = ser.read(64)
                if chunk:
                    frames.extend(parser.feed(chunk))
                    if frames:
                        break

            assert len(frames) == 1
            assert frames[0].msg_type is MsgType.READ_RESP
            assert frames[0].seq == 15
            assert decode_register_value(RegAddr.SYS_FW_VERSION, frames[0].payload) == 0x00010000


def test_mock_rp2040_device_adr001_defaults_and_seq_dedup():
    dev = MockRP2040Device()
    freq_resp = dev.handle_frame(build_read_reg(seq=10, reg=RegAddr.DITHER_FREQ_HZ))
    assert decode_register_value(RegAddr.DITHER_FREQ_HZ, freq_resp.payload) == pytest.approx(
        (17.0, 42.0, 45.0), rel=1e-6
    )

    # SEQ deduplication: consecutive identical (seq, msg_type, reg_or_cmd) replays cached reply
    first = dev.handle_frame(build_exec_cmd(seq=20, cmd=CmdId.ARM_RELAYS))
    assert first.msg_type is MsgType.CMD_ACK
    dev.arm_request = False  # if re-executed, ARM_RELAYS would return ERROR_NACK
    replayed = dev.handle_frame(build_exec_cmd(seq=20, cmd=CmdId.ARM_RELAYS))
    assert replayed == first
