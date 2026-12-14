cmake_minimum_required(VERSION 3.13)

# Inicializa o Raspberry Pi Pico SDK
include(pico_sdk_import.cmake)

project(firmware_rp2040 C CXX ASM)
set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)

pico_sdk_init()

add_executable(firmware_rp2040
    src/main.c
    src/uart_protocol.c
)

target_include_directories(firmware_rp2040 PRIVATE
    include
    ${CMAKE_CURRENT_SOURCE_DIR}/../common/include
)

set_source_files_properties(
    src/main.c
    src/uart_protocol.c
    PROPERTIES COMPILE_OPTIONS "-Wall;-Wextra;-Werror;-Wdouble-promotion;-fsingle-precision-constant"
)

target_link_libraries(firmware_rp2040 PRIVATE
    pico_stdlib
    pico_multicore
    pico_bootrom
    hardware_gpio
    hardware_spi
    hardware_uart
    hardware_watchdog
)

# ADR-001: stdio vai para USB; UART0 (GP0/GP1) fica exclusiva do protocolo binario
pico_enable_stdio_uart(firmware_rp2040 0)
pico_enable_stdio_usb(firmware_rp2040 1)

pico_add_extra_outputs(firmware_rp2040)

if (PICO_NO_PICOTOOL)
    find_package(Python3 REQUIRED COMPONENTS Interpreter)
    add_custom_command(TARGET firmware_rp2040 POST_BUILD
        COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tools/bin2uf2.py
                $<TARGET_FILE_DIR:firmware_rp2040>/firmware_rp2040.bin
                $<TARGET_FILE_DIR:firmware_rp2040>/firmware_rp2040.uf2
        COMMENT "Gerando firmware_rp2040.uf2 via script Python"
        VERBATIM
    )
endif()
