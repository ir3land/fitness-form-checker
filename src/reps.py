"""Part 6: count every squat attempt from the knee angle."""

ATTEMPT_ANGLE = 140
UP_ANGLE = 160


class RepCounter:
    def __init__(self, attempt_angle=ATTEMPT_ANGLE, up_angle=UP_ANGLE):
        self.attempt_angle = attempt_angle
        self.up_angle = up_angle
        self.stage = "up"
        self.attempts = 0

    def update(self, angle):
        if self.stage == "up" and angle < self.attempt_angle:
            self.stage = "down"
        elif self.stage == "down" and angle > self.up_angle:
            self.stage = "up"
            self.attempts += 1
        return self.attempts