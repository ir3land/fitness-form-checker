"""Part 12: everything that is specific to push-ups."""
import math

from angles import P, angle_at
from depth import DepthChecker, UpFinder, UpKeeper, hip_depth
from ready import inside_frame
from reps import RepCounter
from smooth import PointSmoother

SIDES = {
    "left": (P.LEFT_SHOULDER, P.LEFT_ELBOW, P.LEFT_WRIST,
             P.LEFT_HIP, P.LEFT_ANKLE),
    "right": (P.RIGHT_SHOULDER, P.RIGHT_ELBOW, P.RIGHT_WRIST,
              P.RIGHT_HIP, P.RIGHT_ANKLE),
}
PART_NAMES = ("shoulder", "elbow", "hand", "hips", "feet")
MIN_VISIBILITY = 0.5
MAX_BODY_SPAN = 0.9
LEVEL = 0.5
STRAIGHT_ARM = 150
STRAIGHT_BODY = 155


def clearer_side(landmarks):
    """The side whose arm the camera sees better."""
    def score(side):
        return sum(landmarks[i].visibility or 0 for i in SIDES[side][:3])
    return max(SIDES, key=score)


def world_points(world_landmarks, side):
    """Shoulder, elbow, wrist, hip and ankle as 3D positions in metres."""
    return [(world_landmarks[i].x, world_landmarks[i].y, world_landmarks[i].z)
            for i in SIDES[side]]


def view_problem(landmarks, side):
    """What stops the camera seeing the push-up, or None if it sees it."""
    for i, name in zip(SIDES[side], PART_NAMES):
        if not inside_frame(landmarks[i]):
            return f"step back: {name} out of frame"
    shoulder, ankle = landmarks[SIDES[side][0]], landmarks[SIDES[side][4]]
    if math.dist((shoulder.x, shoulder.y), (ankle.x, ankle.y)) > MAX_BODY_SPAN:
        return "step back: too close"
    for i, name in zip(SIDES[side], PART_NAMES):
        if (landmarks[i].visibility or 0) < MIN_VISIBILITY:
            return f"{name} hidden: move or turn"
    return None


def start_problem(landmarks, world_landmarks, side):
    """The first thing wrong with the starting plank, or None if it is fine."""
    problem = view_problem(landmarks, side)
    if problem:
        return problem
    shoulder, elbow, wrist, hip, ankle = world_points(world_landmarks, side)
    rise = abs(ankle[1] - shoulder[1]) / math.dist(shoulder, ankle)
    if rise > LEVEL:
        return "get into a push-up position"
    if angle_at(shoulder, elbow, wrist) < STRAIGHT_ARM:
        return "straighten your arms to start"
    if angle_at(shoulder, hip, ankle) < STRAIGHT_BODY:
        return "straighten your body"
    return None


class PushUp:
    """The same seven methods as Squat, with arm joints in place of legs."""

    def __init__(self):
        self.counter = RepCounter()
        self.checker = DepthChecker(rise_cue="push up")
        self.smoother = PointSmoother()
        self.up_finder = UpFinder()
        self.keeper = UpKeeper()
        self.top = []

    def points(self, landmarks, world, width, height):
        side = clearer_side(landmarks)
        flat = [(landmarks[i].x * width, landmarks[i].y * height)
                for i in SIDES[side][:3]]
        return side, flat, world_points(world, side)

    def view_problem(self, landmarks, side):
        return view_problem(landmarks, side)

    def start_problem(self, landmarks, world, side):
        return start_problem(landmarks, world, side)

    def hold(self, raw):
        shoulder, elbow, wrist = raw[:3]
        self.up_finder.add(shoulder, wrist)
        self.top.append(angle_at(shoulder, elbow, wrist))
        return f"(elbow {self.top[-1]:.0f})"

    def reset(self):
        self.up_finder.reset()
        self.top.clear()
        self.counter.stage = "up"
        self.checker.deepest = None

    def calibrate(self):
        if self.top:
            self.keeper.set(self.up_finder.direction())
            self.counter.calibrate(sum(self.top) / len(self.top))
            self.up_finder.reset()
            self.top.clear()

    def measure(self, side, flat, raw, pose):
        flat_angle = angle_at(*flat)
        shoulder, elbow, wrist, hip, ankle = self.smoother.update(side, raw)
        angle = angle_at(shoulder, elbow, wrist)
        body = angle_at(shoulder, hip, ankle)
        depth = hip_depth(shoulder, elbow, self.keeper.up)
        attempts = self.counter.update(angle)
        cue = self.checker.update(depth, self.counter.stage)
        tally = f"{self.checker.good} good, {self.checker.borderline} borderline"
        status = cue or self.checker.verdict
        lines = [
            f"{side} elbow 3D {angle:.0f} / 2D {flat_angle:.0f}",
            "reps",
            f"depth {depth:.2f}",
            f"body line {body:.0f}",
        ]
        # the same numbers Squat returns, for the tracker to draw
        numbers = {
            "reps": attempts,
            "tally": tally,
            "status": status,
            "on_track": status in ("push up", "good depth"),
            "progress": min(max((depth + 1) / 1.25, 0), 1),
            "goal": (self.checker.target + 1) / 1.25,
        }
        at_top = self.counter.stage == "up" and not pose
        moved = at_top and self.keeper.follow(shoulder, wrist)
        return lines, moved, numbers
