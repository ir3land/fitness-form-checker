"""Part 3: count reps from a joint angle."""

DOWN_ANGLE = 100
UP_ANGLE = 160


class RepCounter:
    def __init__(self, down_angle=DOWN_ANGLE, up_angle=UP_ANGLE):
        self.down_angle = down_angle
        self.up_angle = up_angle
        self.stage = "up"
        self.count = 0

    def update(self, angle):
        if self.stage == "up" and angle < self.down_angle:
            self.stage = "down"
        elif self.stage == "down" and angle > self.up_angle:
            self.stage = "up"
            self.count += 1
        return self.count