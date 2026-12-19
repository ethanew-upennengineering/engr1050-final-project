import array
import math
import time

import audiobusio
import board
import neopixel


MODE = "RUN"             # "LEDS": lights only; "MIC": mic only; "RUN": BeatBar
NUM_LEDS = 30
LED_PIN = board.GP2       # Pixel Shifter DAT
MIC_CLOCK = board.GP3     # microphone CLK (yellow)
MIC_DATA = board.GP4      # microphone DAT (blue)
BRIGHTNESS = 0.02
GAIN = 1.0
NOISE_MULTIPLIER = 1.6
CALIBRATION_SECONDS = 2.0  # Number of seconds so the mic can calibrate
SAMPLE_RATE = 16000
SAMPLE_COUNT = 256
MIN_DYNAMIC_RANGE = 100.0  # Minimum useful volume range, in raw RMS units.
ONSET_RATIO = 1.65  # Larger = fewer flashes on sudden loud sounds.
FLASH_SECONDS = 0.08
FLASH_COOLDOWN = 0.25
REVERSE_BAR = False  # True makes the bar grow from the other end.
COLOR_ORDER = neopixel.GRB

OFF = (0, 0, 0)
FLASH_COLOR = (150, 50, 220)


def rms(samples):
    """Measure relative loudness after removing the DC offset."""
    center = sum(samples) / len(samples)
    total = 0.0

    for sample in samples:
        delta = sample - center
        total += delta * delta

    return math.sqrt(total / len(samples))


def read_volume(mic, samples):
    recorded = mic.record(samples, len(samples))

    if recorded != len(samples):
        raise RuntimeError(
            "Incomplete audio capture; restart and check the mic."
        )

    return rms(samples)


class SoundMeter:
    """Smooth the bar and detect sudden increases in volume."""

    def __init__(self, noise_floor):
        self.floor = noise_floor
        self.peak = max(MIN_DYNAMIC_RANGE, noise_floor * 3.0)
        self.level = 0.0
        self.average = 0.0
        self.previous = 0.0
        self.last_flash = -100.0

    def update(self, volume, now):
        signal = max(0.0, volume - self.floor)
        minimum_jump = max(15.0, self.floor * 0.6)

        flash = (
            signal > max(minimum_jump, self.average * ONSET_RATIO)
            and signal - self.previous > minimum_jump * 0.5
            and now - self.last_flash >= FLASH_COOLDOWN
        )

        if flash:
            self.last_flash = now

        self.previous = signal
        self.average += 0.06 * (signal - self.average)

        self.peak = max(
            MIN_DYNAMIC_RANGE,
            signal,
            self.peak * 0.995,
        )

        target = min(1.0, GAIN * signal / self.peak)
        smoothing = 0.65 if target > self.level else 0.16
        self.level += smoothing * (target - self.level)

        if signal == 0.0 and self.level < 0.025:
            self.level = 0.0

        return self.level, flash


def draw_bar(pixels, level, flashing):
    if flashing:
        pixels.fill(FLASH_COLOR)
        pixels.show()
        return

    count = max(0, min(NUM_LEDS, int(level * NUM_LEDS + 0.5)))

    for position in range(NUM_LEDS):
        index = (
            NUM_LEDS - 1 - position
            if REVERSE_BAR
            else position
        )

        if position >= count:
            color = OFF
        elif position < NUM_LEDS * 0.60:
            color = (0, 200, 70)
        elif position < NUM_LEDS * 0.85:
            color = (220, 130, 0)
        else:
            color = (220, 20, 25)

        pixels[index] = color

    pixels.show()


def test_leds(pixels):
    print(
        "LED test: red, green, blue, then one moving white light. "
        "Ctrl+C stops."
    )

    while True:
        for color in (
            (180, 0, 0),
            (0, 180, 0),
            (0, 0, 180),
        ):
            pixels.fill(color)
            pixels.show()
            time.sleep(0.7)

        for index in range(NUM_LEDS):
            pixels.fill(OFF)
            pixels[index] = (120, 120, 120)
            pixels.show()
            time.sleep(0.04)


def calibrate(mic, samples):
    print(
        "Keep quiet for",
        CALIBRATION_SECONDS,
        "seconds: measuring room noise.",
    )

    # Let the mic settle before measuring.
    for _ in range(3):
        read_volume(mic, samples)

    readings = []
    deadline = time.monotonic() + CALIBRATION_SECONDS

    while time.monotonic() < deadline:
        readings.append(read_volume(mic, samples))
        time.sleep(0.02)

    readings.sort()
    median = readings[len(readings) // 2]
    floor = max(2.0, median * NOISE_MULTIPLIER)

    print(
        "Room RMS:",
        round(median, 1),
        " Noise cutoff:",
        round(floor, 1),
    )

    if readings[-1] < 0.01:
        print(
            "Mic readings are flat. "
            "Check power, CLK and DAT; try MIC mode."
        )

    return floor


def main():
    if MODE not in ("RUN", "MIC", "LEDS"):
        raise ValueError('MODE must be "RUN", "MIC", or "LEDS".')

    if (
        not 1 <= NUM_LEDS <= 30
        or not 0.0 < BRIGHTNESS <= 0.02
        or GAIN <= 0
    ):
        raise ValueError(
            "USB test: use 1-30 LEDs and brightness no higher than 0.02."
        )

    if (
        CALIBRATION_SECONDS <= 0
        or SAMPLE_COUNT < 1
        or NOISE_MULTIPLIER <= 0
    ):
        raise ValueError("Calibration settings must be positive.")

    pixels = None
    mic = None

    try:
        if MODE != "MIC":
            pixels = neopixel.NeoPixel(
                LED_PIN,
                NUM_LEDS,
                brightness=BRIGHTNESS,
                auto_write=False,
                pixel_order=COLOR_ORDER,
            )
            pixels.fill(OFF)
            pixels.show()

        print("BeatBar starting; mode:", MODE)

        if MODE == "LEDS":
            test_leds(pixels)
            return

        mic = audiobusio.PDMIn(
            MIC_CLOCK,
            MIC_DATA,
            sample_rate=SAMPLE_RATE,
            bit_depth=16,
            mono=True,
        )

        samples = array.array("H", [0] * SAMPLE_COUNT)

        if MODE == "MIC":
            print(
                "Microphone RMS only. "
                "Speak near the mic; numbers should rise."
            )

            while True:
                print((round(read_volume(mic, samples), 1),))
                time.sleep(0.10)

        meter = SoundMeter(calibrate(mic, samples))
        flash_until = 0.0
        next_print = 0.0

        print(
            "Ready. Start music. "
            "Console: (raw RMS, lit LEDs, flash active)"
        )

        while True:
            volume = read_volume(mic, samples)
            now = time.monotonic()
            level, onset = meter.update(volume, now)

            if onset:
                flash_until = now + FLASH_SECONDS

            flashing = now < flash_until
            draw_bar(pixels, level, flashing)

            if now >= next_print:
                lit = (
                    NUM_LEDS
                    if flashing
                    else int(level * NUM_LEDS + 0.5)
                )
                print((round(volume, 1), lit, int(flashing)))
                next_print = now + 0.25

            time.sleep(0.005)

    finally:
        # Turn off the LEDs and release the mic.
        try:
            if pixels is not None:
                pixels.deinit()
        finally:
            if mic is not None:
                mic.deinit()


if __name__ == "__main__":
    main()
