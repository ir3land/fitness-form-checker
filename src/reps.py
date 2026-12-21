"""Part 10: count squat attempts, with lines set from your standing angle."""

ATTEMPT_DROP = 35
UP_DROP = 12


class RepCounter:
    def __init__(self):
        self.stage = "up"
        self.attempts = 0
        self.calibrate(180)

    def calibrate(self, standing_angle):
        self.attempt_angle = standing_angle - ATTEMPT_DROP
        self.up_angle = standing_angle - UP_DROP

    def update(self, angle):
        if self.stage == "up" and angle < self.attempt_angle:
            self.stage = "down"
        elif self.stage == "down" and angle > self.up_angle:
            self.stage = "up"
            self.attempts += 1
        return self.attempts