"""Part 11: everything that is specific to squats."""
import math

from angles import LEGS, P, angle_at, leg_points, world_points
from depth import DepthChecker, UpFinder, UpKeeper, hip_depth
from ready import inside_frame
from reps import RepCounter
from smooth import PointSmoother

MIN_LEG_VISIBILITY = 0.5
MAX_BODY_SPAN = 0.85
UPRIGHT = 0.85
PART_NAMES = ("hips", "knees", "feet")


def upright(upper, lower):
    """1.0 when `lower` is straight below `upper`, 0.0 when they are level."""
    length = math.dist(upper, lower)
    if length == 0:
        return 0.0
    return (lower[1] - upper[1]) / length


def view_problem(landmarks, side):
    """What stops the camera seeing the legs, or None if it sees them."""
    for leg in LEGS.values():
        for i, name in zip(leg, PART_NAMES):
            if not inside_frame(landmarks[i]):
                return f"step back: {name} out of frame"
    top = min(landmarks[P.LEFT_SHOULDER].y, landmarks[P.RIGHT_SHOULDER].y)
    bottom = max(landmarks[P.LEFT_ANKLE].y, landmarks[P.RIGHT_ANKLE].y)
    if bottom - top > MAX_BODY_SPAN:
        return "step back: too close"
    for i, name in zip(LEGS[side], PART_NAMES):
        if (landmarks[i].visibility or 0) < MIN_LEG_VISIBILITY:
            return f"{name} hidden: move or turn"
    return None


def start_problem(landmarks, world_landmarks, side):
    """The first thing wrong with the starting pose, or None if it is fine."""
    problem = view_problem(landmarks, side)
    if problem:
        return problem
    for leg_side in LEGS:
        hip, knee, ankle = world_points(world_landmarks, leg_side)
        if upright(hip, knee) < UPRIGHT or upright(knee, ankle) < UPRIGHT:
            return "stand up straight to start"
    return None


class Squat:
    """The tracker calls these methods. It knows nothing else about squats."""

    def __init__(self):
        self.counter = RepCounter()
        self.checker = DepthChecker()
        self.smoother = PointSmoother()
        self.up_finder = UpFinder()
        self.keeper = UpKeeper()
        self.standing = []

    def points(self, landmarks, world, width, height):
        """Which side to measure, its pixel points and its 3D points."""
        side, flat = leg_points(landmarks, width, height)
        return side, flat, world_points(world, side)

    def view_problem(self, landmarks, side):
        return view_problem(landmarks, side)

    def start_problem(self, landmarks, world, side):
        return start_problem(landmarks, world, side)

    def hold(self, raw):
        """One good frame of the hold. Returns text to add to "hold still"."""
        self.up_finder.add(raw[0], raw[2])
        self.standing.append(angle_at(*raw))
        return f"(knee {self.standing[-1]:.0f})"

    def reset(self):
        """The hold was broken, so forget what it had collected."""
        self.up_finder.reset()
        self.standing.clear()
        self.counter.stage = "up"
        self.checker.deepest = None

    def calibrate(self):
        """The hold just finished: set "up" and the rep lines from it."""
        if self.standing:
            self.keeper.set(self.up_finder.direction())
            self.counter.calibrate(sum(self.standing) / len(self.standing))
            self.up_finder.reset()
            self.standing.clear()

    def measure(self, side, flat, raw, pose):
        """One counted frame. Returns the lines to show, "camera moved" and
        the numbers the tracker draws: the rep count on row 1, the cue on
        row 2 and a progress bar under the lines."""
        flat_angle = angle_at(*flat)
        hip, knee, ankle = self.smoother.update(side, raw)
        angle = angle_at(hip, knee, ankle)
        depth = hip_depth(hip, knee, self.keeper.up)
        attempts = self.counter.update(angle)
        cue = self.checker.update(depth, self.counter.stage)
        tally = f"{self.checker.good} good, {self.checker.borderline} borderline"
        status = cue or self.checker.verdict
        lines = [
            f"{side} knee 3D {angle:.0f} / 2D {flat_angle:.0f}",
            "reps",
            f"depth {depth:.2f}",
        ]
        numbers = {
            "reps": attempts,
            "tally": tally,
            "status": status,
            "on_track": status in ("stand up", "good depth"),
            # bar runs from standing (depth -1) to a little past the target
            "progress": min(max((depth + 1) / 1.25, 0), 1),
            "goal": (self.checker.target + 1) / 1.25,
        }
        standing_now = self.counter.stage == "up" and not pose
        moved = standing_now and self.keeper.follow(hip, ankle)
        return lines, moved, numbers
