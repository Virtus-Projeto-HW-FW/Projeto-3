#include <assert.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "uart_protocol.h"

static void test_crc16_vectors(void) {
    const uint8_t sample[] = "123456789";
    assert(proto_crc16_ccitt(NULL, 0) == 0xFFFFu);
    assert(proto_crc16_ccitt(sample, 9) == 0x29B1u);
}

static void test_frame_encode_and_stream_parser(void) {
    proto_frame_t req = {
        .msg_type = MSG_WRITE_REG,
        .seq = 42,
        .reg_or_cmd = REG_CH_BIAS_SET_V,
        .len = 4,
        .payload = {0x01, 0x02, 0x03, 0x04},
    };
    uint8_t wire[PROTO_MAX_FRAME_LEN];
    size_t wire_len = proto_encode_frame(&req, wire, sizeof(wire));
    assert(wire_len == 12);
    assert(wire[0] == SOF_MSB && wire[1] == SOF_LSB);

    proto_parser_t parser;
    proto_parser_init(&parser);

    /* Noise including false 0xAA followed by valid frame */
    proto_frame_t out;
    assert(!proto_parser_feed_byte(&parser, 0x00, &out));
    assert(!proto_parser_feed_byte(&parser, 0xAA, &out));

    bool got = false;
    for (size_t i = 0; i < wire_len; ++i) {
        if (proto_parser_feed_byte(&parser, wire[i], &out)) {
            got = true;
            assert(i == wire_len - 1);
        }
    }
    assert(got);
    assert(out.msg_type == req.msg_type);
    assert(out.seq == req.seq);
    assert(out.reg_or_cmd == req.reg_or_cmd);
    assert(out.len == req.len);
    assert(memcmp(out.payload, req.payload, req.len) == 0);

    /* Corrupted CRC -> rejected, then recovers on valid frame */
    wire[6] ^= 0x01u;
    for (size_t i = 0; i < wire_len; ++i) {
        assert(!proto_parser_feed_byte(&parser, wire[i], &out));
    }
    assert(parser.crc_errors == 1);

    wire[6] ^= 0x01u;
    got = false;
    for (size_t i = 0; i < wire_len; ++i) {
        if (proto_parser_feed_byte(&parser, wire[i], &out)) {
            got = true;
        }
    }
    assert(got);

    /* Invalid LEN > 64 -> length error and resync */
    const uint8_t bad_len[] = {SOF_MSB, SOF_LSB, MSG_READ_REG, 1, REG_SYS_STATE, 65};
    for (size_t i = 0; i < sizeof(bad_len); ++i) {
        assert(!proto_parser_feed_byte(&parser, bad_len[i], &out));
    }
    assert(parser.length_errors == 1);
}

static void test_device_registers_commands_and_seq_dedup(void) {
    proto_device_t dev;
    proto_device_init(&dev);
    dev.fault_n = true;
    dev.arm_request = false;

    proto_frame_t req = {0};
    proto_frame_t resp = {0};

    /* Read default DITHER_FREQ_HZ -> (17, 42, 45) */
    req.msg_type = MSG_READ_REG;
    req.seq = 1;
    req.reg_or_cmd = REG_DITHER_FREQ_HZ;
    req.len = 0;
    proto_device_handle_frame(&dev, &req, &resp);
    assert(resp.msg_type == MSG_READ_RESP);
    assert(resp.len == 12);
    float freqs[3];
    memcpy(freqs, resp.payload, 12);
    assert(fabsf(freqs[0] - 17.0f) < 1e-5f);
    assert(fabsf(freqs[1] - 42.0f) < 1e-5f);
    assert(fabsf(freqs[2] - 45.0f) < 1e-5f);

    /* Write CH_BIAS_SET_V and read back */
    const float target_bias[3] = {-1.25f, 0.0f, 2.5f};
    req.msg_type = MSG_WRITE_REG;
    req.seq = 2;
    req.reg_or_cmd = REG_CH_BIAS_SET_V;
    req.len = 12;
    memcpy(req.payload, target_bias, 12);
    proto_device_handle_frame(&dev, &req, &resp);
    assert(resp.msg_type == MSG_WRITE_ACK);

    req.msg_type = MSG_READ_REG;
    req.seq = 3;
    req.len = 0;
    proto_device_handle_frame(&dev, &req, &resp);
    float read_bias[3];
    memcpy(read_bias, resp.payload, 12);
    assert(fabsf(read_bias[0] - (-1.25f)) < 1e-5f);
    assert(fabsf(read_bias[2] - 2.5f) < 1e-5f);

    /* Write read-only SYS_STATE -> ERROR_NACK */
    req.msg_type = MSG_WRITE_REG;
    req.seq = 4;
    req.reg_or_cmd = REG_SYS_STATE;
    req.len = 1;
    req.payload[0] = SYS_STATE_TRACKING;
    proto_device_handle_frame(&dev, &req, &resp);
    assert(resp.msg_type == MSG_ERROR_NACK);

    /* ARM_RELAYS without arm_request -> ERROR_NACK */
    req.msg_type = MSG_EXEC_CMD;
    req.seq = 5;
    req.reg_or_cmd = CMD_ARM_RELAYS;
    req.len = 0;
    proto_device_handle_frame(&dev, &req, &resp);
    assert(resp.msg_type == MSG_ERROR_NACK);

    /* ARM_RELAYS with arm_request -> CMD_ACK + SEQ dedup replay */
    dev.arm_request = true;
    req.seq = 6;
    proto_device_handle_frame(&dev, &req, &resp);
    assert(resp.msg_type == MSG_CMD_ACK);
    assert(dev.state == SYS_STATE_ARMED_MANUAL);
    assert(dev.mcu_arm == true);

    dev.arm_request = false; /* would fail if re-executed */
    proto_device_handle_frame(&dev, &req, &resp);
    assert(resp.msg_type == MSG_CMD_ACK);

    /* ENTER_BOOTLOADER rejected while armed */
    req.seq = 7;
    req.reg_or_cmd = CMD_ENTER_BOOTLOADER;
    proto_device_handle_frame(&dev, &req, &resp);
    assert(resp.msg_type == MSG_ERROR_NACK);
    assert(!dev.bootloader_requested);

    /* DISARM_SAFE then ENTER_BOOTLOADER succeeds */
    req.seq = 8;
    req.reg_or_cmd = CMD_DISARM_SAFE;
    proto_device_handle_frame(&dev, &req, &resp);
    assert(resp.msg_type == MSG_CMD_ACK);
    assert(dev.state == SYS_STATE_IDLE_SAFE);
    assert(dev.mcu_arm == false);

    req.seq = 9;
    req.reg_or_cmd = CMD_ENTER_BOOTLOADER;
    proto_device_handle_frame(&dev, &req, &resp);
    assert(resp.msg_type == MSG_CMD_ACK);
    assert(dev.bootloader_requested);
}

int main(void) {
    test_crc16_vectors();
    test_frame_encode_and_stream_parser();
    test_device_registers_commands_and_seq_dedup();
    printf("All C uart_protocol host tests passed!\n");
    return 0;
}
