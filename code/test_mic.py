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
# test_mic.py - Component test for the ICS-43434 I2S microphone.
# Prints one loudness number about 10 times a second. Open View > Plotter in
# Thonny to see it as a graph. Use it to:
#   1) check the mic works (the number jumps when you clap or talk), and
#   2) pick NOISE_FLOOR for code.py: a bit above the number in a quiet room.
# Needs CircuitPython 10.3.0 or newer.

import time
import array
import board
import audioi2sin

CHUNK = 256
mic = audioi2sin.I2SIn(bit_clock=board.GP10, word_select=board.GP11, data=board.GP12,
                       sample_rate=16000, bit_depth=32)
buffer = array.array("i", [0] * CHUNK)

while True:
    mic.record(buffer, CHUNK)
    samples = [s >> 14 for s in buffer]
    mean = sum(samples) / CHUNK
    level = sum(abs(s - mean) for s in samples) / CHUNK
    print((level,))          # tuple format so Thonny's plotter draws it
    time.sleep(0.1)
