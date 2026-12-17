# LED strip test: lights each LED in turn, then the whole strip red, green, blue.

from machine import Pin
from neopixel import NeoPixel
import time

pixels = NeoPixel(Pin(15, Pin.OUT), 30)

while True:
    for i in range(30):
        pixels.fill((0, 0, 0))
        pixels[i] = (0, 60, 0)
        pixels.write()
        time.sleep(0.05)

    for color in [(60, 0, 0), (0, 60, 0), (0, 0, 60)]:
        pixels.fill(color)
        pixels.write()
        time.sleep(0.7)
# test_strip.py - Component test for the 30-LED NeoPixel strip.
# Lights the LEDs one at a time, then cycles red, green, blue on the whole strip.
# Run it from Thonny, or save it as code.py on the Pico.

import time
import board
import neopixel

NUM_LEDS = 30
pixels = neopixel.NeoPixel(board.GP15, NUM_LEDS, brightness=0.25, auto_write=False)

while True:
    # 1) count up the strip: checks every LED and the data wire
    for i in range(NUM_LEDS):
        pixels.fill((0, 0, 0))
        pixels[i] = (0, 255, 0)
        pixels.show()
        print("LED", i)
        time.sleep(0.05)

    # 2) whole strip red, green, blue: checks every colour channel
    for color in [(255, 0, 0), (0, 255, 0), (0, 0, 255)]:
        pixels.fill(color)
        pixels.show()
        time.sleep(0.7)

    pixels.fill((0, 0, 0))
    pixels.show()
    time.sleep(0.5)
