# Music-Reactive LED Strip (ENGR 1050 final project)

Website: `index.html`, `components.html` and `demo.html`, published with GitHub Pages (Settings → Pages → deploy from `main`, root).

## Running the code (MicroPython in Thonny)
1. Wire it up as in the table on `components.html`.
2. Run `code/test_strip.py` to check the strip.
3. Run `code/test_mic.py` and note the level with no music and with loud music. Put those in `QUIET` and `LOUD` in `code.py`.
4. Save `code/code.py` on the Pico as `main.py`.
# Music-Reactive LED Strip (ENGR 1050 final project)

Website: three pages (`index.html`, `components.html`, `demo.html`) published with GitHub Pages
(Settings → Pages → deploy from `main`, root).

## Running the code on the Pico
1. Install CircuitPython **10.3.0 or newer** for Raspberry Pi Pico (needed for `audioi2sin`).
2. Copy `neopixel.mpy` from the CircuitPython library bundle into `CIRCUITPY/lib/`.
3. Wire it up as in the table on `components.html`.
4. Test each part: run `code/test_strip.py`, then `code/test_mic.py` (set `NOISE_FLOOR` in `code.py` a bit above the quiet-room reading).
5. Copy `code/code.py` to the root of `CIRCUITPY`. It runs on power-up.
