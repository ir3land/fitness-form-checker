"""Part 10b: judge squat depth in three bands and keep "up" current."""
import math

DEPTH_TARGET = 0.0
BORDERLINE = 0.10
RELEARN = 0.05
SAME_UP = 0.90
MOVED_FRAMES = 10
IMAGE_UP = (0.0, -1.0, 0.0)


def unit(arrow):
    """The same direction with length 1."""
    length = math.hypot(*arrow)
    if length == 0:
        return IMAGE_UP
    return tuple(value / length for value in arrow)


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


class UpKeeper:
    """Holds the current "up" and nudges it toward each standing frame."""

    def __init__(self):
        self.up = IMAGE_UP
        self.off_frames = 0

    def set(self, up):
        self.up = up
        self.off_frames = 0

    def follow(self, hip, ankle):
        """Call on standing frames. Returns True if the camera has moved."""
        now = unit([h - a for h, a in zip(hip, ankle)])
        agreement = sum(u * n for u, n in zip(self.up, now))
        if agreement < SAME_UP:
            self.off_frames += 1
            return self.off_frames >= MOVED_FRAMES
        self.off_frames = 0
        self.up = unit([u + RELEARN * (n - u) for u, n in zip(self.up, now)])
        return False


class DepthChecker:
    def __init__(self, target=DEPTH_TARGET, band=BORDERLINE,
                 rise_cue="stand up"):
        self.target = target
        self.rise_cue = rise_cue
        self.band = band
        self.deepest = None
        self.verdict = ""
        self.good = 0
        self.borderline = 0

    def grade(self, depth):
        if depth >= self.target:
            return "good depth"
        if depth >= self.target - self.band:
            return "borderline"
        return "too shallow"

    def update(self, depth, stage):
        """Returns the cue to show on this frame."""
        if stage == "down":
            if self.deepest is None or depth > self.deepest:
                self.deepest = depth
            grade = self.grade(self.deepest)
            if grade == "good depth":
                return self.rise_cue
            return "a little lower" if grade == "borderline" else "go lower"
        if self.deepest is not None:
            self.verdict = self.grade(self.deepest)
            if self.verdict == "good depth":
                self.good += 1
            elif self.verdict == "borderline":
                self.borderline += 1
            self.deepest = None
        return ""
