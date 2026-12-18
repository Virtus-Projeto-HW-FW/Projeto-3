# T05 UART Bring-up CM5 ↔ RP2040 — Implementation Plan

**Goal:** Alinhar o lado Python ao ADR-001, implementar o codec binário e servidor dual-core UART0 em C no RP2040 com testes em host e compilar o `.uf2` para validação física com a CM5.

**Spec:** `docs/superpowers/specs/2026-12-14-t05-uart-bringup-design.md`

---

### Task 1: Alinhar `software-cm5/` ao `ADR-001` (TDD)
- [ ] Atualizar testes em `test_mock_rp2040.py`, `test_uart_client.py` e `test_daemon.py` para dither `(17.0, 42.0, 45.0)`, `timeout=0.05`, `retries=3`, `poll_interval=0.1` e deduplicação de `SEQ` no mock.
- [ ] Atualizar `mock_rp2040.py`, `uart_client.py` e `daemon.py`.
- [ ] Rodar `pytest` e `ruff check`.

### Task 2: Codec Binário C11 (`uart_protocol.h` / `uart_protocol.c`) com Testes Unitários em Host (TDD)
- [ ] Criar `firmware-rp2040/tests/test_uart_protocol.c` (CRC-16 `0x29B1`, framing, ressincronização com falso `0xAA`, registradores `0x00..0x53`, comandos `EXEC_CMD`, deduplicação `SEQ`).
- [ ] Compilar e verificar falha (RED).
- [ ] Implementar `firmware-rp2040/include/uart_protocol.h` e `firmware-rp2040/src/uart_protocol.c`.
- [ ] Compilar com `gcc -std=c11 -Wall -Wextra -Werror -Wdouble-promotion -fsingle-precision-constant` e validar 100% PASS (GREEN).

### Task 3: Firmware Dual-Core RP2040 (`CMakeLists.txt` + `main.c`) e Build `.uf2`
- [ ] Atualizar `firmware-rp2040/CMakeLists.txt` (`stdio_usb 1`, `stdio_uart 0`, `pico_multicore`, `hardware_watchdog`, `pico_bootrom`, `uart_protocol.c`).
- [ ] Atualizar `firmware-rp2040/src/main.c` com Core 1 (`UART0` RX/TX `GP0/GP1`, `FAULT_N` ISR `GP6`, `MCU_HEARTBEAT` 10 Hz `GP5`, watchdog 200 ms, timeout 300 ms, `CMD_ENTER_BOOTLOADER`) e Core 0 (`hw_init_safe`, tick counter 1 kHz).
- [ ] Compilar `.uf2` com `cmake --build build` e verificar 0 erros/warnings.
- [ ] Validar integração real na placa RP2040 ↔ CM5 via `/dev/ttyAMA0`.
