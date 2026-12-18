# Especificação Técnica — T06: Daemon Linux CM5, Heartbeat, Cliente UART e Emulador PTY

- **Data:** 2026-12-01
- **Task:** `T06` (`Milestone M1` — `RF-101`, `RF-102`, `RNF-003`, `RNF-004`)
- **Status:** Aprovado para implementação com TDD

---

## 1. Objetivo

Evoluir o módulo `supervisor` (`software-cm5/`) para entregar o daemon Linux de supervisão da CM5 com:
1. Geração de onda quadrada de **10 Hz** (`CM5_HEARTBEAT`) em **`GPIO4`** condicionada à saúde do processo e do link UART.
2. Controle explícito de autorização de arme (`CM5_ARM_REQ`) em **`GPIO17`** (desarmado por padrão na inicialização e no encerramento/falha).
3. Cliente UART síncrono sobre `/dev/ttyAMA0` (`115200 8N1`) com validação por CRC-16 (`supervisor.protocol`), retentativa e reconexão automática.
4. Modo **`--mock-pty`** com emulador de RP2040 via pseudo-terminal Linux (`pty.openpty()`), permitindo rodar e validar a pilha completa na CM5 ou no PC sem hardware RP2040 conectado.
5. Arquivo de serviço `systemd` (`software-cm5/systemd/projeto3-supervisor.service`).

---

## 2. Arquitetura Modular

- `software-cm5/src/supervisor/gpio.py`:
  - Constantes `PIN_CM5_HEARTBEAT = 4`, `PIN_CM5_ARM_REQ = 17`.
  - Interface `GpioDriver` (`set_output`, `close`), implementação `MemoryGpio` (testes/PC/`--mock-pty`) e `GpiodGpio` (libgpiod para CM5 física).
- `software-cm5/src/supervisor/uart_client.py`:
  - `UartClient` sobre `pyserial.Serial` + `FrameStreamParser` (`supervisor.protocol`), com `read_register`, `write_register`, `exec_command`, controle sequencial de `SEQ`, timeout, retries e `reconnect()`.
- `software-cm5/src/supervisor/mock_rp2040.py`:
  - `MockRP2040Device` (estado `SYS_STATE`, banco de registradores `0x00..0x53`, tratamento de `READ_REG`, `WRITE_REG`, `EXEC_CMD`) e `PtyRP2040Emulator` (thread em `/dev/pts/*`).
- `software-cm5/src/supervisor/daemon.py`:
  - `SupervisorDaemon` retrocompatível (`port`, `baudrate`, `is_running`), agregando `gpio`, `client`, `heartbeat_hz = 10.0`, `tick_heartbeat()`, `poll_link()`, `request_arm()`, `disarm()` e CLI `python -m supervisor.daemon --mock-pty`.
- `software-cm5/systemd/projeto3-supervisor.service`: unit `systemd` configurado para o usuário `projeto3-cm5`.
