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
