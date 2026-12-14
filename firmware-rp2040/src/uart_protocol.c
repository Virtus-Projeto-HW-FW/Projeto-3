#include "uart_protocol.h"

#include <string.h>

static bool is_valid_msg_type(uint8_t t) {
    switch (t) {
        case MSG_READ_REG:
        case MSG_WRITE_REG:
        case MSG_EXEC_CMD:
        case MSG_READ_RESP:
        case MSG_WRITE_ACK:
        case MSG_CMD_ACK:
        case MSG_TELEMETRY_STREAM:
        case MSG_ERROR_NACK:
        case MSG_ASYNC_ALARM:
            return true;
        default:
            return false;
    }
}

static void write_u16_le(uint8_t *dst, uint16_t v) {
    dst[0] = (uint8_t)(v & 0xFFu);
    dst[1] = (uint8_t)((v >> 8) & 0xFFu);
}

static void write_u32_le(uint8_t *dst, uint32_t v) {
    dst[0] = (uint8_t)(v & 0xFFu);
    dst[1] = (uint8_t)((v >> 8) & 0xFFu);
    dst[2] = (uint8_t)((v >> 16) & 0xFFu);
    dst[3] = (uint8_t)((v >> 24) & 0xFFu);
}

static void write_f32_le(uint8_t *dst, float v) {
    uint32_t raw = 0;
    memcpy(&raw, &v, sizeof(raw));
    write_u32_le(dst, raw);
}

static float read_f32_le(const uint8_t *src) {
    uint32_t raw = (uint32_t)src[0]
        | ((uint32_t)src[1] << 8)
        | ((uint32_t)src[2] << 16)
        | ((uint32_t)src[3] << 24);
    float v = 0.0f;
    memcpy(&v, &raw, sizeof(v));
    return v;
}

uint16_t proto_crc16_ccitt(const uint8_t *data, size_t len) {
    uint16_t crc = 0xFFFFu;
    if (data == NULL) {
        return crc;
    }
    for (size_t i = 0; i < len; ++i) {
        crc ^= (uint16_t)data[i] << 8;
        for (int b = 0; b < 8; ++b) {
            if ((crc & 0x8000u) != 0u) {
                crc = (uint16_t)(((crc << 1) ^ 0x1021u) & 0xFFFFu);
            } else {
                crc = (uint16_t)((crc << 1) & 0xFFFFu);
            }
        }
    }
    return crc;
}

size_t proto_encode_frame(const proto_frame_t *frame, uint8_t *out_buf, size_t max_len) {
    if (frame == NULL || out_buf == NULL) {
        return 0u;
    }
    if (!is_valid_msg_type(frame->msg_type) || frame->len > PROTO_MAX_PAYLOAD_LEN) {
        return 0u;
    }
    size_t total = PROTO_MIN_FRAME_LEN + (size_t)frame->len;
    if (max_len < total) {
        return 0u;
    }

    out_buf[0] = SOF_MSB;
    out_buf[1] = SOF_LSB;
    out_buf[2] = frame->msg_type;
    out_buf[3] = frame->seq;
    out_buf[4] = frame->reg_or_cmd;
    out_buf[5] = frame->len;
    if (frame->len > 0u) {
        memcpy(&out_buf[6], frame->payload, frame->len);
    }
    uint16_t crc = proto_crc16_ccitt(&out_buf[2], (size_t)4u + frame->len);
    write_u16_le(&out_buf[6u + frame->len], crc);
    return total;
}

void proto_parser_init(proto_parser_t *parser) {
    if (parser == NULL) {
        return;
    }
    memset(parser, 0, sizeof(*parser));
    parser->state = PROTO_WAIT_SOF0;
}

static void parser_resync(proto_parser_t *parser) {
    /* Varre a partir do indice 1 caso haja um 0xAA 0x55 dentro dos bytes descartados */
    for (size_t i = 1; i + 1 < parser->pos; ++i) {
        if (parser->buf[i] == SOF_MSB && parser->buf[i + 1] == SOF_LSB) {
            size_t rem = parser->pos - i;
            memmove(parser->buf, &parser->buf[i], rem);
            parser->pos = rem;
            if (rem < 6u) {
                parser->state = PROTO_READ_HEADER;
                return;
            }
            uint8_t plen = parser->buf[5];
            if (plen > PROTO_MAX_PAYLOAD_LEN) {
                parser->length_errors++;
                continue;
            }
            parser->expected_len = PROTO_MIN_FRAME_LEN + (size_t)plen;
            parser->state = PROTO_READ_PAYLOAD_CRC;
            return;
        }
    }
    if (parser->pos > 1u && parser->buf[parser->pos - 1u] == SOF_MSB) {
        parser->buf[0] = SOF_MSB;
        parser->pos = 1u;
        parser->state = PROTO_WAIT_SOF1;
    } else {
        parser->pos = 0u;
        parser->state = PROTO_WAIT_SOF0;
    }
}

bool proto_parser_feed_byte(proto_parser_t *parser, uint8_t byte, proto_frame_t *out_frame) {
    if (parser == NULL || out_frame == NULL) {
        return false;
    }

    switch (parser->state) {
        case PROTO_WAIT_SOF0:
            if (byte == SOF_MSB) {
                parser->buf[0] = byte;
                parser->pos = 1u;
                parser->state = PROTO_WAIT_SOF1;
            }
            return false;

        case PROTO_WAIT_SOF1:
            if (byte == SOF_LSB) {
                parser->buf[1] = byte;
                parser->pos = 2u;
                parser->state = PROTO_READ_HEADER;
            } else if (byte == SOF_MSB) {
                parser->buf[0] = byte;
                parser->pos = 1u;
            } else {
                parser->pos = 0u;
                parser->state = PROTO_WAIT_SOF0;
            }
            return false;

        case PROTO_READ_HEADER:
            parser->buf[parser->pos++] = byte;
            if (parser->pos < 6u) {
                return false;
            }
            {
                uint8_t plen = parser->buf[5];
                if (plen > PROTO_MAX_PAYLOAD_LEN) {
                    parser->length_errors++;
                    parser_resync(parser);
                    return false;
                }
                parser->expected_len = PROTO_MIN_FRAME_LEN + (size_t)plen;
                parser->state = PROTO_READ_PAYLOAD_CRC;
            }
            return false;

        case PROTO_READ_PAYLOAD_CRC:
            parser->buf[parser->pos++] = byte;
            if (parser->pos < parser->expected_len) {
                return false;
            }
            {
                uint8_t plen = parser->buf[5];
                uint16_t rx_crc = (uint16_t)parser->buf[parser->expected_len - 2u]
                    | ((uint16_t)parser->buf[parser->expected_len - 1u] << 8);
                uint16_t calc_crc = proto_crc16_ccitt(&parser->buf[2], (size_t)4u + plen);
                if (rx_crc != calc_crc) {
                    parser->crc_errors++;
                    parser_resync(parser);
                    return false;
                }
                if (!is_valid_msg_type(parser->buf[2])) {
                    parser->unknown_type_errors++;
                    parser_resync(parser);
                    return false;
                }
                out_frame->msg_type = parser->buf[2];
                out_frame->seq = parser->buf[3];
                out_frame->reg_or_cmd = parser->buf[4];
                out_frame->len = plen;
                if (plen > 0u) {
                    memcpy(out_frame->payload, &parser->buf[6], plen);
                }
                parser->pos = 0u;
                parser->state = PROTO_WAIT_SOF0;
                return true;
            }
    }
    return false;
}

void proto_device_init(proto_device_t *dev) {
    if (dev == NULL) {
        return;
    }
    memset(dev, 0, sizeof(*dev));
    dev->fw_version = 0x00010000u;
    dev->state = SYS_STATE_IDLE_SAFE;
    dev->opt_photo_v = 0.2478f;
    dev->opt_vdark_v = 0.2478f;
    dev->opt_los_thresh_ua = 0.2f;

    const float default_freqs[3] = {17.0f, 42.0f, 45.0f};
    const float default_phases[3] = {-5.77f, -14.0f, -15.0f};
    for (int i = 0; i < 3; ++i) {
        dev->ch_dac_code[i] = 32768u;
        dev->ch_limit_min_v[i] = -5.0f;
        dev->ch_limit_max_v[i] = 5.0f;
        dev->dither_freq_hz[i] = default_freqs[i];
        dev->dither_amp_v[i] = 0.02f;
        dev->dither_phase_deg[i] = default_phases[i];
        dev->ctrl_kp[i] = 0.5f;
        dev->ctrl_ki[i] = 2.0f;
        dev->ctrl_kd[i] = 0.0f;
        dev->ctrl_slew_v_s[i] = 1.0f;
    }
}

static void make_nack(proto_frame_t *resp, uint8_t seq, uint8_t reg_or_cmd, uint8_t code) {
    resp->msg_type = MSG_ERROR_NACK;
    resp->seq = seq;
    resp->reg_or_cmd = reg_or_cmd;
    resp->len = 1u;
    resp->payload[0] = code;
}

static uint8_t gpio_status_byte(const proto_device_t *dev) {
    uint8_t s = 0u;
    if (dev->mcu_arm) {
        s |= 0x01u;
    }
    if (dev->fault_n) {
        s |= 0x02u;
    }
    if (dev->arm_request) {
        s |= 0x04u;
    }
    if (dev->sim_mode_active) {
        s |= 0x08u;
    }
    return s;
}

static void handle_read_reg(const proto_device_t *dev, const proto_frame_t *req, proto_frame_t *resp) {
    resp->msg_type = MSG_READ_RESP;
    resp->seq = req->seq;
    resp->reg_or_cmd = req->reg_or_cmd;

    switch (req->reg_or_cmd) {
        case REG_SYS_FW_VERSION:
            resp->len = 4u;
            write_u32_le(resp->payload, dev->fw_version);
            return;
        case REG_SYS_UPTIME_MS:
            resp->len = 4u;
            write_u32_le(resp->payload, dev->uptime_ms);
            return;
        case REG_SYS_STATE:
            resp->len = 1u;
            resp->payload[0] = (uint8_t)dev->state;
            return;
        case REG_SYS_FAULT_FLAGS:
            resp->len = 2u;
            write_u16_le(resp->payload, dev->fault_flags);
            return;
        case REG_SYS_GPIO_STATUS:
            resp->len = 1u;
            resp->payload[0] = gpio_status_byte(dev);
            return;
        case REG_OPT_PHOTO_V:
            resp->len = 4u;
            write_f32_le(resp->payload, dev->opt_photo_v);
            return;
        case REG_OPT_VDARK_V:
            resp->len = 4u;
            write_f32_le(resp->payload, dev->opt_vdark_v);
            return;
        case REG_OPT_CURRENT_UA:
            resp->len = 4u;
            write_f32_le(resp->payload, dev->opt_current_ua);
            return;
        case REG_OPT_POWER_UW:
            resp->len = 4u;
            write_f32_le(resp->payload, dev->opt_power_uw);
            return;
        case REG_OPT_LOS_THRESH_UA:
            resp->len = 4u;
            write_f32_le(resp->payload, dev->opt_los_thresh_ua);
            return;
        case REG_CH_MODE:
            resp->len = 3u;
            memcpy(resp->payload, dev->ch_mode, 3u);
            return;
        case REG_CH_BIAS_SET_V:
            resp->len = 12u;
            for (int i = 0; i < 3; ++i) {
                write_f32_le(&resp->payload[i * 4], dev->ch_bias_set_v[i]);
            }
            return;
        case REG_CH_BIAS_MON_V:
            resp->len = 12u;
            for (int i = 0; i < 3; ++i) {
                write_f32_le(&resp->payload[i * 4], dev->ch_bias_mon_v[i]);
            }
            return;
        case REG_CH_DAC_CODE:
            resp->len = 6u;
            for (int i = 0; i < 3; ++i) {
                write_u16_le(&resp->payload[i * 2], dev->ch_dac_code[i]);
            }
            return;
        case REG_CH_LIMIT_MIN_V:
            resp->len = 12u;
            for (int i = 0; i < 3; ++i) {
                write_f32_le(&resp->payload[i * 4], dev->ch_limit_min_v[i]);
            }
            return;
        case REG_CH_LIMIT_MAX_V:
            resp->len = 12u;
            for (int i = 0; i < 3; ++i) {
                write_f32_le(&resp->payload[i * 4], dev->ch_limit_max_v[i]);
            }
            return;
        case REG_DITHER_EN:
            resp->len = 3u;
            memcpy(resp->payload, dev->dither_en, 3u);
            return;
        case REG_DITHER_FREQ_HZ:
            resp->len = 12u;
            for (int i = 0; i < 3; ++i) {
                write_f32_le(&resp->payload[i * 4], dev->dither_freq_hz[i]);
            }
            return;
        case REG_DITHER_AMP_V:
            resp->len = 12u;
            for (int i = 0; i < 3; ++i) {
                write_f32_le(&resp->payload[i * 4], dev->dither_amp_v[i]);
            }
            return;
        case REG_DITHER_PHASE_DEG:
            resp->len = 12u;
            for (int i = 0; i < 3; ++i) {
                write_f32_le(&resp->payload[i * 4], dev->dither_phase_deg[i]);
            }
            return;
        case REG_DEMOD_ERR_1F:
            resp->len = 12u;
            for (int i = 0; i < 3; ++i) {
                write_f32_le(&resp->payload[i * 4], dev->demod_err_1f[i]);
            }
            return;
        case REG_DEMOD_ERR_2F:
            resp->len = 12u;
            for (int i = 0; i < 3; ++i) {
                write_f32_le(&resp->payload[i * 4], dev->demod_err_2f[i]);
            }
            return;
        case REG_CTRL_KP:
            resp->len = 12u;
            for (int i = 0; i < 3; ++i) {
                write_f32_le(&resp->payload[i * 4], dev->ctrl_kp[i]);
            }
            return;
        case REG_CTRL_KI:
            resp->len = 12u;
            for (int i = 0; i < 3; ++i) {
                write_f32_le(&resp->payload[i * 4], dev->ctrl_ki[i]);
            }
            return;
        case REG_CTRL_KD:
            resp->len = 12u;
            for (int i = 0; i < 3; ++i) {
                write_f32_le(&resp->payload[i * 4], dev->ctrl_kd[i]);
            }
            return;
        case REG_CTRL_SLEW_V_S:
            resp->len = 12u;
            for (int i = 0; i < 3; ++i) {
                write_f32_le(&resp->payload[i * 4], dev->ctrl_slew_v_s[i]);
            }
            return;
        default:
            make_nack(resp, req->seq, req->reg_or_cmd, 0x02u);
            return;
    }
}

static void handle_write_reg(proto_device_t *dev, const proto_frame_t *req, proto_frame_t *resp) {
    float *f3_target = NULL;
    uint8_t *u8_3_target = NULL;
    float *f1_target = NULL;

    switch (req->reg_or_cmd) {
        case REG_SYS_FW_VERSION:
        case REG_SYS_UPTIME_MS:
        case REG_SYS_STATE:
        case REG_SYS_FAULT_FLAGS:
        case REG_SYS_GPIO_STATUS:
        case REG_OPT_PHOTO_V:
        case REG_OPT_CURRENT_UA:
        case REG_OPT_POWER_UW:
        case REG_CH_BIAS_MON_V:
        case REG_CH_DAC_CODE:
        case REG_DEMOD_ERR_1F:
        case REG_DEMOD_ERR_2F:
            make_nack(resp, req->seq, req->reg_or_cmd, 0x03u);
            return;
        case REG_OPT_VDARK_V:
            f1_target = &dev->opt_vdark_v;
            break;
        case REG_OPT_LOS_THRESH_UA:
            f1_target = &dev->opt_los_thresh_ua;
            break;
        case REG_CH_MODE:
            u8_3_target = dev->ch_mode;
            break;
        case REG_CH_BIAS_SET_V:
            f3_target = dev->ch_bias_set_v;
            break;
        case REG_CH_LIMIT_MIN_V:
            f3_target = dev->ch_limit_min_v;
            break;
        case REG_CH_LIMIT_MAX_V:
            f3_target = dev->ch_limit_max_v;
            break;
        case REG_DITHER_EN:
            u8_3_target = dev->dither_en;
            break;
        case REG_DITHER_FREQ_HZ:
            f3_target = dev->dither_freq_hz;
            break;
        case REG_DITHER_AMP_V:
            f3_target = dev->dither_amp_v;
            break;
        case REG_DITHER_PHASE_DEG:
            f3_target = dev->dither_phase_deg;
            break;
        case REG_CTRL_KP:
            f3_target = dev->ctrl_kp;
            break;
        case REG_CTRL_KI:
            f3_target = dev->ctrl_ki;
            break;
        case REG_CTRL_KD:
            f3_target = dev->ctrl_kd;
            break;
        case REG_CTRL_SLEW_V_S:
            f3_target = dev->ctrl_slew_v_s;
            break;
        default:
            make_nack(resp, req->seq, req->reg_or_cmd, 0x02u);
            return;
    }

    if (f1_target != NULL) {
        if (req->len != 4u) {
            make_nack(resp, req->seq, req->reg_or_cmd, 0x04u);
            return;
        }
        *f1_target = read_f32_le(req->payload);
    } else if (u8_3_target != NULL) {
        if (req->len != 3u) {
            make_nack(resp, req->seq, req->reg_or_cmd, 0x04u);
            return;
        }
        memcpy(u8_3_target, req->payload, 3u);
    } else if (f3_target != NULL) {
        if (req->len != 12u) {
            make_nack(resp, req->seq, req->reg_or_cmd, 0x04u);
            return;
        }
        for (int i = 0; i < 3; ++i) {
            f3_target[i] = read_f32_le(&req->payload[i * 4]);
        }
    }

    resp->msg_type = MSG_WRITE_ACK;
    resp->seq = req->seq;
    resp->reg_or_cmd = req->reg_or_cmd;
    resp->len = 0u;
}

static void handle_exec_cmd(proto_device_t *dev, const proto_frame_t *req, proto_frame_t *resp) {
    switch (req->reg_or_cmd) {
        case CMD_ARM_RELAYS:
            if (!(dev->fault_n && dev->arm_request) || dev->state == SYS_STATE_FAULT_LATCHED) {
                make_nack(resp, req->seq, req->reg_or_cmd, 0x10u);
                return;
            }
            dev->mcu_arm = true;
            dev->state = SYS_STATE_ARMED_MANUAL;
            break;

        case CMD_DISARM_SAFE:
            dev->mcu_arm = false;
            dev->state = SYS_STATE_IDLE_SAFE;
            for (int i = 0; i < 3; ++i) {
                dev->ch_bias_set_v[i] = 0.0f;
                dev->ch_dac_code[i] = 32768u;
            }
            break;

        case CMD_CLEAR_FAULT:
            if (!dev->fault_n) {
                make_nack(resp, req->seq, req->reg_or_cmd, 0x11u);
                return;
            }
            dev->fault_flags = 0u;
            dev->state = SYS_STATE_IDLE_SAFE;
            break;

        case CMD_START_SWEEP:
            if (!dev->mcu_arm) {
                make_nack(resp, req->seq, req->reg_or_cmd, 0x12u);
                return;
            }
            dev->state = SYS_STATE_SWEEPING;
            break;

        case CMD_HOLD_FREEZE:
            if (dev->state == SYS_STATE_TRACKING) {
                dev->state = SYS_STATE_HOLD;
            } else if (dev->state == SYS_STATE_HOLD) {
                dev->state = SYS_STATE_TRACKING;
            } else {
                make_nack(resp, req->seq, req->reg_or_cmd, 0x13u);
                return;
            }
            break;

        case CMD_SET_SIM_MODE:
            dev->sim_mode_active = (req->len > 0u && req->payload[0] != 0u);
            break;

        case CMD_CAL_DARK:
        case CMD_DIAG_READ_MON:
            break;

        case CMD_ENTER_BOOTLOADER:
            if (dev->state != SYS_STATE_IDLE_SAFE || dev->mcu_arm) {
                make_nack(resp, req->seq, req->reg_or_cmd, 0x14u);
                return;
            }
            dev->bootloader_requested = true;
            break;

        default:
            make_nack(resp, req->seq, req->reg_or_cmd, 0x05u);
            return;
    }

    resp->msg_type = MSG_CMD_ACK;
    resp->seq = req->seq;
    resp->reg_or_cmd = req->reg_or_cmd;
    resp->len = 0u;
}

static bool same_request(const proto_frame_t *a, const proto_frame_t *b) {
    if (a->msg_type != b->msg_type || a->seq != b->seq ||
        a->reg_or_cmd != b->reg_or_cmd || a->len != b->len) {
        return false;
    }
    return a->len == 0u || memcmp(a->payload, b->payload, a->len) == 0;
}

void proto_device_handle_frame(
    proto_device_t *dev,
    const proto_frame_t *req,
    proto_frame_t *resp
) {
    if (dev == NULL || req == NULL || resp == NULL) {
        return;
    }
    if (dev->has_last_req && same_request(&dev->last_req, req)) {
        *resp = dev->last_resp;
        return;
    }

    switch (req->msg_type) {
        case MSG_READ_REG:
            handle_read_reg(dev, req, resp);
            break;
        case MSG_WRITE_REG:
            handle_write_reg(dev, req, resp);
            break;
        case MSG_EXEC_CMD:
            handle_exec_cmd(dev, req, resp);
            break;
        default:
            make_nack(resp, req->seq, req->reg_or_cmd, 0x01u);
            break;
    }

    dev->last_req = *req;
    dev->last_resp = *resp;
    dev->has_last_req = true;
}
