from supervisor import __version__
from supervisor.daemon import SupervisorDaemon


def test_package_version():
    assert __version__ == "0.1.0"


def test_daemon_initialization():
    daemon = SupervisorDaemon(port="/dev/ttyAMA0", baudrate=115200)
    assert daemon.port == "/dev/ttyAMA0"
    assert daemon.baudrate == 115200
    assert not daemon.is_running


import sys
from pathlib import Path

import pytest

common_path = Path(__file__).resolve().parents[2] / "common"
if str(common_path) not in sys.path:
    sys.path.insert(0, str(common_path))

from protocol_defs import RegAddr, SysState
from supervisor.daemon import main
from supervisor.gpio import PIN_CM5_ARM_REQ, PIN_CM5_HEARTBEAT, MemoryGpio
from supervisor.mock_rp2040 import PtyRP2040Emulator
from supervisor.uart_client import UartClient, UartTimeoutError


def test_daemon_heartbeat_10hz_and_safe_stop():
    gpio = MemoryGpio()
    daemon = SupervisorDaemon(gpio=gpio, heartbeat_hz=10.0)
    daemon.start()
    daemon.link_healthy = True

    # 10 Hz = toggle every 50 ms
    assert daemon.tick_heartbeat(now=0.000) is True
    assert gpio.get(PIN_CM5_HEARTBEAT) is True
    assert daemon.tick_heartbeat(now=0.020) is False  # too early
    assert daemon.tick_heartbeat(now=0.050) is True
    assert gpio.get(PIN_CM5_HEARTBEAT) is False
    assert daemon.tick_heartbeat(now=0.100) is True
    assert gpio.get(PIN_CM5_HEARTBEAT) is True

    gpio.set_output(PIN_CM5_ARM_REQ, True)
    daemon.stop()
    assert not daemon.is_running
    assert gpio.get(PIN_CM5_ARM_REQ) is False
    assert gpio.get(PIN_CM5_HEARTBEAT) is False


def test_daemon_revokes_arm_and_stops_heartbeat_on_link_loss():
    class DeadClient:
        def connect(self) -> None:
            pass

        def close(self) -> None:
            pass

        def read_register(self, reg):
            raise UartTimeoutError("no reply")

    gpio = MemoryGpio()
    daemon = SupervisorDaemon(gpio=gpio, client=DeadClient())  # type: ignore[arg-type]
    daemon.start()
    daemon.link_healthy = True
    gpio.set_output(PIN_CM5_ARM_REQ, True)

    assert daemon.poll_link() is False
    assert daemon.link_healthy is False
    assert gpio.get(PIN_CM5_ARM_REQ) is False
    assert daemon.tick_heartbeat(now=1.0) is False
    assert gpio.get(PIN_CM5_HEARTBEAT) is False


def test_daemon_arm_and_disarm_with_pty_emulator():
    with PtyRP2040Emulator() as emu:
        gpio = MemoryGpio()
        client = UartClient(port=emu.slave_port, baudrate=115200, timeout=0.3)
        daemon = SupervisorDaemon(port=emu.slave_port, gpio=gpio, client=client)
        daemon.start()
        try:
            assert daemon.poll_link() is True
            assert daemon.last_rp2040_state == SysState.IDLE_SAFE

            daemon.request_arm()
            assert gpio.get(PIN_CM5_ARM_REQ) is True
            assert client.read_register(RegAddr.SYS_STATE) == SysState.ARMED_MANUAL

            daemon.disarm()
            assert gpio.get(PIN_CM5_ARM_REQ) is False
            assert client.read_register(RegAddr.SYS_STATE) == SysState.IDLE_SAFE
        finally:
            daemon.stop()


def test_daemon_cli_mock_pty_runs_cleanly():
    exit_code = main(["--mock-pty", "--gpio", "memory", "--max-ticks", "4", "--poll-interval", "0.02"])
    assert exit_code == 0


def test_daemon_cli_adr001_default_poll_interval():
    from supervisor.daemon import build_arg_parser

    args = build_arg_parser().parse_args([])
    assert args.poll_interval == pytest.approx(0.1)
