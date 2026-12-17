# Music-reactive LED strip
# Mic: BCLK GP10, WS GP11, DATA GP12. Strip: GP15. Save on the Pico as main.py.

from machine import Pin, I2S
from neopixel import NeoPixel
import array

QUIET = 100     # mic level with no music (from test_mic.py)
LOUD = 5000     # mic level with loud music (from test_mic.py)
JUMP = 1.5      # a beat = level jumps to 1.5x the last reading


class mic:
    def __init__(self, sck, ws, sd):
        self.i2s = I2S(0, sck=Pin(sck), ws=Pin(ws), sd=Pin(sd), mode=I2S.RX,
                       bits=32, format=I2S.MONO, rate=16000, ibuf=8000)
        self.samples = array.array("i", [0] * 256)

    def level(self):
        self.i2s.readinto(self.samples)                       # fill with 256 readings
        return (max(self.samples) - min(self.samples)) // 10000  # size of the sound wave


class ledstrip:
    def __init__(self, pinnumber, n):
        self.pixels = NeoPixel(Pin(pinnumber, Pin.OUT), n)
        self.n = n
        self.colors = [(0, 60, 0), (0, 0, 60), (60, 0, 0), (60, 0, 60)]
        self.colorIndex = 0

    def nextColor(self):
        self.colorIndex = (self.colorIndex + 1) % len(self.colors)

    def show(self, level):
        lit = int(self.n * (level - QUIET) / (LOUD - QUIET))   # louder = more LEDs
        for i in range(self.n):
            if i < lit:
                self.pixels[i] = self.colors[self.colorIndex]
            else:
                self.pixels[i] = (0, 0, 0)
        self.pixels.write()


myMic = mic(10, 11, 12)
myStrip = ledstrip(15, 30)
oldLevel = 0

while True:
    newLevel = myMic.level()
    if newLevel > JUMP * oldLevel and newLevel > QUIET:   # sudden jump in sound
        myStrip.nextColor()
    myStrip.show(newLevel)
    oldLevel = newLevel
# code.py - Music-reactive LED strip for the Raspberry Pi Pico (CircuitPython)
#
# A microphone listens to music. The louder it gets, the more of the 30 LEDs
# light up (green at the bottom, red at the top). When the sound suddenly
# jumps (a beat or a drum hit), the strip flashes a new colour.
#
# Needs: CircuitPython 10.3.0 or newer (for audioi2sin) and neopixel.mpy
# from the CircuitPython library bundle copied into CIRCUITPY/lib/.
#
# Wiring (see the components page for photos):
#   Mic 3V   -> Pico 3V3(OUT) (pin 36)    Mic GND -> Pico GND
#   Mic BCLK -> GP10                      Mic LRCL/WS -> GP11 (must be BCLK + 1)
#   Mic DOUT -> GP12                      Mic SEL -> GND (left channel)
#   Strip red (5V) -> VBUS (pin 40)       Strip black -> GND
#   Strip white (data) -> GP15

import time
import array
import board
import audioi2sin
import neopixel

# ----- Pins -----
MIC_BCLK = board.GP10
MIC_WS = board.GP11
MIC_DATA = board.GP12
STRIP_PIN = board.GP15
NUM_LEDS = 30

# ----- Settings to tune -----
BRIGHTNESS = 0.25       # 0 to 1. Keep low when powered from USB.
SAMPLE_RATE = 16000     # microphone samples per second
CHUNK = 256             # samples per reading (256 / 16000 = 16 ms)
NOISE_FLOOR = 40        # readings below this count as silence (find it with test_mic.py)
SMOOTHING = 0.5         # 0 = jumpy bar, near 1 = slow bar
PEAK_DECAY = 0.995      # how quickly the auto-volume forgets a loud moment
BEAT_RATIO = 1.6        # a beat = level jumps to 1.6x the recent average
BEAT_COOLDOWN = 0.15    # minimum seconds between two beats
PRINT_LEVELS = False    # True prints (level, average) for the Thonny plotter


class Microphone:
    """Reads chunks of sound from the I2S mic and turns each into one loudness number."""

    def __init__(self, bclk, ws, data):
        # The ICS-43434 sends 24-bit samples inside 32-bit slots, so record 32 bits.
        self.mic = audioi2sin.I2SIn(bit_clock=bclk, word_select=ws, data=data,
                                    sample_rate=SAMPLE_RATE, bit_depth=32)
        self.buffer = array.array("i", [0] * CHUNK)

    def level(self):
        self.mic.record(self.buffer, CHUNK)
        # Shift right 14 bits to make the numbers small (keeps the maths fast).
        samples = [s >> 14 for s in self.buffer]
        mean = sum(samples) / CHUNK                  # the mic's resting offset
        total = 0
        for s in samples:
            total += abs(s - mean)                   # how far the wave swings
        return total / CHUNK


class LevelMeter:
    """Smooths the loudness and scales it to 0-1, adjusting to how loud the music is."""

    def __init__(self):
        self.smooth = 0.0
        self.average = 0.0                     # slow average, used for beat detection
        self.peak = NOISE_FLOOR * 4            # loudest recent level = a full bar

    def update(self, raw):
        if raw < NOISE_FLOOR:
            raw = 0
        self.smooth = SMOOTHING * self.smooth + (1 - SMOOTHING) * raw
        self.average = 0.95 * self.average + 0.05 * raw
        self.peak = max(self.peak * PEAK_DECAY, self.smooth, NOISE_FLOOR * 4)
        return self.smooth / self.peak


class BeatDetector:
    """Says True when the sound suddenly jumps well above its recent average."""

    def __init__(self):
        self.last_beat = 0.0

    def check(self, raw, average):
        now = time.monotonic()
        loud_enough = raw > NOISE_FLOOR * 2
        sudden_jump = raw > BEAT_RATIO * average
        rested = now - self.last_beat > BEAT_COOLDOWN
        if loud_enough and sudden_jump and rested:
            self.last_beat = now
            return True
        return False


class Visualizer:
    """Draws the volume bar on the LED strip and handles the beat flash."""

    FLASH_COLORS = [(255, 0, 0), (0, 0, 255), (255, 0, 255),
                    (0, 255, 255), (255, 120, 0), (255, 255, 255)]

    def __init__(self, pin, n):
        self.pixels = neopixel.NeoPixel(pin, n, brightness=BRIGHTNESS, auto_write=False)
        self.n = n
        self.color_index = 0
        self.flash = 0.0                       # 1 = full flash, fades to 0

    def bar_color(self, i):
        # Green at LED 0, yellow in the middle, red at the top.
        f = i / (self.n - 1)
        if f < 0.5:
            return (int(510 * f), 255, 0)
        return (255, int(510 * (1 - f)), 0)

    def beat(self):
        self.color_index = (self.color_index + 1) % len(self.FLASH_COLORS)
        self.flash = 1.0

    def show(self, fraction):
        lit = min(self.n, int(fraction * self.n + 0.5))
        fr, fg, fb = self.FLASH_COLORS[self.color_index]
        k = self.flash
        for i in range(self.n):
            if i < lit:
                r, g, b = self.bar_color(i)
                # blend the bar colour towards the flash colour
                color = (int(r + (fr - r) * k), int(g + (fg - g) * k), int(b + (fb - b) * k))
            else:
                # unlit LEDs glow faintly during a flash so it shows even when quiet
                color = (int(fr * 0.2 * k), int(fg * 0.2 * k), int(fb * 0.2 * k))
            self.pixels[i] = color
        self.pixels.show()
        self.flash = max(0.0, self.flash - 0.15)

    def startup(self):
        # Quick wipe up the strip so we can see every LED works.
        for i in range(self.n):
            self.pixels[i] = self.bar_color(i)
            self.pixels.show()
            time.sleep(0.02)
        self.pixels.fill((0, 0, 0))
        self.pixels.show()


# ----- Main program -----
mic = Microphone(MIC_BCLK, MIC_WS, MIC_DATA)
meter = LevelMeter()
beats = BeatDetector()
strip = Visualizer(STRIP_PIN, NUM_LEDS)

strip.startup()

while True:
    raw = mic.level()
    if beats.check(raw, meter.average):        # compare with the average BEFORE this reading
        strip.beat()
    fraction = meter.update(raw)
    strip.show(fraction)
    if PRINT_LEVELS:
        print((raw, meter.average))
