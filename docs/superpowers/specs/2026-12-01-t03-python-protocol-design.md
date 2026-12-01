# Especificação Curta de Design — T03 (Lado Python): Protocolo CM5 ↔ RP2040

- **Data:** 2026-12-01
- **Task:** `T03` (Escopo Python para o CM5; lado C em `common/` postergado para alinhamento com Responsável B)
- **Status:** Aprovado

---

## 1. Intenção e Escopo

Implementar no pacote `supervisor` (`software-cm5/`) a camada de protocolo binário UART entre CM5 e RP2040 definida na Seção 5 de `Projeto 3 - FW/docs/REQUISITOS.md`, permitindo empacotamento, validação por CRC-16, ressincronização de stream serial com ruído/fragmentação e serialização tipada de todos os registradores (`0x00..0x53`) e comandos (`0x01..0x09`).

**Fora de escopo:**
- Implementação em C (`common/`) e testes Unity/host em C (a alinhar com o colega de firmware RP2040).
- Parser CLI ASCII (`STATUS?`, `ARM 1`), que pertence ao servidor UART no RP2040.
- Driver serial físico (`/dev/ttyAMA0`) e modo `--mock-pty` (pertencem à `T06`).

---

## 2. Abordagens Consideradas

1. **Abordagem A (Escolhida): `software-cm5/src/supervisor/protocol.py` consumindo `common/protocol_defs.py`.**
   - Instala diretamente via `pip install -e "./software-cm5[dev]"`, entra na cobertura `--cov=supervisor` do CI e prepara a importação direta para `T06`.
   - Mantém `common/` apenas com os contratos de constantes compartilhadas C/Python.
2. **Abordagem B (Descartada): `common/protocol_codec.py`.**
   - Fica fora de `software-cm5/src/`, exigindo alterações no empacotamento (`pyproject.toml`) e no workflow de CI para inclusão e medição de cobertura.

---

## 3. Design Técnico

- **Formato do Quadro (`little-endian`):**
  `[SOF: 0xAA 0x55] [MSG_TYPE: 1B] [SEQ: 1B] [REG_OR_CMD: 1B] [LEN: 1B (0..64)] [PAYLOAD: N bytes] [CRC16: 2B]`
- **CRC-16/CCITT-FALSE:** polinômio `0x1021`, valor inicial `0xFFFF`, calculado sobre `[MSG_TYPE .. PAYLOAD]`.
- **Componentes em `software-cm5/src/supervisor/protocol.py`:**
  - Exceções: `ProtocolError`, `CRCError`, `FrameLengthError`.
  - `crc16_ccitt(data: bytes) -> int`.
  - `ProtocolFrame(msg_type, seq, reg_or_cmd, payload=b"")` com `encode()` e `decode(raw)`.
  - `FrameStreamParser` com `feed(chunk: bytes) -> list[ProtocolFrame]` e contadores `crc_errors`, `length_errors` e `unknown_type_errors`, ressincronizando após lixo ou falhas de CRC/tamanho.
  - `REGISTER_SPECS` cobrindo todos os registradores de `RegAddr` (`uint8`, `uint16`, `uint32`, `float32`, escalar ou 3 canais `[I, Q, PHI]`), com `encode_register_value`, `decode_register_value` e builders `build_read_reg`, `build_write_reg` e `build_exec_cmd`.
- **Compatibilidade:** Python >= 3.11; deve funcionar tanto executando `pytest` em `software-cm5/` quanto `pytest software-cm5/tests -v --cov=supervisor` a partir da raiz (como no CI).
