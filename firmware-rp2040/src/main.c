#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>

#include "hardware/gpio.h"
#include "hardware/uart.h"
#include "hardware/watchdog.h"
#include "pico/bootrom.h"
#include "pico/multicore.h"
#include "pico/stdlib.h"

#include "protocol_defs.h"
#include "uart_protocol.h"

/* Definições de pinos base da Revisão R6 */
#define PIN_UART0_TX       0u
#define PIN_UART0_RX       1u
#define PIN_MCU_ARM        4u
#define PIN_MCU_HEARTBEAT  5u
#define PIN_FAULT_N        6u
#define PIN_ARM_REQUEST    7u
#define PIN_ADC_CS_N      17u
#define PIN_DAC_CS_N      20u
#define PIN_DAC_LDAC_N    21u

#define UART0_BAUDRATE            115200u
#define HEARTBEAT_HALF_PERIOD_US  50000ULL   /* 10 Hz -> 50 ms alto / 50 ms baixo */
#define WATCHDOG_TIMEOUT_MS       200u
#define CM5_COMM_TIMEOUT_US       300000ULL  /* RNF-003: timeout de 300 ms */
#define BIT_FAULT_N_HW            (1u << 0)
#define BIT_CM5_COMM_TIMEOUT      (1u << 7)

static volatile uint32_t g_core0_ticks = 0u;
static volatile bool g_fault_isr_tripped = false;
static proto_device_t g_dev;

static void hw_init_safe(void) {
    /* RF-001: Boot seguro - relés desenergizados e CS inativos */
    gpio_init(PIN_MCU_ARM);
    gpio_set_dir(PIN_MCU_ARM, GPIO_OUT);
    gpio_put(PIN_MCU_ARM, 0);

    gpio_init(PIN_ADC_CS_N);
    gpio_set_dir(PIN_ADC_CS_N, GPIO_OUT);
    gpio_put(PIN_ADC_CS_N, 1);

    gpio_init(PIN_DAC_CS_N);
    gpio_set_dir(PIN_DAC_CS_N, GPIO_OUT);
    gpio_put(PIN_DAC_CS_N, 1);

    gpio_init(PIN_DAC_LDAC_N);
    gpio_set_dir(PIN_DAC_LDAC_N, GPIO_OUT);
    gpio_put(PIN_DAC_LDAC_N, 1);

    /* Entradas com pull-up/pull-down apropriados (AGENTS.md R6) */
    gpio_init(PIN_FAULT_N);
    gpio_set_dir(PIN_FAULT_N, GPIO_IN);
    gpio_pull_up(PIN_FAULT_N);

    gpio_init(PIN_ARM_REQUEST);
    gpio_set_dir(PIN_ARM_REQUEST, GPIO_IN);
    gpio_pull_down(PIN_ARM_REQUEST);

    /* Heartbeat de 10 Hz (RF-002) */
    gpio_init(PIN_MCU_HEARTBEAT);
    gpio_set_dir(PIN_MCU_HEARTBEAT, GPIO_OUT);
    gpio_put(PIN_MCU_HEARTBEAT, 0);

#ifdef PICO_DEFAULT_LED_PIN
    gpio_init(PICO_DEFAULT_LED_PIN);
    gpio_set_dir(PICO_DEFAULT_LED_PIN, GPIO_OUT);
    gpio_put(PICO_DEFAULT_LED_PIN, 0);
#endif
}

static void fault_n_isr(uint gpio, uint32_t events) {
    if (gpio == PIN_FAULT_N && (events & GPIO_IRQ_EDGE_FALL) != 0u) {
        /* RNF-002: corte imediato de MCU_ARM em hardware (< 100 us) */
        gpio_put(PIN_MCU_ARM, 0);
        g_fault_isr_tripped = true;
    }
}

static void core1_uart_init(void) {
    uart_init(uart0, UART0_BAUDRATE);
    gpio_set_function(PIN_UART0_TX, GPIO_FUNC_UART);
    gpio_set_function(PIN_UART0_RX, GPIO_FUNC_UART);
    uart_set_format(uart0, 8, 1, UART_PARITY_NONE);
    uart_set_fifo_enabled(uart0, true);
}

static void core1_entry(void) {
    core1_uart_init();
    gpio_set_irq_enabled_with_callback(
        PIN_FAULT_N,
        GPIO_IRQ_EDGE_FALL,
        true,
        &fault_n_isr
    );

    proto_parser_t parser;
    proto_parser_init(&parser);

    uint64_t last_hb_us = time_us_64();
    uint64_t last_rx_us = last_hb_us;
    bool link_active = false;
    bool hb_state = false;
    uint32_t last_core0_ticks = g_core0_ticks;

    while (true) {
        uint64_t now_us = time_us_64();

        if (g_fault_isr_tripped) {
            g_fault_isr_tripped = false;
            g_dev.mcu_arm = false;
            g_dev.state = SYS_STATE_FAULT_LATCHED;
            g_dev.fault_flags |= (uint16_t)BIT_FAULT_N_HW;
            gpio_put(PIN_MCU_ARM, 0);
        }

        while (uart_is_readable(uart0)) {
            uint8_t byte = (uint8_t)uart_getc(uart0);
            proto_frame_t req;
            if (proto_parser_feed_byte(&parser, byte, &req)) {
                last_rx_us = time_us_64();
                link_active = true;

                g_dev.uptime_ms = (uint32_t)(last_rx_us / 1000ULL);
                g_dev.fault_n = gpio_get(PIN_FAULT_N);
                g_dev.arm_request = gpio_get(PIN_ARM_REQUEST);

                proto_frame_t resp;
                proto_device_handle_frame(&g_dev, &req, &resp);
                gpio_put(PIN_MCU_ARM, g_dev.mcu_arm ? 1 : 0);

                uint8_t tx_buf[PROTO_MAX_FRAME_LEN];
                size_t tx_len = proto_encode_frame(&resp, tx_buf, sizeof(tx_buf));
                if (tx_len > 0u) {
                    uart_write_blocking(uart0, tx_buf, tx_len);
                }

                if (g_dev.bootloader_requested) {
                    uart_tx_wait_blocking(uart0);
                    reset_usb_boot(0u, 0u);
                }
            }
        }

        now_us = time_us_64();
        if (link_active && now_us > last_rx_us && (now_us - last_rx_us) > CM5_COMM_TIMEOUT_US) {
            link_active = false;
            if (g_dev.mcu_arm || g_dev.state != SYS_STATE_IDLE_SAFE) {
                g_dev.mcu_arm = false;
                g_dev.state = SYS_STATE_FAULT_LATCHED;
                g_dev.fault_flags |= (uint16_t)BIT_CM5_COMM_TIMEOUT;
                gpio_put(PIN_MCU_ARM, 0);
            }
        }

        if ((now_us - last_hb_us) >= HEARTBEAT_HALF_PERIOD_US) {
            last_hb_us = now_us;
            hb_state = !hb_state;
            gpio_put(PIN_MCU_HEARTBEAT, hb_state ? 1 : 0);
#ifdef PICO_DEFAULT_LED_PIN
            gpio_put(PICO_DEFAULT_LED_PIN, link_active ? 1 : (hb_state ? 1 : 0));
#endif
            /* ADR-001 §1A: só alimenta o watchdog se o Core 0 também progrediu */
            uint32_t cur_ticks = g_core0_ticks;
            if (cur_ticks != last_core0_ticks) {
                last_core0_ticks = cur_ticks;
                watchdog_update();
            }
        }

        tight_loop_contents();
    }
}

int main(void) {
    stdio_init_all();
    hw_init_safe();
    proto_device_init(&g_dev);
    g_dev.fault_n = gpio_get(PIN_FAULT_N);
    g_dev.arm_request = gpio_get(PIN_ARM_REQUEST);

    multicore_launch_core1(core1_entry);
    watchdog_enable(WATCHDOG_TIMEOUT_MS, true);

    printf("RP2040 Photonic BIAS FW v0.2.0 (UART0 115200 + Dual-Core) pronto.\n");

    while (true) {
        g_core0_ticks = g_core0_ticks + 1u;
        sleep_ms(1);
    }

    return 0;
}
