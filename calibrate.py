# calibrate.py
# Owner: Abdul Ahad
# Designed by: Abdul Ahad
# Tested by:   Abdul Ahad (tests/test_calibrate.py), whole team on the jig
#
# Measures the servo offsets on OUR jig, so drawing mode draws straight
# lines (issue #20). The offsets in config.py came from the Lab 7 G-code
# files, but every jig's servo horns sit a little differently, so on our jig
# a straight line in x came out as an arc.
#
# How to use it (about 5 minutes):
#   1. Tape the paper in place. With a ruler, draw a small cross at each of
#      the four points in config.CAL_POINTS (measured in mm from the
#      bottom-left corner of the paper): the corners of the drawing area.
#   2. Upload this file with the other project files, open it in Thonny and
#      press Run.
#   3. The knobs now turn the servos directly: X knob = shoulder servo,
#      Y knob = elbow servo. The pen button lifts or drops the pen, so you
#      can check exactly where it touches.
#   4. Put the pen tip on the cross the shell asks for, then press the MODE
#      button to record it. Do the same for all four crosses.
#   5. The shell prints new lines for config.py. Paste them in, save, upload
#      config.py again, and run main.py. Then run draw_sketch.py with
#      PICTURE = OUTLINE to check: it should draw the area as a rectangle.
#
# The maths (fit_offsets, fit_full) uses no hardware, so it is unit tested
# on a laptop.

import math
import time

import config
import kinematics


def joint_angles(x, y, shoulder):
    """
    Owner:   Abdul Ahad
    Purpose: Same as kinematics.solve(), but with the shoulder pivot passed
             in, so the fit can try other shoulder positions.
    Inputs:  x, y     - float, pen position in mm
             shoulder - tuple (sx, sy), shoulder pivot in mm
    Returns: tuple (alpha, beta) in degrees, or None if out of reach
    How:     Law of cosines, exactly as in kinematics.py.
    Changes: nothing
    """
    la = config.LA
    lb = config.LB
    dx = x - shoulder[0]
    dy = y - shoulder[1]
    d = math.sqrt(dx * dx + dy * dy)
    if d == 0 or d > la + lb:
        return None
    direction = math.degrees(math.atan2(dy, dx))
    cos_inner = kinematics.clamp((la * la + d * d - lb * lb) / (2 * la * d), -1.0, 1.0)
    alpha = 90.0 + direction + math.degrees(math.acos(cos_inner))
    beta = kinematics.elbow_angle(d)
    return (alpha, beta)


def pen_from_servos(s_servo, e_servo, offsets, shoulder):
    """
    Owner:   Abdul Ahad
    Purpose: Where the pen really is for two servo angles (to check a fit).
    Inputs:  s_servo, e_servo - float, servo angles in degrees
             offsets          - tuple (shoulder_offset, elbow_offset)
             shoulder         - tuple (sx, sy), shoulder pivot in mm
    Returns: tuple (x, y) in mm
    How:     Undo servo = offset + dir * joint, then walk along both links
             (same as kinematics.pen_position()).
    Changes: nothing
    """
    alpha = kinematics.servo_to_joint(s_servo, offsets[0], config.SHOULDER_DIR)
    beta = kinematics.servo_to_joint(e_servo, offsets[1], config.ELBOW_DIR)
    a = math.radians(alpha - 90)
    b = math.radians(alpha - 90 - beta)
    x = shoulder[0] + config.LA * math.cos(a) + config.LB * math.cos(b)
    y = shoulder[1] + config.LA * math.sin(a) + config.LB * math.sin(b)
    return (x, y)


def error_mm(points, servo_angles, offsets, shoulder):
    """
    Owner:   Abdul Ahad
    Purpose: How far off a calibration is, in mm on the paper.
    Inputs:  points       - list of (x, y), the crosses in mm
             servo_angles - list of (shoulder_servo, elbow_servo) recorded
             offsets      - tuple (shoulder_offset, elbow_offset)
             shoulder     - tuple (sx, sy)
    Returns: float, the largest distance between a cross and where the
             calibration says the pen was when it was recorded
    Changes: nothing
    """
    worst = 0.0
    for (x, y), (s, e) in zip(points, servo_angles):
        px, py = pen_from_servos(s, e, offsets, shoulder)
        dist = math.sqrt((px - x) ** 2 + (py - y) ** 2)
        if dist > worst:
            worst = dist
    return worst


def fit_offsets(points, servo_angles, shoulder=None):
    """
    Owner:   Abdul Ahad
    Purpose: Find the two servo offsets from the recorded points.
    Inputs:  points       - list of (x, y), the crosses in mm
             servo_angles - list of (shoulder_servo, elbow_servo) in degrees
             shoulder     - tuple (sx, sy), default config.SHOULDER
    Returns: tuple (shoulder_offset, elbow_offset) in degrees
    How:     For each point, solve the joint angles, then
             offset = servo - dir * joint. The best offset (least squares)
             is the average over the points.
    Changes: nothing
    """
    if shoulder is None:
        shoulder = config.SHOULDER
    s_sum = 0.0
    e_sum = 0.0
    for (x, y), (s, e) in zip(points, servo_angles):
        alpha, beta = joint_angles(x, y, shoulder)
        s_sum += s - config.SHOULDER_DIR * alpha
        e_sum += e - config.ELBOW_DIR * beta
    n = len(points)
    return (s_sum / n, e_sum / n)


def solve_linear(a, b):
    """
    Owner:   Abdul Ahad
    Purpose: Solve a small system a * x = b (Gaussian elimination).
    Inputs:  a - list of n lists of n floats; b - list of n floats
    Returns: list of n floats, or None if the system has no single answer
    Changes: nothing (works on copies)
    """
    n = len(b)
    m = [list(a[i]) + [b[i]] for i in range(n)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[pivot][col]) < 1e-12:
            return None
        m[col], m[pivot] = m[pivot], m[col]
        for r in range(n):
            if r != col:
                f = m[r][col] / m[col][col]
                for c in range(col, n + 1):
                    m[r][c] -= f * m[col][c]
    return [m[i][n] / m[i][i] for i in range(n)]


def fit_full(points, servo_angles, rounds=20):
    """
    Owner:   Abdul Ahad
    Purpose: Find the shoulder pivot position AND the two offsets, for when
             the paper is not exactly where config.SHOULDER says.
    Inputs:  points       - list of at least 3 (x, y) crosses in mm
             servo_angles - list of (shoulder_servo, elbow_servo) in degrees
             rounds       - int, Gauss-Newton rounds
    Returns: tuple (shoulder, offsets): ((sx, sy), (s_off, e_off))
    How:     Gauss-Newton least squares on the four numbers, starting from
             config.SHOULDER: the error for each point is predicted servo
             angle minus recorded servo angle. Slopes are found by nudging
             each number by a small amount.
    Changes: nothing
    """
    sx, sy = config.SHOULDER
    s_off, e_off = fit_offsets(points, servo_angles)
    p = [sx, sy, s_off, e_off]

    def residuals(q):
        out = []
        for (x, y), (s, e) in zip(points, servo_angles):
            angles = joint_angles(x, y, (q[0], q[1]))
            if angles is None:
                return None
            out.append(q[2] + config.SHOULDER_DIR * angles[0] - s)
            out.append(q[3] + config.ELBOW_DIR * angles[1] - e)
        return out

    for _ in range(rounds):
        r = residuals(p)
        if r is None:
            break
        jac = []
        for k in range(4):
            q = list(p)
            q[k] += 0.01
            rk = residuals(q)
            if rk is None:
                return ((p[0], p[1]), (p[2], p[3]))
            jac.append([(rk[i] - r[i]) / 0.01 for i in range(len(r))])
        # normal equations: (J^T J) step = -J^T r
        jtj = [[sum(jac[i][t] * jac[j][t] for t in range(len(r)))
                for j in range(4)] for i in range(4)]
        jtr = [-sum(jac[i][t] * r[t] for t in range(len(r))) for i in range(4)]
        step = solve_linear(jtj, jtr)
        if step is None:
            break
        p = [p[i] + step[i] for i in range(4)]
        if max(abs(v) for v in step) < 1e-6:
            break
    return ((p[0], p[1]), (p[2], p[3]))


def report(points, servo_angles):
    """
    Owner:   Abdul Ahad
    Purpose: Print the lines to paste into config.py.
    Inputs:  points, servo_angles - as for fit_offsets()
    Returns: tuple (offsets, error in mm) for the offsets-only fit
    Changes: nothing (prints to the shell)
    """
    old = (config.SHOULDER_OFFSET, config.ELBOW_OFFSET)
    print("Old offsets: max error %.1f mm" %
          error_mm(points, servo_angles, old, config.SHOULDER))
    offsets = fit_offsets(points, servo_angles)
    err = error_mm(points, servo_angles, offsets, config.SHOULDER)
    print("New offsets: max error %.1f mm" % err)
    print("---- paste into config.py ----")
    print("SHOULDER_OFFSET = %.1f" % offsets[0])
    print("ELBOW_OFFSET = %.1f" % offsets[1])
    if err > 3.0 and len(points) >= 3:
        shoulder, offsets2 = fit_full(points, servo_angles)
        err2 = error_mm(points, servo_angles, offsets2, shoulder)
        print("---- error is still over 3 mm: the paper is probably not")
        print("     where config.SHOULDER says. With the shoulder moved too")
        print("     (max error %.1f mm), use these four lines instead:" % err2)
        print("SHOULDER = (%.1f, %.1f)" % shoulder)
        print("SHOULDER_OFFSET = %.1f" % offsets2[0])
        print("ELBOW_OFFSET = %.1f" % offsets2[1])
        print("     then run the laptop tests: if the AREA test fails,")
        print("     move the paper instead and run calibrate.py again.")
    return (offsets, err)


def main():
    """
    Owner:   Abdul Ahad
    Purpose: Run the calibration on the jig (see the steps at the top).
    Inputs:  none
    Returns: nothing
    How:     Knobs set the two servo angles directly (inside the servo
             limits, 2 degrees per loop at most). Pen button toggles the
             pen; mode button records the servo angles for the next cross.
             After the last cross, report() prints the new numbers. The
             finally block lifts the pen and lets the servos go limp.
    Changes: all three servo outputs
    """
    import input_handler
    import plotter_state
    import servo_driver

    inputs = input_handler.init_inputs()
    servos = servo_driver.init_servos()
    state = plotter_state.make_state()
    servo_driver.set_pen(servos, False)
    s_now = (config.SHOULDER_LIMITS[0] + config.SHOULDER_LIMITS[1]) / 2
    e_now = (config.ELBOW_LIMITS[0] + config.ELBOW_LIMITS[1]) / 2
    recorded = []
    points = list(config.CAL_POINTS)
    print("Calibration. Put the pen on cross 1 at", points[0],
          "then press the MODE button.")
    loops = 0
    try:
        while len(recorded) < len(points):
            start = time.ticks_ms()
            x_count, y_count, pen_pressed, mode_pressed = \
                input_handler.read_inputs(inputs, state, start)
            plotter_state.update_pen(state, pen_pressed)
            s_want = kinematics.count_to_angle(x_count, *config.SHOULDER_LIMITS)
            e_want = kinematics.count_to_angle(y_count, *config.ELBOW_LIMITS)
            s_now = kinematics.limit_step(s_now, s_want, config.MAX_STEP_DEG)
            e_now = kinematics.limit_step(e_now, e_want, config.MAX_STEP_DEG)
            servos["shoulder"].duty_u16(servo_driver.angle_to_duty(s_now))
            servos["elbow"].duty_u16(servo_driver.angle_to_duty(e_now))
            servo_driver.set_pen(servos, state["pen_down"])
            if mode_pressed:
                recorded.append((s_now, e_now))
                print("Cross %d recorded: shoulder servo %.1f, elbow servo %.1f"
                      % (len(recorded), s_now, e_now))
                if len(recorded) < len(points):
                    print("Now put the pen on cross %d at %s and press MODE."
                          % (len(recorded) + 1, points[len(recorded)]))
            loops += 1
            if loops % 25 == 0:
                print("servo angles: shoulder %.1f  elbow %.1f  pen down: %s"
                      % (s_now, e_now, state["pen_down"]))
            used = time.ticks_diff(time.ticks_ms(), start)
            if used < config.LOOP_MS:
                time.sleep_ms(config.LOOP_MS - used)
        report(points, recorded)
    finally:
        servo_driver.set_pen(servos, False)
        time.sleep_ms(300)
        servo_driver.stop_servos(servos)


if __name__ == "__main__":
    main()
