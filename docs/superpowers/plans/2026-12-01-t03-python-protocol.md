# T03 (Python): Protocolo Binário CM5 ↔ RP2040 — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implementar em Python (`software-cm5/src/supervisor/protocol.py`) o codec binário UART (`0xAA 0x55`, `CRC-16/CCITT-FALSE`), parser incremental de stream e serialização tipada de registradores/comandos com cobertura completa de testes em `pytest`.

**Architecture:** Um único módulo focado `supervisor/protocol.py` consome os enums de `common/protocol_defs.py` (com fallback automático de `sys.path` para compatibilidade com o CI na raiz do repo) e expõe `crc16_ccitt`, `ProtocolFrame`, `FrameStreamParser` e helpers de registradores/comandos usando `struct` *little-endian* sem dependências externas.

**Tech Stack:** Python 3.11+, `struct`, `dataclasses`, `pytest`, `ruff`.

**Spec:** `docs/superpowers/specs/2026-12-01-t03-python-protocol-design.md`

## Global Constraints

- Compatibilidade com Python `>= 3.11` (`pyproject.toml` e `.github/workflows/ci.yml`).
- Zero dependências externas além da biblioteca padrão do Python e `common/protocol_defs.py`.
- Framing exatamente conforme Seção 5.1 de `REQUISITOS.md`: `SOF (0xAA 0x55)` + `MSG_TYPE (1B)` + `SEQ (1B)` + `REG_OR_CMD (1B)` + `LEN (1B, 0..64)` + `PAYLOAD (0..64B)` + `CRC16 (2B little-endian)`.
- CRC-16/CCITT-FALSE: polinômio `0x1021`, init `0xFFFF`, sobre `[MSG_TYPE .. PAYLOAD]`.
- `pytest` deve passar tanto em `software-cm5/` quanto da raiz com `pytest software-cm5/tests -v --cov=supervisor`.

## Review Focus

- Byte `0xAA` falso dentro de ruído seguido imediatamente de `0xAA 0x55` válido (ex.: `b"\xAA\xAA\x55..."`): o parser não pode pular o segundo `0xAA` e perder o quadro válido.
- Quadro corrompido (CRC inválido ou `LEN > 64`) seguido por quadro válido no mesmo `feed()`: o parser deve descartar o inválido, incrementar o contador de erro correspondente e ainda decodificar o quadro válido seguinte.
- Payload fragmentado byte a byte ou múltiplos quadros colados num único `feed()`: deve remontar todos sem perda.
- `ProtocolFrame.decode()` recebendo bytes extras após o quadro ou faltando bytes: deve falhar explicitamente com `FrameLengthError`/`ProtocolError`.
- Escrita/leitura de registradores vetoriais de 3 canais (ex.: `CH_BIAS_SET_V`) vs escalares (ex.: `OPT_VDARK_V`) com tipo ou quantidade errada de valores: deve levantar `ProtocolError` em vez de truncar ou aceitar silenciosamente.

---

### Task 1: CRC-16/CCITT-FALSE e `ProtocolFrame` (`encode` / `decode`)

**Files:**
- Create: `software-cm5/src/supervisor/protocol.py`
- Create: `software-cm5/tests/test_protocol.py`

**Interfaces:**
- Produces: `ProtocolError`, `CRCError`, `FrameLengthError`, `MAX_PAYLOAD_LEN = 64`, `crc16_ccitt(data: bytes) -> int`, `ProtocolFrame(msg_type, seq, reg_or_cmd, payload=b"")` com `.encode() -> bytes` e `@classmethod decode(cls, raw: bytes) -> ProtocolFrame`.

- [ ] **Step 1: Escrever testes falhando para CRC-16 e `ProtocolFrame` (`encode` / `decode`)**

Criar `software-cm5/tests/test_protocol.py` cobrindo:
- Vetor padrão `crc16_ccitt(b"123456789") == 0x29B1` e `crc16_ccitt(b"") == 0xFFFF`.
- `ProtocolFrame(MsgType.READ_REG, seq=7, reg_or_cmd=RegAddr.SYS_STATE, payload=b"").encode()` gera bytes começando com `0xAA 0x55`, `LEN=0`, e `decode()` reconstrói o quadro idêntico.
- `ProtocolFrame.decode()` rejeita SOF inválido (`ProtocolError`), tamanho incompatível ou `LEN > 64` (`FrameLengthError`), `MsgType` desconhecido (`ProtocolError`) e bit flip no header/payload/CRC (`CRCError`).
- `ProtocolFrame.encode()` rejeita `payload > 64` bytes (`FrameLengthError`) e `seq`/`reg_or_cmd` fora de `0..255` (`ProtocolError`).

- [ ] **Step 2: Rodar `pytest` e verificar falha por ausência de `supervisor.protocol`**

Run: `software-cm5/.venv/bin/pytest software-cm5/tests/test_protocol.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'supervisor.protocol'`).

- [ ] **Step 3: Implementar `crc16_ccitt`, exceções e `ProtocolFrame` em `software-cm5/src/supervisor/protocol.py`**

- [ ] **Step 4: Rodar `pytest` e confirmar que todos os testes da Task 1 passam**

Run: `software-cm5/.venv/bin/pytest software-cm5/tests/test_protocol.py -v`
Expected: PASS.

---

### Task 2: `FrameStreamParser` (fragmentação, ruído e ressincronização)

**Files:**
- Modify: `software-cm5/src/supervisor/protocol.py`
- Modify: `software-cm5/tests/test_protocol.py`

**Interfaces:**
- Consumes: `ProtocolFrame`, `crc16_ccitt`, `ProtocolError`, `CRCError`, `FrameLengthError`
- Produces: `FrameStreamParser` com `.feed(chunk: bytes) -> list[ProtocolFrame]`, `.reset() -> None`, propriedades/atributos `crc_errors: int`, `length_errors: int`, `unknown_type_errors: int`.

- [ ] **Step 1: Escrever testes falhando para `FrameStreamParser`**

Adicionar a `software-cm5/tests/test_protocol.py`:
- Quadro alimentado 1 byte por vez devolve lista vazia até o último byte e entrega o `ProtocolFrame` completo.
- Múltiplos quadros concatenados em um único `feed()` retornam todos na ordem.
- Ruído antes de SOF incluindo falso `0xAA` (`b"\x00\xAA\xAA\x55..."`) ressincroniza no `0xAA 0x55` real sem perder o quadro.
- Quadro com `LEN > 64` seguido de quadro válido incrementa `length_errors` e ainda entrega o quadro válido seguinte.
- Quadro com CRC corrompido seguido de quadro válido incrementa `crc_errors` e entrega o quadro válido seguinte.

- [ ] **Step 2: Rodar `pytest` e verificar falha (`ImportError` / `AttributeError`)**

- [ ] **Step 3: Implementar `FrameStreamParser` em `software-cm5/src/supervisor/protocol.py`**

- [ ] **Step 4: Rodar `pytest` e verificar tudo verde**

---

### Task 3: Serialização de Registradores (`0x00..0x53`) e Builders de Comandos

**Files:**
- Modify: `software-cm5/src/supervisor/protocol.py`
- Modify: `software-cm5/tests/test_protocol.py`

**Interfaces:**
- Consumes: `RegAddr`, `CmdId`, `MsgType`, `ProtocolFrame`, `ProtocolError`
- Produces: `REGISTER_SPECS`, `encode_register_value(reg, value) -> bytes`, `decode_register_value(reg, payload)`, `build_read_reg(seq, reg)`, `build_write_reg(seq, reg, value)`, `build_exec_cmd(seq, cmd, payload=b"")`.

- [ ] **Step 1: Escrever testes falhando para registradores e builders**

Adicionar a `software-cm5/tests/test_protocol.py`:
- Cobertura de todos os membros de `RegAddr` em `REGISTER_SPECS` (garante paridade com `common/protocol_defs.py`).
- Round-trip `encode_register_value` / `decode_register_value` para escalares (`SYS_FW_VERSION` `uint32`, `SYS_STATE` `uint8`, `SYS_FAULT_FLAGS` `uint16`, `OPT_VDARK_V` `float32`) e vetores 3 canais (`CH_MODE` `uint8[3]`, `CH_DAC_CODE` `uint16[3]`, `CH_BIAS_SET_V` `float32[3]`).
- Rejeição explícita (`ProtocolError`) para tamanho de payload errado, quantidade errada de elementos num vetor `[3]`, ou registrador desconhecido.
- Builders `build_read_reg`, `build_write_reg`, `build_exec_cmd` produzindo frames que passam por `encode()` → `FrameStreamParser.feed()` → `decode_register_value()`.

- [ ] **Step 2: Rodar `pytest` e verificar falha**

- [ ] **Step 3: Implementar `REGISTER_SPECS`, codecs de registradores e builders em `software-cm5/src/supervisor/protocol.py`**

- [ ] **Step 4: Verificação final (`pytest` na raiz como no CI, `pytest` em `software-cm5/`, e `ruff check`)**

Run:
- `software-cm5/.venv/bin/pytest software-cm5/tests -v --cov=supervisor`
- `(cd software-cm5 && .venv/bin/pytest -v)`
- `software-cm5/.venv/bin/ruff check software-cm5`
Expected: 100% PASS e zero warnings do ruff.
