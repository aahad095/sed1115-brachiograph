# kinematics.py
# Owner: Abdul Ahad
# Designed by: Abdul Ahad
# Tested by:   Abdul Ahad (tests/test_kinematics.py, test T4)
#
# All the maths: turns knob counts into a point on the paper, keeps that
# point inside the safe area, and works out the shoulder and elbow angles.
# This file uses no hardware, so it runs the same on a laptop for testing.
#
# The inverse kinematics idea (law of cosines on the two arm links) comes
# from D. Procida's BrachioGraph project (MIT License,
# github.com/evildmp/BrachioGraph). No code was copied from it; the formulas
# below are the ones from our project brief.

import math
import config

RAD_TO_DEG = 180.0 / math.pi   # multiply radians by this to get degrees


def clamp(value, low, high):
    """
    Owner:   Abdul Ahad
    Purpose: Keep a number between two limits.
    Inputs:  value - float or int, the number to check
             low   - the smallest value allowed
             high  - the largest value allowed
    Returns: value if it is inside the limits, otherwise low or high
    How:     If value < low return low. If value > high return high.
             Otherwise return value. (servo_driver.py reuses this.)
    Changes: nothing
    """
    if value < low:
        return low
    if value > high:
        return high
    return value


def count_to_mm(count, low_mm, high_mm):
    """
    Owner:   Abdul Ahad
    Purpose: Turn one knob count into a distance along one axis.
    Inputs:  count   - int 0-65535 from the knob
             low_mm  - float, position in mm when the knob is fully down
             high_mm - float, position in mm when the knob is fully up
    Returns: float, position in mm between low_mm and high_mm
    How:     Straight-line scaling, with the last config.KNOB_END_MARGIN
             counts at each end of the knob counting as the end:
             f = (count - margin) / (MAX_COUNT - 2 * margin), kept in 0..1
             position = low_mm + f * (high_mm - low_mm)
             A real knob never quite reads 0 or 65535 (noise), so without
             the margin the pen would stop a few mm short of each corner.
             With it, turning a knob to its end stop always lands exactly
             on the edge of the area, so the four corners of the rectangle
             are easy to hit (Deliverable D feedback).
    Changes: nothing
    """
    margin = config.KNOB_END_MARGIN
    f = (count - margin) / (config.MAX_COUNT - 2 * margin)
    f = clamp(f, 0.0, 1.0)
    return low_mm + f * (high_mm - low_mm)


def count_to_angle(count, min_deg, max_deg):
    """
    Owner:   Abdul Ahad
    Purpose: Turn one knob count straight into a joint angle (joint mode).
    Inputs:  count   - int 0-65535 from the knob
             min_deg - float, angle when the knob is fully down
             max_deg - float, angle when the knob is fully up
    Returns: float, angle in degrees between min_deg and max_deg
    How:     Same straight-line scaling as count_to_mm(), but in degrees.
    Changes: nothing
    """
    return min_deg + (count / config.MAX_COUNT) * (max_deg - min_deg)


def servo_to_joint(servo_angle, offset, direction):
    """
    Owner:   Abdul Ahad
    Purpose: Turn a servo angle back into a joint angle (used in joint mode).
    Inputs:  servo_angle - float, degrees
             offset      - float, calibration offset from config
             direction   - 1 or -1, from config
    Returns: float, joint angle in degrees
    How:     Undo servo = offset + direction * joint:
             joint = (servo_angle - offset) * direction
             (direction is 1 or -1, so multiplying is the same as dividing)
    Changes: nothing
    """
    return (servo_angle - offset) * direction


def to_mm(x_count, y_count):
    """
    Owner:   Abdul Ahad
    Purpose: Turn both knob counts into a pen position on the paper.
    Inputs:  x_count, y_count - int 0-65535, smoothed knob counts
    Returns: tuple (x, y), floats in mm from the bottom-left of the paper
    How:     Call count_to_mm() once for x and once for y, using the limits
             stored in config.AREA.
    Changes: nothing
    """
    x_limits = config.AREA[0]
    y_limits = config.AREA[1]
    x = count_to_mm(x_count, x_limits[0], x_limits[1])
    y = count_to_mm(y_count, y_limits[0], y_limits[1])
    return (x, y)


def clamp_to_area(x, y):
    """
    Owner:   Abdul Ahad
    Purpose: Make sure the pen target never leaves the safe drawing area.
    Inputs:  x, y - float, pen target in mm
    Returns: tuple (x, y), floats in mm, moved to the edge if they were outside
    How:     Call clamp() on x with the x limits and on y with the y limits
             from config.AREA.
    Changes: nothing
    """
    x_limits = config.AREA[0]
    y_limits = config.AREA[1]
    x = clamp(x, x_limits[0], x_limits[1])
    y = clamp(y, y_limits[0], y_limits[1])
    return (x, y)


def distance_from_shoulder(x, y):
    """
    Owner:   Abdul Ahad
    Purpose: Find how far the pen target is from the shoulder pivot.
    Inputs:  x, y - float, pen target in mm
    Returns: float d, distance in mm
    How:     Pythagoras using config.SHOULDER:
             d = sqrt((x + 50)^2 + (y - 139.5)^2)
    Changes: nothing
    """
    dx = x - config.SHOULDER[0]
    dy = y - config.SHOULDER[1]
    return math.sqrt(dx * dx + dy * dy)


def elbow_angle(d):
    """
    Owner:   Abdul Ahad
    Purpose: Work out the elbow angle (beta) for a given reach.
    Inputs:  d - float, shoulder-to-pen distance in mm
    Returns: float beta, in degrees
    How:     Law of cosines:
             beta = 180 - acos((LA^2 + LB^2 - d^2) / (2 * LA * LB))
             then convert from radians to degrees.
             The acos input is clamped to -1..1 so a rounding error can't
             crash math.acos().
    Changes: nothing
    """
    la = config.LA
    lb = config.LB
    cos_value = (la * la + lb * lb - d * d) / (2 * la * lb)
    cos_value = clamp(cos_value, -1.0, 1.0)
    return 180.0 - math.acos(cos_value) * RAD_TO_DEG


def shoulder_angle(x, y, d):
    """
    Owner:   Abdul Ahad
    Purpose: Work out the shoulder angle (alpha) for a pen target.
    Inputs:  x, y - float, pen target in mm
             d    - float, shoulder-to-pen distance in mm
    Returns: float alpha, in degrees
    How:     alpha = 90 + atan2(y - 139.5, x + 50)
                        + acos((LA^2 + d^2 - LB^2) / (2 * LA * d))
             with both parts converted from radians to degrees.
             d must not be 0 (solve() checks this first).
    Changes: nothing
    """
    la = config.LA
    lb = config.LB
    dx = x - config.SHOULDER[0]
    dy = y - config.SHOULDER[1]

    direction = math.atan2(dy, dx) * RAD_TO_DEG

    cos_value = (la * la + d * d - lb * lb) / (2 * la * d)
    cos_value = clamp(cos_value, -1.0, 1.0)
    inner = math.acos(cos_value) * RAD_TO_DEG

    return 90.0 + direction + inner


def solve(x, y):
    """
    Owner:   Abdul Ahad
    Purpose: Turn a pen position into the two joint angles.
    Inputs:  x, y - float, pen target in mm
    Returns: tuple (alpha, beta) in degrees, or None if the arm can't reach
    How:     Call distance_from_shoulder(). If d is 0 or bigger than LA + LB,
             return None. Otherwise call shoulder_angle() and elbow_angle()
             and return both.
    Changes: nothing
    """
    d = distance_from_shoulder(x, y)
    if d == 0 or d > config.LA + config.LB:
        return None
    alpha = shoulder_angle(x, y, d)
    beta = elbow_angle(d)
    return (alpha, beta)


def limit_step(old, new, max_step):
    """
    Owner:   Abdul Ahad
    Purpose: Stop a joint from jumping too far in one loop (smoothing).
    Inputs:  old      - float, the angle sent last loop (degrees)
             new      - float, the angle we want now (degrees)
             max_step - float, the biggest change allowed in one loop
    Returns: float, an angle no more than max_step away from old
    How:     If new is within max_step of old, return new. Otherwise return
             old plus or minus max_step, moving towards new.
    Changes: nothing
    """
    if new > old + max_step:
        return old + max_step
    if new < old - max_step:
        return old - max_step
    return new


def pen_position(alpha, beta):
    """
    Owner:   Abdul Ahad
    Purpose: Work out where the pen is from the two joint angles
             (the opposite of solve()).
    Inputs:  alpha, beta - float, joint angles in degrees
    Returns: tuple (x, y), floats in mm
    How:     Walk from the shoulder along the first link, then along the
             second link, using sin and cos.
    Changes: nothing
    """
    a = math.radians(alpha - 90)
    b = math.radians(alpha - 90 - beta)
    x = config.SHOULDER[0] + config.LA * math.cos(a) + config.LB * math.cos(b)
    y = config.SHOULDER[1] + config.LA * math.sin(a) + config.LB * math.sin(b)
    return (x, y)


def limit_move(old_x, old_y, new_x, new_y, max_mm):
    """
    Owner:   Abdul Ahad
    Purpose: Keep the pen on a straight line when a knob is turned fast.
    Inputs:  old_x, old_y - float, where the pen is now (mm)
             new_x, new_y - float, where the knobs want it (mm)
             max_mm       - float, the furthest the pen may go in one loop
    Returns: tuple (x, y): the target, or a point max_mm along the straight
             line towards it if the target is further away than that
    How:     Work out the distance. If it is more than max_mm, go only the
             fraction max_mm / distance of the way.
    Changes: nothing
    """
    dx = new_x - old_x
    dy = new_y - old_y
    distance = math.sqrt(dx * dx + dy * dy)
    if distance <= max_mm:
        return (new_x, new_y)
    f = max_mm / distance
    return (old_x + dx * f, old_y + dy * f)


def get_target_angles(state, x_count, y_count):
    """
    Owner:   Abdul Ahad
    Purpose: Decide which joint angles the knobs are asking for, in either mode.
    Inputs:  state            - the live state dict
             x_count, y_count - int 0-65535, smoothed knob counts
    Returns: tuple (alpha, beta), floats in degrees
    How:     Joint mode: call count_to_angle() for each knob with the servo
             limits from config, then servo_to_joint() so the state always
             holds joint angles. Drawing mode: call to_mm(), clamp_to_area(),
             then limit_move() so the pen heads for the target in a straight
             line, and solve(). If solve() returns None, keep the angles already
             in the state so the arm just holds still.
    Changes: state["x"], state["y"] (drawing mode only)
    """
    if state["mode"] == config.MODE_JOINT:
        shoulder = count_to_angle(x_count, config.SHOULDER_LIMITS[0],
                                  config.SHOULDER_LIMITS[1])
        elbow = count_to_angle(y_count, config.ELBOW_LIMITS[0],
                               config.ELBOW_LIMITS[1])
        alpha = servo_to_joint(shoulder, config.SHOULDER_OFFSET,
                               config.SHOULDER_DIR)
        beta = servo_to_joint(elbow, config.ELBOW_OFFSET, config.ELBOW_DIR)
        return (alpha, beta)

    # drawing mode
    x, y = to_mm(x_count, y_count)
    x, y = clamp_to_area(x, y)
    state["x"] = x
    state["y"] = y

    # step towards the target in a straight line (keeps lines straight)
    pen_x, pen_y = pen_position(state["alpha"], state["beta"])
    x, y = limit_move(pen_x, pen_y, x, y, config.MAX_STEP_MM)

    angles = solve(x, y)
    if angles is None:
        return (state["alpha"], state["beta"])   # hold still
    return angles
