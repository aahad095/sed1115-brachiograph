# tests/test_calibrate.py
# Owner: Abdul Ahad
# Designed by: Abdul Ahad
# Tested by:   Abdul Ahad
#
# Laptop tests for the maths in calibrate.py. A pretend jig with servo
# horns that sit differently from config.py makes the "recorded" servo
# angles; the fit must find that jig's numbers again.

import unittest

import fakes  # sets up the import path
import calibrate
import config
import kinematics


def pretend_jig(shoulder, s_off, e_off):
    """Servo angles a jig with these numbers needs at each CAL_POINT."""
    out = []
    for x, y in config.CAL_POINTS:
        alpha, beta = calibrate.joint_angles(x, y, shoulder)
        out.append((s_off + config.SHOULDER_DIR * alpha,
                    e_off + config.ELBOW_DIR * beta))
    return out


class TestCalibrate(unittest.TestCase):

    def test_joint_angles_match_solve(self):
        for x, y in config.CAL_POINTS:
            a1 = calibrate.joint_angles(x, y, config.SHOULDER)
            a2 = kinematics.solve(x, y)
            self.assertAlmostEqual(a1[0], a2[0], places=6)
            self.assertAlmostEqual(a1[1], a2[1], places=6)

    def test_pen_from_servos_round_trip(self):
        offsets = (config.SHOULDER_OFFSET, config.ELBOW_OFFSET)
        for (x, y), (s, e) in zip(config.CAL_POINTS,
                                  pretend_jig(config.SHOULDER, *offsets)):
            px, py = calibrate.pen_from_servos(s, e, offsets, config.SHOULDER)
            self.assertAlmostEqual(px, x, places=6)
            self.assertAlmostEqual(py, y, places=6)

    def test_fit_offsets_finds_horn_error(self):
        # horns 6 and 4 degrees off from config.py
        rec = pretend_jig(config.SHOULDER, config.SHOULDER_OFFSET + 6,
                          config.ELBOW_OFFSET - 4)
        s_off, e_off = calibrate.fit_offsets(list(config.CAL_POINTS), rec)
        self.assertAlmostEqual(s_off, config.SHOULDER_OFFSET + 6, places=6)
        self.assertAlmostEqual(e_off, config.ELBOW_OFFSET - 4, places=6)
        # the old numbers would put the pen far off; the new ones exactly on
        old = (config.SHOULDER_OFFSET, config.ELBOW_OFFSET)
        self.assertGreater(calibrate.error_mm(config.CAL_POINTS, rec, old,
                                              config.SHOULDER), 10)
        self.assertLess(calibrate.error_mm(config.CAL_POINTS, rec,
                                           (s_off, e_off), config.SHOULDER), 0.01)

    def test_fit_full_finds_moved_paper(self):
        shoulder = (config.SHOULDER[0] - 6, config.SHOULDER[1] + 8)
        rec = pretend_jig(shoulder, config.SHOULDER_OFFSET + 3,
                          config.ELBOW_OFFSET + 5)
        got_shoulder, got_off = calibrate.fit_full(list(config.CAL_POINTS), rec)
        self.assertAlmostEqual(got_shoulder[0], shoulder[0], places=2)
        self.assertAlmostEqual(got_shoulder[1], shoulder[1], places=2)
        self.assertAlmostEqual(got_off[0], config.SHOULDER_OFFSET + 3, places=2)
        self.assertAlmostEqual(got_off[1], config.ELBOW_OFFSET + 5, places=2)

    def test_solve_linear(self):
        x = calibrate.solve_linear([[2.0, 1.0], [1.0, 3.0]], [3.0, 5.0])
        self.assertAlmostEqual(x[0], 0.8)
        self.assertAlmostEqual(x[1], 1.4)
        self.assertIsNone(calibrate.solve_linear([[1.0, 2.0], [2.0, 4.0]],
                                                 [1.0, 2.0]))

    def test_cal_points_inside_servo_limits(self):
        for s, e in pretend_jig(config.SHOULDER, config.SHOULDER_OFFSET,
                                config.ELBOW_OFFSET):
            self.assertTrue(config.SHOULDER_LIMITS[0] <= s <= config.SHOULDER_LIMITS[1])
            self.assertTrue(config.ELBOW_LIMITS[0] <= e <= config.ELBOW_LIMITS[1])


if __name__ == "__main__":
    unittest.main()
