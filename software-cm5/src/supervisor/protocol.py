"""Codec binário do protocolo UART CM5 <-> RP2040."""

from __future__ import annotations

import struct
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

try:
    import protocol_defs
except ModuleNotFoundError:  # pragma: no cover - fallback para execucao fora de software-cm5/
    _common_dir = Path(__file__).resolve().parents[3] / "common"
    if str(_common_dir) not in sys.path:
        sys.path.insert(0, str(_common_dir))
    import protocol_defs

SOF_BYTES = bytes((protocol_defs.SOF_MSB, protocol_defs.SOF_LSB))
MAX_PAYLOAD_LEN = 64
_HEADER_STRUCT = struct.Struct("<BBBB")
_CRC_STRUCT = struct.Struct("<H")
_MIN_FRAME_LEN = 2 + _HEADER_STRUCT.size + _CRC_STRUCT.size  # SOF(2) + HDR(4) + CRC(2)


class ProtocolError(ValueError):
    """Erro base de violação ou formatação do protocolo UART."""


class CRCError(ProtocolError):
    """Falha na verificação do CRC-16/CCITT-FALSE do quadro."""


class FrameLengthError(ProtocolError):
    """Tamanho de quadro ou payload fora dos limites permitidos."""


def crc16_ccitt(data: bytes) -> int:
    """Calcula CRC-16/CCITT-FALSE (polinômio 0x1021, init 0xFFFF)."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def _parse_msg_type(value: int) -> protocol_defs.MsgType:
    try:
        return protocol_defs.MsgType(value)
    except ValueError as exc:
        raise ProtocolError(f"Tipo de mensagem desconhecido: 0x{value:02X}") from exc


@dataclass(frozen=True)
class ProtocolFrame:
    """Representação de um quadro binário do protocolo CM5 <-> RP2040."""

    msg_type: protocol_defs.MsgType | int
    seq: int
    reg_or_cmd: int
    payload: bytes = b""

    def encode(self) -> bytes:
        """Serializa o quadro com cabeçalho SOF (0xAA 0x55) e CRC-16."""
        msg_type = _parse_msg_type(int(self.msg_type))
        if not 0 <= self.seq <= 0xFF:
            raise ProtocolError(f"SEQ fora de faixa (0..255): {self.seq}")
        if not 0 <= self.reg_or_cmd <= 0xFF:
            raise ProtocolError(f"REG_OR_CMD fora de faixa (0..255): {self.reg_or_cmd}")
        payload_len = len(self.payload)
        if payload_len > MAX_PAYLOAD_LEN:
            raise FrameLengthError(
                f"Payload excede {MAX_PAYLOAD_LEN} bytes: {payload_len}"
            )

        body = _HEADER_STRUCT.pack(msg_type, self.seq, self.reg_or_cmd, payload_len) + self.payload
        crc = crc16_ccitt(body)
        return SOF_BYTES + body + _CRC_STRUCT.pack(crc)

    @classmethod
    def decode(cls, raw: bytes) -> ProtocolFrame:
        """Decodifica e valida exatamente um quadro binário completo."""
        if len(raw) < _MIN_FRAME_LEN:
            raise FrameLengthError(
                f"Quadro muito curto ({len(raw)} bytes < {_MIN_FRAME_LEN})"
            )
        if raw[:2] != SOF_BYTES:
            raise ProtocolError(f"SOF inválido: {raw[:2]!r}")

        msg_type_raw, seq, reg_or_cmd, payload_len = _HEADER_STRUCT.unpack_from(raw, 2)
        if payload_len > MAX_PAYLOAD_LEN:
            raise FrameLengthError(
                f"LEN excede {MAX_PAYLOAD_LEN} bytes: {payload_len}"
            )

        expected_len = _MIN_FRAME_LEN + payload_len
        if len(raw) != expected_len:
            raise FrameLengthError(
                f"Tamanho incompatível: esperado {expected_len} bytes, recebido {len(raw)}"
            )

        body = raw[2:-2]
        received_crc = _CRC_STRUCT.unpack_from(raw, len(raw) - 2)[0]
        computed_crc = crc16_ccitt(body)
        if received_crc != computed_crc:
            raise CRCError(
                f"CRC inválido: esperado 0x{computed_crc:04X}, recebido 0x{received_crc:04X}"
            )

        msg_type = _parse_msg_type(msg_type_raw)
        payload = raw[6 : 6 + payload_len]
        return cls(msg_type=msg_type, seq=seq, reg_or_cmd=reg_or_cmd, payload=payload)


class FrameStreamParser:
    """Parser incremental para fluxos UART fragmentados e sujeitos a ruído."""

    def __init__(self) -> None:
        self._buffer = bytearray()
        self.crc_errors = 0
        self.length_errors = 0
        self.unknown_type_errors = 0

    def reset(self) -> None:
        """Descarta bytes pendentes no buffer de recepção."""
        self._buffer.clear()

    def feed(self, chunk: bytes) -> list[ProtocolFrame]:
        """Alimenta o buffer com novos bytes e retorna todos os quadros válidos."""
        if not chunk:
            return []
        self._buffer.extend(chunk)
        frames: list[ProtocolFrame] = []

        while True:
            sof_idx = self._buffer.find(SOF_BYTES)
            if sof_idx < 0:
                if self._buffer.endswith(SOF_BYTES[:1]):
                    del self._buffer[:-1]
                else:
                    self._buffer.clear()
                break

            if sof_idx > 0:
                del self._buffer[:sof_idx]

            if len(self._buffer) < _MIN_FRAME_LEN:
                break

            payload_len = self._buffer[5]
            if payload_len > MAX_PAYLOAD_LEN:
                self.length_errors += 1
                del self._buffer[:2]
                continue

            total_len = _MIN_FRAME_LEN + payload_len
            if len(self._buffer) < total_len:
                break

            candidate = bytes(self._buffer[:total_len])
            try:
                frame = ProtocolFrame.decode(candidate)
            except CRCError:
                self.crc_errors += 1
                del self._buffer[:2]
                continue
            except ProtocolError:
                self.unknown_type_errors += 1
                del self._buffer[:2]
                continue

            del self._buffer[:total_len]
            frames.append(frame)

        return frames


RegisterValue = float | tuple[float, ...]

REGISTER_SPECS: dict[protocol_defs.RegAddr, tuple[str, int]] = {
    protocol_defs.RegAddr.SYS_FW_VERSION: ("I", 1),
    protocol_defs.RegAddr.SYS_UPTIME_MS: ("I", 1),
    protocol_defs.RegAddr.SYS_STATE: ("B", 1),
    protocol_defs.RegAddr.SYS_FAULT_FLAGS: ("H", 1),
    protocol_defs.RegAddr.SYS_GPIO_STATUS: ("B", 1),
    protocol_defs.RegAddr.OPT_PHOTO_V: ("f", 1),
    protocol_defs.RegAddr.OPT_VDARK_V: ("f", 1),
    protocol_defs.RegAddr.OPT_CURRENT_UA: ("f", 1),
    protocol_defs.RegAddr.OPT_POWER_UW: ("f", 1),
    protocol_defs.RegAddr.OPT_LOS_THRESH_UA: ("f", 1),
    protocol_defs.RegAddr.CH_MODE: ("B", 3),
    protocol_defs.RegAddr.CH_BIAS_SET_V: ("f", 3),
    protocol_defs.RegAddr.CH_BIAS_MON_V: ("f", 3),
    protocol_defs.RegAddr.CH_DAC_CODE: ("H", 3),
    protocol_defs.RegAddr.CH_LIMIT_MIN_V: ("f", 3),
    protocol_defs.RegAddr.CH_LIMIT_MAX_V: ("f", 3),
    protocol_defs.RegAddr.DITHER_EN: ("B", 3),
    protocol_defs.RegAddr.DITHER_FREQ_HZ: ("f", 3),
    protocol_defs.RegAddr.DITHER_AMP_V: ("f", 3),
    protocol_defs.RegAddr.DITHER_PHASE_DEG: ("f", 3),
    protocol_defs.RegAddr.DEMOD_ERR_1F: ("f", 3),
    protocol_defs.RegAddr.DEMOD_ERR_2F: ("f", 3),
    protocol_defs.RegAddr.CTRL_KP: ("f", 3),
    protocol_defs.RegAddr.CTRL_KI: ("f", 3),
    protocol_defs.RegAddr.CTRL_KD: ("f", 3),
    protocol_defs.RegAddr.CTRL_SLEW_V_S: ("f", 3),
}


def _get_register_struct(reg: protocol_defs.RegAddr | int) -> tuple[struct.Struct, int]:
    try:
        reg_addr = protocol_defs.RegAddr(int(reg))
    except ValueError as exc:
        raise ProtocolError(f"Registrador desconhecido: 0x{int(reg):02X}") from exc
    fmt_char, count = REGISTER_SPECS[reg_addr]
    return struct.Struct(f"<{count}{fmt_char}"), count


def encode_register_value(
    reg: protocol_defs.RegAddr | int,
    value: float | Sequence[float],
) -> bytes:
    """Serializa o valor escalar ou vetorial (3 canais) de um registrador em little-endian."""
    packer, count = _get_register_struct(reg)
    if count == 1:
        if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
            raise ProtocolError(f"Registrador 0x{int(reg):02X} espera valor escalar")
        try:
            return packer.pack(value)
        except struct.error as exc:
            raise ProtocolError(f"Valor inválido para registrador 0x{int(reg):02X}: {value!r}") from exc

    if not isinstance(value, Sequence) or isinstance(value, (str, bytes, bytearray)):
        raise ProtocolError(f"Registrador 0x{int(reg):02X} espera sequência de {count} itens")
    if len(value) != count:
        raise ProtocolError(
            f"Registrador 0x{int(reg):02X} espera {count} itens, recebeu {len(value)}"
        )
    try:
        return packer.pack(*value)
    except struct.error as exc:
        raise ProtocolError(f"Valores inválidos para registrador 0x{int(reg):02X}: {value!r}") from exc


def decode_register_value(
    reg: protocol_defs.RegAddr | int,
    payload: bytes,
) -> RegisterValue:
    """Desserializa o payload de resposta/escrita de um registrador."""
    packer, count = _get_register_struct(reg)
    if len(payload) != packer.size:
        raise ProtocolError(
            f"Payload do registrador 0x{int(reg):02X} deve ter {packer.size} bytes, recebeu {len(payload)}"
        )
    values = packer.unpack(payload)
    return values[0] if count == 1 else values


def build_read_reg(seq: int, reg: protocol_defs.RegAddr | int) -> ProtocolFrame:
    """Cria quadro READ_REG para o registrador informado."""
    _get_register_struct(reg)
    return ProtocolFrame(msg_type=protocol_defs.MsgType.READ_REG, seq=seq, reg_or_cmd=int(reg))


def build_write_reg(
    seq: int,
    reg: protocol_defs.RegAddr | int,
    value: float | Sequence[float],
) -> ProtocolFrame:
    """Cria quadro WRITE_REG serializando o valor conforme o tipo do registrador."""
    payload = encode_register_value(reg, value)
    return ProtocolFrame(
        msg_type=protocol_defs.MsgType.WRITE_REG,
        seq=seq,
        reg_or_cmd=int(reg),
        payload=payload,
    )


def build_exec_cmd(
    seq: int,
    cmd: protocol_defs.CmdId | int,
    payload: bytes = b"",
) -> ProtocolFrame:
    """Cria quadro EXEC_CMD validando o ID do comando."""
    try:
        cmd_id = protocol_defs.CmdId(int(cmd))
    except ValueError as exc:
        raise ProtocolError(f"Comando desconhecido: 0x{int(cmd):02X}") from exc
    return ProtocolFrame(
        msg_type=protocol_defs.MsgType.EXEC_CMD,
        seq=seq,
        reg_or_cmd=int(cmd_id),
        payload=payload,
    )
