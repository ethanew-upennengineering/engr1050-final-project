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
