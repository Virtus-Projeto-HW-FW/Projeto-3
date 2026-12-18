# Especificação Curta — T03(C) + T04/T05(Mínimo) + Alinhamento ADR-001 (Bring-up CM5 ↔ RP2040)

- **Data:** 2026-12-14
- **Branch:** `feat/t05-uart-bringup`
- **Status:** Em execução (`/goal`)

---

## 1. Objetivo

Estabelecer comunicação serial binária real (`UART0` `115200 8N1`, `GP0/GP1` ↔ `GPIO14/15`) entre a CM5 e a Raspberry Pi Pico (RP2040) alinhada às decisões do `ADR-001`:

1. **Lado CM5 (`software-cm5/`):** atualizar frequências padrão de dither (`17 / 42 / 45 Hz`), keep-alive `100 ms` (`poll_interval = 0.1`), timeout de ACK `50 ms` com `3` tentativas e deduplicação por `SEQ` no `mock_rp2040.py`.
2. **Lado RP2040 (`firmware-rp2040/`):**
   - Implementar codec binário C11 portável (`uart_protocol.h/.c`) espelhando `common/include/protocol_defs.h` (`0xAA 0x55`, `CRC-16/CCITT-FALSE`, banco de registradores `0x00..0x53`, comandos `EXEC_CMD`, deduplicação por `SEQ`).
   - Migrar `stdio` para USB (`pico_enable_stdio_usb 1`, `pico_enable_stdio_uart 0`) no `CMakeLists.txt`.
   - Executar no **Core 1** o servidor `UART0`, monitoramento `FAULT_N` (`GP6` ISR), `ARM_REQUEST` (`GP7`), `MCU_HEARTBEAT` (`GP5`, `10 Hz`), timeout de comunicação (`300 ms`) e watchdog interno (`200 ms`) condicionado ao avanço do **Core 0**.
   - Gerar `firmware_rp2040.uf2` validado e testar em bancada física CM5 ↔ RP2040.
