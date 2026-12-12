# config.py
# Owner: Abdulelah Aburehla
#
# All the fixed numbers for the project live in this one file.
# There are no functions here. Every other file imports this one.
# Nothing in this file changes while the program is running.
#
# Designed by: Abdulelah Aburehla
# Tested by:   Abdulelah Aburehla (tests/test_servo_logic.py),
#              Abdul Ahad (calibration numbers, tests/test_kinematics.py)
#
# The servo limits, pen angles and button pins still need a final check
# on the jig. Each one has its own GitHub issue.

# const() only exists in MicroPython. On a laptop we use a stand-in
# so the unit tests can still import this file.
try:
    from micropython import const
except ImportError:
    def const(value):
        return value

# ---- Pins (servo pins match Lab 7: J1, J2, J3. Button pins confirmed on the jig, issue #8) ----
PIN_KNOB_X = const(26)      # ADC0, X potentiometer
PIN_KNOB_Y = const(27)      # ADC1, Y potentiometer
PIN_PEN_BUTTON = const(10)  # push button, pulled up (pressed = 0)
PIN_MODE_BUTTON = const(11) # push button, pulled up (pressed = 0)
PIN_SHOULDER = const(0)     # PWM, shoulder servo
PIN_ELBOW = const(1)        # PWM, elbow servo
PIN_PEN = const(2)          # PWM, pen servo

# ---- Timing ----
LOOP_MS = const(20)         # one loop every 20 ms (matches 50 Hz servos)
DEBOUNCE_MS = const(50)     # ignore button changes closer than this
DEBUG_EVERY = const(25)     # print the state every 25 loops (0.5 s)
GC_EVERY = const(50)        # run gc.collect() every 50 loops (1 s)
PWM_FREQ = const(50)        # servo PWM frequency in Hz

# ---- Modes ----
MODE_XY = const(0)          # drawing mode: knobs move the pen in x and y
MODE_JOINT = const(1)       # joint mode: knobs move the servos directly
# Mode the plotter starts in. Drawing mode: X knob = x on the paper,
# Y knob = y on the paper, so the pen draws straight lines (Deliverable D feedback).
# The mode button switches to joint mode (one knob per arm), which draws
# arcs and is only for checking each servo on its own.
START_MODE = MODE_XY

# ---- Knob smoothing ----
BUFFER_SIZE = const(8)      # number of samples in the moving average
DEADBAND = const(200)       # ignore knob changes smaller than this (counts)
MAX_COUNT = const(65535)    # largest value read_u16() can return
KNOB_END_MARGIN = const(1500)  # counts at each end of a knob that count as the end (drawing mode)

# ---- Arm geometry in mm (from the project brief) ----
SHOULDER = (-50.0, 139.5)   # shoulder pivot (x, y) from bottom-left of paper
LA = 155.0                  # shoulder-to-elbow link length
LB = 155.0                  # elbow-to-pen link length

# ---- Safe drawing area in mm: ((x_min, x_max), (y_min, y_max)) ----
# The paper is a letter page in portrait (215.9 x 279.4 mm). The demo asks
# for a rectangle that covers more than half the page, so the area is
# 145 x 250 mm = 60% of the page (the old 100 x 110 mm area was only 18%).
# It is close to the biggest rectangle where every point needs servo angles at least
# 0.5 degrees inside SHOULDER_LIMITS and ELBOW_LIMITS (checked every 2.5 mm,
# see test_kinematics.py), with about 10 mm of paper left around it. Closer
# to the shoulder (x < 60) the elbow would have to fold past its limit.
# It contains the 100 mm square from Lab 7. Issues #11, #16.
AREA = ((60.0, 205.0), (15.0, 265.0))

# ---- Servo limits in degrees: (min, max) ----
# Wide enough for the whole AREA above (it needs shoulder 12.7-121.2 and
# elbow 11.6-102.9 with the calibration below) and still well inside the
# 0-180 range of the servos. The old limits (45-110 and 10-60) were only the
# angles the Lab 7 G-code happened to use, and they shrank the drawing area
# to 18% of the page. Confirm on the jig with tests/pico_test_servos.py that
# the arm hits nothing at these ends (issue #9).
SHOULDER_LIMITS = (10.0, 125.0)
ELBOW_LIMITS = (10.0, 105.0)

# ---- Joint angle -> servo angle ----
# servo angle = OFFSET + DIR * joint angle
#   shoulder servo = alpha - 75
#   elbow servo    = 150 - beta   (the elbow servo turns the opposite way)
# Worked out from the Lab 7 G-code files, which were made for this jig:
# with these numbers line.gcode is a 100 mm line, square.gcode a 100 mm
# square and circle.gcode a 50 mm radius circle (issue #1).
# Every jig's servo horns sit a little differently, so measure them on
# your own jig with calibrate.py and paste the numbers it prints here
# (issue #20).
SHOULDER_OFFSET = -75.0
SHOULDER_DIR = 1
ELBOW_OFFSET = 150.0
ELBOW_DIR = -1

# ---- Pen servo positions in degrees ----
PEN_UP = 0.0                     # from the Lab 7 handout
PEN_DOWN = 30.0                  # from the Lab 7 handout

# ---- Smoothing ----
MAX_STEP_DEG = 2.0               # most a joint may move in one loop (degrees)
MAX_STEP_MM = 1.5                # most the pen may move in one loop in drawing mode (mm)

# ---- Where the arm starts: joint angles for the middle of AREA (132.5, 140) ----
# (servo angles 69.1 and 42.1, inside the limits above)
START_ALPHA = 144.1
START_BETA = 107.9

# ---- calibrate.py: the four marks to put the pen on, in mm ----
# The corners of AREA. Draw a small cross at each with a ruler, measured
# from the bottom-left corner of the paper, before running calibrate.py.
CAL_POINTS = ((60.0, 15.0), (205.0, 15.0), (205.0, 265.0), (60.0, 265.0))
