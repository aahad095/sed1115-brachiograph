# test_draw_sketch.py  (runs on a laptop)
# Owner: Abdul Ahad
# Designed and run by: Abdul Ahad
# Run from the repo folder with:  python -m unittest discover tests

import unittest

import fakes
from fakes import FakePWM
import config
import kinematics
import servo_driver
import draw_sketch
from servo_translator import translate


def fake_servos():
    return {"shoulder": FakePWM(), "elbow": FakePWM(), "pen": FakePWM()}


def expected_duties(x, y):
    """The shoulder and elbow duty values for a pen target (x, y) in mm."""
    alpha, beta = kinematics.solve(x, y)
    shoulder = servo_driver.joint_to_servo_angle(
        alpha, config.SHOULDER_OFFSET, config.SHOULDER_DIR, config.SHOULDER_LIMITS)
    elbow = servo_driver.joint_to_servo_angle(
        beta, config.ELBOW_OFFSET, config.ELBOW_DIR, config.ELBOW_LIMITS)
    return (translate(shoulder), translate(elbow))


class TestDrawSketch(unittest.TestCase):

    def setUp(self):
        # don't really wait on the laptop
        draw_sketch.wait_ms = lambda ms: None

    def test_every_point_is_in_the_safe_area(self):
        (x_min, x_max), (y_min, y_max) = config.AREA
        for x, y, pen in draw_sketch.HOUSE + draw_sketch.SMILEY + draw_sketch.OUTLINE:
            self.assertTrue(x_min <= x <= x_max and y_min <= y <= y_max)

    def test_every_point_needs_no_servo_clamping(self):
        for x, y, pen in draw_sketch.HOUSE + draw_sketch.SMILEY + draw_sketch.OUTLINE:
            alpha, beta = kinematics.solve(x, y)
            shoulder = config.SHOULDER_OFFSET + config.SHOULDER_DIR * alpha
            elbow = config.ELBOW_OFFSET + config.ELBOW_DIR * beta
            self.assertTrue(config.SHOULDER_LIMITS[0] <= shoulder <= config.SHOULDER_LIMITS[1])
            self.assertTrue(config.ELBOW_LIMITS[0] <= elbow <= config.ELBOW_LIMITS[1])

    def test_points_between_ends_exactly_at_the_target(self):
        points = draw_sketch.points_between(85, 100, 135, 100)
        self.assertEqual(len(points), 50)          # 50 mm in 1 mm steps
        self.assertEqual(points[-1], (135, 100))
        for x, y in points:
            self.assertEqual(y, 100)               # a flat line stays flat

    def test_points_between_zero_length(self):
        self.assertEqual(draw_sketch.points_between(90, 90, 90, 90), [(90, 90)])

    def test_circle_points(self):
        points = draw_sketch.circle_points(110, 140, 40, 0, 360, 72)
        self.assertEqual(len(points), 73)
        self.assertFalse(points[0][2])                 # travel there pen up
        self.assertTrue(points[1][2])                  # then draw
        for x, y, pen in points:
            self.assertAlmostEqual(((x - 110) ** 2 + (y - 140) ** 2) ** 0.5, 40)

    def test_smiley_draws_too(self):
        self.check_drawing(draw_sketch.SMILEY)

    def test_draw_shape_visits_every_corner_and_lifts_the_pen(self):
        self.check_drawing(draw_sketch.HOUSE)

    def test_outline_draws_the_whole_area(self):
        (x0, x1), (y0, y1) = config.AREA
        corners = [(x, y) for x, y, pen in draw_sketch.OUTLINE]
        for corner in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
            self.assertIn(corner, corners)
        self.check_drawing(draw_sketch.OUTLINE)

    def check_drawing(self, shape):
        servos = fake_servos()
        visited = []
        real_move = servo_driver.move_arm

        def record_move(s, alpha, beta):
            real_move(s, alpha, beta)
            visited.append((s["shoulder"].duty, s["elbow"].duty, s["pen"].duty))

        servo_driver.move_arm = record_move
        try:
            draw_sketch.draw_shape(servos, shape)
        finally:
            servo_driver.move_arm = real_move

        pen_down = servo_driver.angle_to_duty(config.PEN_DOWN)
        pen_up = servo_driver.angle_to_duty(config.PEN_UP)
        for x, y, pen in shape:
            shoulder, elbow = expected_duties(x, y)
            wanted_pen = pen_down if pen else pen_up
            self.assertIn((shoulder, elbow, wanted_pen), visited)
        self.assertEqual(servos["pen"].duty, pen_up)   # pen up at the end


if __name__ == "__main__":
    unittest.main()
