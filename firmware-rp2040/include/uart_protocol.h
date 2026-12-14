#ifndef UART_PROTOCOL_H
#define UART_PROTOCOL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "protocol_defs.h"

#define PROTO_MAX_PAYLOAD_LEN 64u
#define PROTO_MIN_FRAME_LEN   8u
#define PROTO_MAX_FRAME_LEN   (PROTO_MIN_FRAME_LEN + PROTO_MAX_PAYLOAD_LEN)

typedef struct {
    uint8_t msg_type;
    uint8_t seq;
    uint8_t reg_or_cmd;
    uint8_t len;
    uint8_t payload[PROTO_MAX_PAYLOAD_LEN];
} proto_frame_t;

typedef enum {
    PROTO_WAIT_SOF0 = 0,
    PROTO_WAIT_SOF1,
    PROTO_READ_HEADER,
    PROTO_READ_PAYLOAD_CRC,
} proto_parse_state_t;

typedef struct {
    proto_parse_state_t state;
    uint8_t buf[PROTO_MAX_FRAME_LEN];
    size_t pos;
    size_t expected_len;
    uint32_t crc_errors;
    uint32_t length_errors;
    uint32_t unknown_type_errors;
} proto_parser_t;

typedef struct {
    uint32_t fw_version;
    uint32_t uptime_ms;
    sys_state_t state;
    uint16_t fault_flags;
    bool mcu_arm;
    bool fault_n;
    bool arm_request;
    bool sim_mode_active;
    bool bootloader_requested;

    float opt_photo_v;
    float opt_vdark_v;
    float opt_current_ua;
    float opt_power_uw;
    float opt_los_thresh_ua;

    uint8_t ch_mode[3];
    float ch_bias_set_v[3];
    float ch_bias_mon_v[3];
    uint16_t ch_dac_code[3];
    float ch_limit_min_v[3];
    float ch_limit_max_v[3];

    uint8_t dither_en[3];
    float dither_freq_hz[3];
    float dither_amp_v[3];
    float dither_phase_deg[3];

    float demod_err_1f[3];
    float demod_err_2f[3];

    float ctrl_kp[3];
    float ctrl_ki[3];
    float ctrl_kd[3];
    float ctrl_slew_v_s[3];

    bool has_last_req;
    proto_frame_t last_req;
    proto_frame_t last_resp;
} proto_device_t;

uint16_t proto_crc16_ccitt(const uint8_t *data, size_t len);
size_t proto_encode_frame(const proto_frame_t *frame, uint8_t *out_buf, size_t max_len);

void proto_parser_init(proto_parser_t *parser);
bool proto_parser_feed_byte(proto_parser_t *parser, uint8_t byte, proto_frame_t *out_frame);

void proto_device_init(proto_device_t *dev);
void proto_device_handle_frame(
    proto_device_t *dev,
    const proto_frame_t *req,
    proto_frame_t *resp
);

#endif /* UART_PROTOCOL_H */
