import sys
from pathlib import Path

import pytest

common_path = Path(__file__).resolve().parents[2] / "common"
if str(common_path) not in sys.path:
    sys.path.insert(0, str(common_path))

from protocol_defs import CmdId, MsgType, RegAddr
from supervisor.protocol import (
    MAX_PAYLOAD_LEN,
    REGISTER_SPECS,
    CRCError,
    FrameLengthError,
    FrameStreamParser,
    ProtocolError,
    ProtocolFrame,
    build_exec_cmd,
    build_read_reg,
    build_write_reg,
    crc16_ccitt,
    decode_register_value,
    encode_register_value,
)


def test_crc16_ccitt_standard_vectors():
    assert crc16_ccitt(b"") == 0xFFFF
    assert crc16_ccitt(b"123456789") == 0x29B1


def test_protocol_frame_encode_decode_roundtrip():
    frame = ProtocolFrame(
        msg_type=MsgType.READ_REG,
        seq=7,
        reg_or_cmd=RegAddr.SYS_STATE,
        payload=b"",
    )
    raw = frame.encode()
    assert raw[:2] == b"\xAA\x55"
    assert len(raw) == 8

    decoded = ProtocolFrame.decode(raw)
    assert decoded == frame
    assert decoded.msg_type is MsgType.READ_REG


def test_protocol_frame_encode_with_payload_roundtrip():
    payload = b"\x01\x02\x03\x04"
    frame = ProtocolFrame(
        msg_type=MsgType.WRITE_REG,
        seq=255,
        reg_or_cmd=RegAddr.CH_BIAS_SET_V,
        payload=payload,
    )
    raw = frame.encode()
    assert len(raw) == 8 + len(payload)
    assert ProtocolFrame.decode(raw) == frame


def test_protocol_frame_encode_validation():
    with pytest.raises(FrameLengthError):
        ProtocolFrame(
            msg_type=MsgType.WRITE_REG,
            seq=0,
            reg_or_cmd=RegAddr.SYS_STATE,
            payload=b"\x00" * (MAX_PAYLOAD_LEN + 1),
        ).encode()

    with pytest.raises(ProtocolError):
        ProtocolFrame(
            msg_type=MsgType.EXEC_CMD,
            seq=256,
            reg_or_cmd=CmdId.ARM_RELAYS,
        ).encode()

    with pytest.raises(ProtocolError):
        ProtocolFrame(
            msg_type=0x7F,
            seq=1,
            reg_or_cmd=0x00,
        ).encode()


def test_protocol_frame_decode_rejects_corrupted_and_malformed_frames():
    valid = ProtocolFrame(
        msg_type=MsgType.EXEC_CMD,
        seq=42,
        reg_or_cmd=CmdId.ARM_RELAYS,
        payload=b"\x10\x20",
    ).encode()

    # Invalid SOF
    with pytest.raises(ProtocolError):
        ProtocolFrame.decode(b"\x00\x55" + valid[2:])

    # Bit flip in payload -> CRCError
    corrupted_payload = bytearray(valid)
    corrupted_payload[6] ^= 0x01
    with pytest.raises(CRCError):
        ProtocolFrame.decode(bytes(corrupted_payload))

    # Bit flip in CRC -> CRCError
    corrupted_crc = bytearray(valid)
    corrupted_crc[-1] ^= 0x80
    with pytest.raises(CRCError):
        ProtocolFrame.decode(bytes(corrupted_crc))

    # Truncated / trailing bytes -> FrameLengthError
    with pytest.raises(FrameLengthError):
        ProtocolFrame.decode(valid[:-1])
    with pytest.raises(FrameLengthError):
        ProtocolFrame.decode(valid + b"\x00")

    # Unknown MsgType -> ProtocolError (with valid CRC)
    bad_type = bytearray(valid)
    bad_type[2] = 0x7E
    crc = crc16_ccitt(bytes(bad_type[2:-2]))
    bad_type[-2:] = crc.to_bytes(2, "little")
    with pytest.raises(ProtocolError):
        ProtocolFrame.decode(bytes(bad_type))


def test_stream_parser_byte_by_byte_and_concatenated():
    f1 = ProtocolFrame(MsgType.READ_REG, seq=1, reg_or_cmd=RegAddr.SYS_UPTIME_MS)
    f2 = ProtocolFrame(MsgType.WRITE_REG, seq=2, reg_or_cmd=RegAddr.OPT_VDARK_V, payload=b"\x01\x02\x03\x04")

    parser = FrameStreamParser()
    out: list[ProtocolFrame] = []
    for byte in f1.encode():
        out.extend(parser.feed(bytes([byte])))
    assert out == [f1]

    assert parser.feed(f1.encode() + f2.encode()) == [f1, f2]


def test_stream_parser_resyncs_on_false_sof_and_noise():
    valid = ProtocolFrame(MsgType.CMD_ACK, seq=9, reg_or_cmd=CmdId.ARM_RELAYS)
    parser = FrameStreamParser()

    # Noise includes 0xAA right before real 0xAA 0x55
    stream = b"\x00\xFF\xAA" + valid.encode() + b"\xAA"
    assert parser.feed(stream) == [valid]

    parser.reset()
    assert parser.feed(valid.encode()) == [valid]


def test_stream_parser_discards_corrupted_crc_and_bad_len_and_recovers():
    good = ProtocolFrame(MsgType.TELEMETRY_STREAM, seq=10, reg_or_cmd=0x00, payload=b"\xDE\xAD")
    bad_crc = bytearray(good.encode())
    bad_crc[6] ^= 0xFF

    # Bad length (> 64): SOF + header with LEN=65 + trailing good frame
    bad_len = b"\xAA\x55\x01\x03\x00\x41"

    # Unknown msg_type with valid CRC
    raw_unknown = bytearray(good.encode())
    raw_unknown[2] = 0x7A
    raw_unknown[-2:] = crc16_ccitt(bytes(raw_unknown[2:-2])).to_bytes(2, "little")

    parser = FrameStreamParser()
    frames = parser.feed(bytes(bad_crc) + bad_len + bytes(raw_unknown) + good.encode())

    assert frames == [good]
    assert parser.crc_errors == 1
    assert parser.length_errors == 1
    assert parser.unknown_type_errors == 1


def test_register_specs_cover_all_reg_addr_members():
    assert set(REGISTER_SPECS.keys()) == set(RegAddr)


def test_register_encode_decode_scalars_and_vectors():
    assert decode_register_value(
        RegAddr.SYS_FW_VERSION,
        encode_register_value(RegAddr.SYS_FW_VERSION, 0x00010203),
    ) == 0x00010203
    assert decode_register_value(
        RegAddr.SYS_STATE,
        encode_register_value(RegAddr.SYS_STATE, 5),
    ) == 5
    assert decode_register_value(
        RegAddr.SYS_FAULT_FLAGS,
        encode_register_value(RegAddr.SYS_FAULT_FLAGS, 0x0201),
    ) == 0x0201

    vdark = decode_register_value(
        RegAddr.OPT_VDARK_V,
        encode_register_value(RegAddr.OPT_VDARK_V, 0.2478),
    )
    assert isinstance(vdark, float)
    assert vdark == pytest.approx(0.2478, rel=1e-6)

    bias = decode_register_value(
        RegAddr.CH_BIAS_SET_V,
        encode_register_value(RegAddr.CH_BIAS_SET_V, (-2.5, 0.0, 3.75)),
    )
    assert isinstance(bias, tuple)
    assert bias == pytest.approx((-2.5, 0.0, 3.75), rel=1e-6)

    dac_codes = decode_register_value(
        RegAddr.CH_DAC_CODE,
        encode_register_value(RegAddr.CH_DAC_CODE, [1000, 32768, 60000]),
    )
    assert dac_codes == (1000, 32768, 60000)


def test_register_encode_decode_rejects_invalid_inputs():
    with pytest.raises(ProtocolError):
        encode_register_value(RegAddr.CH_BIAS_SET_V, 1.0)  # scalar instead of 3-tuple

    with pytest.raises(ProtocolError):
        encode_register_value(RegAddr.CH_BIAS_SET_V, (1.0, 2.0))  # wrong length

    with pytest.raises(ProtocolError):
        encode_register_value(RegAddr.OPT_VDARK_V, (0.1, 0.2, 0.3))  # tuple instead of scalar

    with pytest.raises(ProtocolError):
        decode_register_value(RegAddr.OPT_VDARK_V, b"\x00\x00")  # wrong payload size

    with pytest.raises(ProtocolError):
        encode_register_value(0xFE, 1)  # unknown register


def test_command_builders_end_to_end_through_stream_parser():
    read_frame = build_read_reg(seq=11, reg=RegAddr.OPT_PHOTO_V)
    write_frame = build_write_reg(seq=12, reg=RegAddr.DITHER_FREQ_HZ, value=(17.0, 23.0, 29.0))
    cmd_frame = build_exec_cmd(seq=13, cmd=CmdId.START_SWEEP, payload=b"\x01")

    parser = FrameStreamParser()
    parsed = parser.feed(read_frame.encode() + write_frame.encode() + cmd_frame.encode())

    assert parsed == [read_frame, write_frame, cmd_frame]
    assert decode_register_value(RegAddr.DITHER_FREQ_HZ, parsed[1].payload) == pytest.approx(
        (17.0, 23.0, 29.0), rel=1e-6
    )
