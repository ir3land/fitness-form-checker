"""Part 4: check squat depth for each rep."""
import math

DEPTH_TARGET = 0.0


def hip_depth(hip, knee):
    """How far the hip is below the knee, as a fraction of thigh length."""
    thigh = math.dist(hip, knee)
    if thigh == 0:
        return 0.0
    return (hip[1] - knee[1]) / thigh


class DepthChecker:
    def __init__(self, target=DEPTH_TARGET):
        self.target = target
        self.deepest = None
        self.verdict = ""

    def update(self, depth, stage):
        if stage == "down":
            if self.deepest is None or depth > self.deepest:
                self.deepest = depth
        elif self.deepest is not None:
            good = self.deepest >= self.target
            self.verdict = "good depth" if good else "too shallow"
            self.deepest = None
        return self.verdict