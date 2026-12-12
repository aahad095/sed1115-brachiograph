# sed1115-brachiograph

SED1115 Group 1 (Abdulelah Aburehla, Abdul Ahad, Claire Bryan) – MicroPython code for a Raspberry Pi Pico that controls a BrachioGraph pen plotter like an Etch a Sketch. Two knobs move the pen, one button lifts or drops the pen, and a second button switches between drawing mode and joint mode.

## What you need

- Raspberry Pi Pico with **MicroPython v1.29.0** (RPI_PICO build) – from micropython.org
- **Thonny 4.x** with the "MicroPython (Raspberry Pi Pico)" interpreter selected
- The lab accessory board (two knobs, two buttons) and the plotter jig
- Only for the laptop tests: **Python 3.12** (any Python 3 works)

**No libraries to install.** Everything we use (`machine`, `time`, `math`, `array`, `gc`, `micropython.const`) is built into the MicroPython firmware, and the laptop tests only use Python's built-in `unittest`.

## Wiring

| What | Pico pin |
|---|---|
| X knob | GP26 (ADC0) |
| Y knob | GP27 (ADC1) |
| Pen button | GP10 (pull-up, pressed = 0) |
| Mode button | GP11 (pull-up, pressed = 0) |
| Shoulder servo | GP0 (J1) |
| Elbow servo | GP1 (J2) |
| Pen servo | GP2 (J3) |

Change any of these in `config.py`.

## How to run it on the Pico

1. In Thonny, open the Files tab and upload these 7 files to the root of the Pico (right-click → **Upload to /**):
   `main.py`, `config.py`, `input_handler.py`, `plotter_state.py`, `kinematics.py`, `servo_driver.py`, `servo_translator.py`
2. Press Run on `main.py`, or unplug and plug the Pico back in (`main.py` starts by itself).
3. The pen starts **up**, in **drawing mode**: the X knob moves the pen left and right, the Y knob moves it up and down, and both arms move together so the pen follows a straight line. Press the pen button to put the pen down.
4. Press the mode button for **joint mode** (X knob = shoulder arm only, Y knob = elbow arm only). Joint mode draws arcs, so it is only for checking each servo. The pen lifts every time the mode changes. `START_MODE` in `config.py` sets which mode it starts in.
5. Twice a second the shell prints a line like
   `mode: draw | knobs: 31890 40211 | x,y mm: 108.7 152.5 | alpha,beta: 153.8 118.2 | pen down: False`
   (alpha and beta are the arm's joint angles from the maths, not the servo angles)
6. Press Stop in Thonny to end. The pen lifts and the servos go limp.

In drawing mode the knobs cover the drawing area x 60–205 mm, y 15–265 mm, measured from the bottom-left corner of a letter page in portrait: 145 × 250 mm, 60% of the page. Each knob's end stop is an edge of the area, so turning the knobs end to end draws its outline:

| Start with both knobs fully left (bottom-left corner), pen down | then |
|---|---|
| X knob fully right | bottom side |
| Y knob fully right | right side |
| X knob fully left | top side |
| Y knob fully left | left side, back to the start |

Lift the pen (pen button) before moving to a new place, so no stray lines are drawn.

## Before a demo: calibrate on your jig (5 minutes)

The servo horns on every jig sit a little differently, so the offsets in `config.py` must be measured on the jig you use, or straight lines come out as arcs (#20).

1. Tape the paper so its left edge is 50 mm right of the shoulder pivot and the pivot is level with the middle of the page (that is where `SHOULDER = (-50.0, 139.5)` puts it).
2. With a ruler, draw a small cross at each corner of the drawing area: (60, 15), (205, 15), (205, 265), (60, 265) mm from the bottom-left corner of the paper.
3. Upload `calibrate.py` with the project files and run it. The knobs now turn the servos directly; the pen button lifts or drops the pen so you can see where it touches.
4. Put the pen tip on each cross in turn and press the **mode** button to record it.
5. Paste the lines it prints into `config.py`, upload `config.py` again and run `python -m unittest discover tests` on a laptop.
6. Check: run `draw_sketch.py` with `PICTURE = OUTLINE`. It should draw the area as a rectangle with straight sides.

## Demo: draw a sketch by itself (smiley face or house)

`draw_sketch.py` draws a picture with no knobs, using the same maths and safety limits as `main.py`. It can draw a **smiley face** (the default) or a **house** (walls, roof and door).

1. Upload `draw_sketch.py` along with the 7 project files.
2. Open `draw_sketch.py` in Thonny and press Run. It takes about 13 seconds.
3. Press Stop at any time: the pen lifts and the servos go limp.

To draw the house instead, change the line `PICTURE = SMILEY` to `PICTURE = HOUSE`. `PICTURE = OUTLINE` draws the outline of the whole drawing area (the calibration check). It is not called `main.py`, so it never starts by itself. Every point of a picture must stay inside x 60–205, y 15–265 mm.

## Calibration (joint angle → servo angle)

```
shoulder servo = alpha - 75
elbow servo    = 150 - beta
```

We worked these out from the Lab 7 G-code files, which the course made for this jig. With these numbers `square.gcode` is exactly a 100 mm square (x 58–158, y 89.5–189.5), `line.gcode` a 100 mm line and `circle.gcode` a 50 mm radius circle. `tests/test_kinematics.py` checks that our `solve()` gives the same servo angles as `square.gcode` at all four corners (within 0.1°). They are stored in `config.py` as `SHOULDER_OFFSET`, `SHOULDER_DIR`, `ELBOW_OFFSET` and `ELBOW_DIR`. On a real jig, measure the offsets with `calibrate.py` (see above).

## How to run the tests

Laptop tests (no Pico needed), from the repo folder:

```
python -m unittest discover tests
```

All 66 should pass. They cover every function that doesn't need hardware, the calibration against the Lab 7 G-code, the calibration fit in `calibrate.py`, the knob rectangle (straight sides, more than half the page), plus fake-hardware checks of the buttons, servos and the whole loop.

On-Pico tests: upload the project files plus the test file, then Run it in Thonny.

| File | Test | What to do |
|---|---|---|
| `tests/pico_test_inputs.py` | T1, T2 | Turn each knob end to end, press each button 20 times, hold it 2 s |
| `tests/pico_test_servos.py` | T3, T5 | Watch the arm sweep each joint and the pen go down/up 10 times |

## Files

| File | Owner | What it does |
|---|---|---|
| `main.py` | Abdulelah | Set-up and the 20 ms loop |
| `config.py` | Abdulelah | Pins, timing, geometry, servo limits, safe area |
| `input_handler.py` | Claire | Knob smoothing (8-sample average + deadband), button debounce |
| `plotter_state.py` | Claire | The state dict, pen/mode toggling, debug print, garbage collection |
| `kinematics.py` | Abdul Ahad | Knob counts → mm → shoulder and elbow angles, straight-line stepping, smoothing |
| `servo_driver.py` | Abdulelah | Offsets, limits and PWM output for the three servos |
| `draw_sketch.py` | Abdul Ahad | Demo: draws a smiley face, a house or the area outline by itself (no knobs) |
| `calibrate.py` | Abdul Ahad | Measures the servo offsets on your jig and prints the lines for `config.py` |
| `servo_translator.py` | **course material** | `translate()`: safe angle → duty_u16 (see below) |
| `tests/` | all | Laptop unit tests and on-Pico tests (owner of each is in its header) |
| `lab7/` | all | Our Lab 7 G-code plotter, kept for reference. Not part of the project. |

## Reused code and credits

- **`servo_translator.py` is NOT our code.** It is the `translate()` function given to us by the SED1115 teaching team in Lab 6. We use it unchanged as the safety function for every servo command (it clamps the angle to 0–180° and returns a duty value between 0.5 ms and 2.5 ms).
- **MicroPython** (MIT License, github.com/micropython/micropython) – the firmware and its built-in modules.
- **BrachioGraph** by D. Procida (MIT License, github.com/evildmp/BrachioGraph) – we used the idea of solving the arm angles with the law of cosines. No code was copied; the formulas are from our project brief.
- All other files were written by our group, with help from generative AI (Claude, by Anthropic), which our course allows. See our Deliverable C report for details.

## Demo photos

Photos of the drawings from the December 1 demo (made before PR #55), the jig and the board, with what each one shows and why the lines came out as arcs: [docs/demo-2026-12-01](docs/demo-2026-12-01/README.md).

## Status

**Orange.** The code is complete and all 66 laptop unit tests pass. Since the Dec 1 demo: the plotter starts in drawing mode, the drawing area is 60% of the page, the knob end stops land exactly on its corners, and `calibrate.py` measures the servo offsets on the jig (#20). It becomes Green once the outline is drawn straight on the jig after calibrating and the on-jig tests are recorded.

Open issues (see the Issues tab):

- **Drawing mode lines are curved on the real jig; calibration not confirmed (#20)**
- On-jig tests: T1/T2 (#7), T3 (#9), T5 (#10), T6 (#12), T7 (#13), T8 (#14)
- Check that the paper covers the safe area (#11)
- The safe area was limited to 100 × 110 mm by the servo limits (#16): now 145 × 250 mm, to confirm on the jig

Closed issues, each with what went wrong (or what was added) and how it was tested:

- Past errors: #1 calibration missing, #2 joint mode angles, #3 safe area, #4 tests folder, #5 Lab 7 files on `main`, #6 duplicate README, #15 fast knob turn bowed a line
- Confirmed on the jig: #8 button pins
- Added for the demo: #18 sketch program, #19 start in joint mode

Every file has a header saying who designed it and who tested it.

Our own code is under the MIT License (see LICENSE).
