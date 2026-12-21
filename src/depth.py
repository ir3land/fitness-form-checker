"""Part 4: check squat depth for each rep."""
import math

DEPTH_TARGET = -0.15



IMAGE_UP = (0.0, -1.0, 0.0)


def hip_depth(hip, knee, up=IMAGE_UP):
    """How far the hip is below the knee along `up`, per thigh length."""
    thigh = math.dist(hip, knee)
    if thigh == 0:
        return 0.0
    return sum((k - h) * u for h, k, u in zip(hip, knee, up)) / thigh


class UpFinder:
    """Learns which way is up from a standing leg: ankle to hip."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.total = [0.0, 0.0, 0.0]

    def add(self, hip, ankle):
        length = math.dist(hip, ankle)
        if length > 0:
            for axis in range(3):
                self.total[axis] += (hip[axis] - ankle[axis]) / length

    def direction(self):
        length = math.hypot(*self.total)
        if length == 0:
            return IMAGE_UP
        return tuple(value / length for value in self.total)


class DepthChecker:
    def __init__(self, target=DEPTH_TARGET):
        self.target = target
        self.deepest = None
        self.verdict = ""
        self.good = 0

    def update(self, depth, stage):
        """Returns the cue to show on this frame."""
        if stage == "down":
            if self.deepest is None or depth > self.deepest:
                self.deepest = depth
            return "stand up" if self.deepest >= self.target else "go lower"
        if self.deepest is not None:
            if self.deepest >= self.target:
                self.verdict = "good depth"
                self.good += 1
            else:
                self.verdict = "too shallow"
            self.deepest = None
        return ""