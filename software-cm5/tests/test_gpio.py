import pytest
from supervisor.gpio import (
    PIN_CM5_ARM_REQ,
    PIN_CM5_HEARTBEAT,
    MemoryGpio,
    create_gpio,
)


def test_pin_constants_match_requisitos():
    assert PIN_CM5_HEARTBEAT == 4
    assert PIN_CM5_ARM_REQ == 17


def test_memory_gpio_tracks_outputs_and_history():
    gpio = MemoryGpio()
    assert gpio.get(PIN_CM5_ARM_REQ) is False

    gpio.set_output(PIN_CM5_HEARTBEAT, True)
    gpio.set_output(PIN_CM5_HEARTBEAT, False)
    gpio.set_output(PIN_CM5_ARM_REQ, True)

    assert gpio.get(PIN_CM5_HEARTBEAT) is False
    assert gpio.get(PIN_CM5_ARM_REQ) is True
    assert gpio.history == [
        (PIN_CM5_HEARTBEAT, True),
        (PIN_CM5_HEARTBEAT, False),
        (PIN_CM5_ARM_REQ, True),
    ]

    gpio.close()
    assert gpio.closed is True


def test_create_gpio_backends():
    mem = create_gpio("memory")
    assert isinstance(mem, MemoryGpio)

    auto = create_gpio("auto")
    assert isinstance(auto, MemoryGpio)

    with pytest.raises(ValueError):
        create_gpio("unknown")
