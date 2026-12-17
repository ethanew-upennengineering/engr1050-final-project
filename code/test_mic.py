# Mic test: prints the sound level. Use it to set QUIET and LOUD in main.py.

from machine import Pin, I2S
import array
import time

i2s = I2S(0, sck=Pin(10), ws=Pin(11), sd=Pin(12), mode=I2S.RX,
          bits=32, format=I2S.MONO, rate=16000, ibuf=8000)
samples = array.array("i", [0] * 256)

while True:
    i2s.readinto(samples)
    level = (max(samples) - min(samples)) // 10000
    print(level)
    time.sleep(0.1)
