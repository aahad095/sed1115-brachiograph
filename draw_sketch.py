# draw_sketch.py
# Owner: Abdul Ahad
# Designed by: Abdul Ahad
# Tested by:   Abdul Ahad (tests/test_draw_sketch.py)
#
# Draws a sketch by itself, with no knobs: a smiley face, a house, or the
# outline of the whole drawing area (a rectangle, to check the calibration).
# Pick which one with the PICTURE line below.
# This is a separate program for showing off the plotter. It reuses our own
# kinematics.solve() and servo_driver functions, so it draws with exactly the
# same maths and safety limits as main.py.
#
# To run it: upload this file with the other project files, open it in
# Thonny and press Run. (It is NOT called main.py, so it never starts by
# itself when the Pico is plugged in.) Press Stop at any time: the pen lifts
# and the servos go limp.

import math
import time

import config
import kinematics
import servo_driver

# The house, as a list of points in mm: (x, y, pen_down).
# The pen travels in a straight line to each point.
# pen_down = False means "move there with the pen up" (no line).
# Every point is inside the safe area config.AREA (x 60-205, y 15-265).
HOUSE = [
    # walls: a 50 mm square
    (85.0, 100.0, False),    # go to the bottom-left corner
    (135.0, 100.0, True),    # floor
    (135.0, 145.0, True),    # right wall
    (85.0, 145.0, True),     # ceiling
    (85.0, 100.0, True),     # left wall
    # roof: a triangle on top of the walls
    (85.0, 145.0, False),    # go to the top-left corner
    (110.0, 175.0, True),    # up to the peak
    (135.0, 145.0, True),    # down to the top-right corner
    # door
    (104.0, 100.0, False),   # go to the bottom of the door
    (104.0, 125.0, True),    # left side of the door
    (116.0, 125.0, True),    # top of the door
    (116.0, 100.0, True),    # right side of the door
]

def circle_points(cx, cy, r, start_deg, end_deg, count):
    """
    Owner:   Abdul Ahad
    Purpose: Make the points of a circle (or part of one) for a picture.
    Inputs:  cx, cy    - float, centre in mm
             r         - float, radius in mm
             start_deg - float, angle to start at (0 = right, 90 = top)
             end_deg   - float, angle to stop at
             count     - int, how many straight pieces to use
    Returns: list of (x, y, pen_down): the first point has the pen up (so the
             pen travels there without a line), the rest have it down
    How:     For each piece, x = cx + r*cos(angle), y = cy + r*sin(angle).
    Changes: nothing
    """
    points = []
    for i in range(count + 1):
        angle = math.radians(start_deg + (end_deg - start_deg) * i / count)
        x = cx + r * math.cos(angle)
        y = cy + r * math.sin(angle)
        points.append((x, y, i > 0))
    return points


# The smiley face: a 40 mm radius head in the middle of the safe area,
# two small eyes and a smile (the bottom part of a circle).
SMILEY = (circle_points(110.0, 140.0, 40.0, 0, 360, 72)       # head
          + circle_points(95.0, 152.0, 5.0, 0, 360, 16)      # left eye
          + circle_points(125.0, 152.0, 5.0, 0, 360, 16)     # right eye
          + circle_points(110.0, 140.0, 24.0, 210, 330, 24))  # smile

# The outline of the drawing area: the same rectangle the knobs draw when
# each knob is turned from one end stop to the other (demo Part A). If the
# calibration is right, its four sides are straight and meet at the corners.
(_X0, _X1), (_Y0, _Y1) = config.AREA
OUTLINE = [
    (_X0, _Y0, False),   # go to the bottom-left corner with the pen up
    (_X1, _Y0, True),    # bottom side
    (_X1, _Y1, True),    # right side
    (_X0, _Y1, True),    # top side
    (_X0, _Y0, True),    # left side, back to the start
]

PICTURE = SMILEY    # change to HOUSE or OUTLINE to draw those instead

STEP_MM = 1.0       # how far the pen moves each step (mm)
STEP_MS = 20        # time between steps (ms), same as one loop of main.py
PEN_WAIT_MS = 300   # time for the pen servo to go up or down


def wait_ms(ms):
    """
    Owner:   Abdul Ahad
    Purpose: Pause for a number of milliseconds.
    Inputs:  ms - int, milliseconds
    Returns: nothing
    How:     Calls time.sleep_ms(). It is its own function so the laptop
             test can replace it and run without waiting.
    Changes: nothing
    """
    time.sleep_ms(ms)


def points_between(x0, y0, x1, y1):
    """
    Owner:   Abdul Ahad
    Purpose: Split a straight line into small steps so the pen follows it.
    Inputs:  x0, y0 - float, where the pen is now (mm)
             x1, y1 - float, where the pen should go (mm)
    Returns: list of (x, y) tuples, ending exactly at (x1, y1)
    How:     Work out the length of the line, divide it into steps of about
             STEP_MM, and place each point that fraction of the way along.
    Changes: nothing
    """
    length = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
    steps = int(length / STEP_MM)
    if steps < 1:
        steps = 1
    points = []
    for i in range(1, steps + 1):
        f = i / steps
        points.append((x0 + (x1 - x0) * f, y0 + (y1 - y0) * f))
    return points


def move_pen_to(servos, x, y):
    """
    Owner:   Abdul Ahad
    Purpose: Point the arm at one spot on the paper.
    Inputs:  servos - dict from servo_driver.init_servos()
             x, y   - float, target in mm
    Returns: nothing
    How:     clamp_to_area() keeps the spot on the paper, solve() gives the
             joint angles, move_arm() sends them to the servos (with the
             calibration and servo limits). If solve() can't reach it, the
             arm just stays where it is.
    Changes: the shoulder and elbow PWM outputs
    """
    x, y = kinematics.clamp_to_area(x, y)
    angles = kinematics.solve(x, y)
    if angles is not None:
        servo_driver.move_arm(servos, angles[0], angles[1])


def draw_shape(servos, shape):
    """
    Owner:   Abdul Ahad
    Purpose: Draw a whole shape, point by point.
    Inputs:  servos - dict from servo_driver.init_servos()
             shape  - list of (x, y, pen_down), like SMILEY or HOUSE
    Returns: nothing
    How:     Start with the pen up in the middle of the safe area. For each
             point: if the pen needs to go up or down, do that first and
             wait PEN_WAIT_MS; then walk to the point with points_between(),
             one small step every STEP_MS. Lift the pen at the end.
    Changes: all three servo outputs
    """
    (x_min, x_max), (y_min, y_max) = config.AREA
    x = (x_min + x_max) / 2
    y = (y_min + y_max) / 2
    pen_down = False
    servo_driver.set_pen(servos, False)
    move_pen_to(servos, x, y)
    wait_ms(1000)  # give the arm time to reach the start

    for point in shape:
        new_x, new_y, new_pen = point
        if new_pen != pen_down:
            pen_down = new_pen
            servo_driver.set_pen(servos, pen_down)
            wait_ms(PEN_WAIT_MS)
        for step in points_between(x, y, new_x, new_y):
            move_pen_to(servos, step[0], step[1])
            wait_ms(STEP_MS)
        x = new_x
        y = new_y

    servo_driver.set_pen(servos, False)
    wait_ms(PEN_WAIT_MS)


def main():
    """
    Owner:   Abdul Ahad
    Purpose: Entry point: draw the picture once, then stop safely.
    Inputs:  none
    Returns: nothing
    How:     Set up the servos, call draw_shape() with PICTURE. Like main.py,
             the finally block always lifts the pen and lets the servos go
             limp, even if Stop is pressed halfway.
    Changes: all three servo outputs
    """
    servos = servo_driver.init_servos()
    try:
        print("Drawing...")
        draw_shape(servos, PICTURE)
        print("Done!")
    finally:
        servo_driver.set_pen(servos, False)
        wait_ms(PEN_WAIT_MS)
        servo_driver.stop_servos(servos)


if __name__ == "__main__":
    main()
