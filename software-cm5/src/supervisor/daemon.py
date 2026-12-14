"""Módulo principal do daemon de supervisão no Raspberry Pi CM5."""

from __future__ import annotations

import argparse
import logging
import signal
import sys
import time
from collections.abc import Sequence
from pathlib import Path

try:
    import protocol_defs
except ModuleNotFoundError:  # pragma: no cover
    _common_dir = Path(__file__).resolve().parents[3] / "common"
    if str(_common_dir) not in sys.path:
        sys.path.insert(0, str(_common_dir))
    import protocol_defs

from supervisor.gpio import (
    PIN_CM5_ARM_REQ,
    PIN_CM5_HEARTBEAT,
    GpioDriver,
    MemoryGpio,
)
from supervisor.mock_rp2040 import PtyRP2040Emulator
from supervisor.uart_client import UartClient, UartClientError

logger = logging.getLogger(__name__)


class SupervisorDaemon:
    """Daemon de supervisão responsável por heartbeat, arme e UART com o RP2040."""

    def __init__(
        self,
        port: str = "/dev/ttyAMA0",
        baudrate: int = 115200,
        *,
        gpio: GpioDriver | None = None,
        client: UartClient | None = None,
        heartbeat_hz: float = 10.0,
    ) -> None:
        if heartbeat_hz <= 0:
            raise ValueError("heartbeat_hz deve ser maior que zero")
        self.port = port
        self.baudrate = baudrate
        self.gpio: GpioDriver = gpio if gpio is not None else MemoryGpio()
        self.client: UartClient = (
            client if client is not None else UartClient(port=port, baudrate=baudrate)
        )
        self.heartbeat_hz = heartbeat_hz
        self._half_period = 0.5 / heartbeat_hz
        self._hb_state = False
        self._last_hb_time: float | None = None

        self.is_running = False
        self.link_healthy = False
        self.last_rp2040_state: protocol_defs.SysState | None = None

    def start(self) -> None:
        """Inicia os loops de supervisão em estado seguro (desarmado)."""
        self.is_running = True
        self._hb_state = False
        self._last_hb_time = None
        self.gpio.set_output(PIN_CM5_ARM_REQ, False)
        self.gpio.set_output(PIN_CM5_HEARTBEAT, False)

    def stop(self) -> None:
        """Para os loops de supervisão e coloca saídas em estado seguro."""
        self.is_running = False
        self.link_healthy = False
        self._revoke_safe_outputs()
        self.client.close()
        self.gpio.close()

    def _revoke_safe_outputs(self) -> None:
        self._hb_state = False
        self._last_hb_time = None
        self.gpio.set_output(PIN_CM5_ARM_REQ, False)
        self.gpio.set_output(PIN_CM5_HEARTBEAT, False)

    def tick_heartbeat(self, now: float | None = None) -> bool:
        """Alterna GPIO4 a 10 Hz apenas enquanto supervisor e link UART estiverem íntegros."""
        if not (self.is_running and self.link_healthy):
            if self._hb_state:
                self._hb_state = False
            self.gpio.set_output(PIN_CM5_HEARTBEAT, False)
            return False

        current = time.monotonic() if now is None else now
        if self._last_hb_time is None or (current - self._last_hb_time) + 1e-9 >= self._half_period:
            self._hb_state = not self._hb_state
            self._last_hb_time = current
            self.gpio.set_output(PIN_CM5_HEARTBEAT, self._hb_state)
            return True
        return False

    def poll_link(self) -> bool:
        """Consulta SYS_STATE no RP2040; revoga arme e heartbeat se o link cair."""
        if not self.is_running:
            return False
        try:
            raw_state = self.client.read_register(protocol_defs.RegAddr.SYS_STATE)
            self.last_rp2040_state = protocol_defs.SysState(int(raw_state))
            if not self.link_healthy:
                logger.info("Link UART com RP2040 estabelecido (estado=%s)", self.last_rp2040_state.name)
            else:
                logger.debug("RP2040 online: estado=%s", self.last_rp2040_state.name)
            self.link_healthy = True
            return True
        except (UartClientError, ValueError) as exc:
            logger.warning("Perda de comunicação UART com RP2040: %s", exc)
            self.link_healthy = False
            self._revoke_safe_outputs()
            return False

    def request_arm(self) -> None:
        """Sinaliza CM5_ARM_REQ (GPIO17=1) e envia CMD_ARM_RELAYS ao RP2040."""
        self.gpio.set_output(PIN_CM5_ARM_REQ, True)
        try:
            self.client.exec_command(protocol_defs.CmdId.ARM_RELAYS)
        except Exception:
            self.gpio.set_output(PIN_CM5_ARM_REQ, False)
            raise

    def disarm(self) -> None:
        """Revoga CM5_ARM_REQ (GPIO17=0) e envia CMD_DISARM_SAFE quando possível."""
        self.gpio.set_output(PIN_CM5_ARM_REQ, False)
        try:
            self.client.exec_command(protocol_defs.CmdId.DISARM_SAFE)
        except UartClientError as exc:
            logger.warning("Falha ao enviar CMD_DISARM_SAFE (GPIO17 já revogado): %s", exc)

    def run_loop(
        self,
        *,
        max_ticks: int | None = None,
        poll_interval: float = 0.1,
    ) -> None:
        """Executa o loop principal de heartbeat (10 Hz) e supervisão UART."""
        self.start()
        ticks = 0
        last_poll = -poll_interval
        try:
            while self.is_running:
                now = time.monotonic()
                if now - last_poll >= poll_interval:
                    self.poll_link()
                    last_poll = now
                self.tick_heartbeat(now=now)
                ticks += 1
                if max_ticks is not None and ticks >= max_ticks:
                    break
                time.sleep(min(self._half_period, poll_interval))
        finally:
            self.stop()


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="supervisor.daemon",
        description="Daemon de supervisão do Projeto 3 (CM5 <-> RP2040)",
    )
    parser.add_argument("--port", default="/dev/ttyAMA0", help="Porta serial UART (padrão: /dev/ttyAMA0)")
    parser.add_argument("--baudrate", type=int, default=115200, help="Baudrate UART (padrão: 115200)")
    parser.add_argument(
        "--mock-pty",
        action="store_true",
        help="Sobe emulador do RP2040 via pseudo-terminal PTY para testes sem placa",
    )
    parser.add_argument(
        "--gpio",
        choices=("auto", "memory", "gpiod"),
        default="auto",
        help="Backend de GPIO (padrão: auto)",
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=0.1,
        help="Intervalo de keep-alive/polling UART em segundos (padrão: 0.1)",
    )
    parser.add_argument(
        "--max-ticks",
        type=int,
        default=None,
        help="Número máximo de ciclos antes de encerrar (útil para testes)",
    )
    parser.add_argument("--verbose", action="store_true", help="Habilita logs detalhados")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Ponto de entrada CLI do daemon Linux da CM5."""
    args = build_arg_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    from supervisor.gpio import create_gpio

    gpio_backend = "memory" if args.mock_pty and args.gpio == "auto" else args.gpio
    gpio = create_gpio(gpio_backend)

    emulator: PtyRP2040Emulator | None = None
    port = args.port
    if args.mock_pty:
        emulator = PtyRP2040Emulator()
        port = emulator.start()
        logger.info("Modo --mock-pty ativo: emulador RP2040 em %s", port)

    daemon = SupervisorDaemon(port=port, baudrate=args.baudrate, gpio=gpio)

    def _handle_signal(signum: int, _frame: object) -> None:
        logger.info("Sinal %s recebido; encerrando em estado seguro...", signum)
        daemon.is_running = False

    prev_sigint = signal.getsignal(signal.SIGINT)
    prev_sigterm = signal.getsignal(signal.SIGTERM)
    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    try:
        daemon.run_loop(max_ticks=args.max_ticks, poll_interval=args.poll_interval)
    finally:
        signal.signal(signal.SIGINT, prev_sigint)
        signal.signal(signal.SIGTERM, prev_sigterm)
        if emulator is not None:
            emulator.stop()
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
