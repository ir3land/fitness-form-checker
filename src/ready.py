"""Part 10: check the view and the starting position before counting."""
import math

from angles import LEGS, P, world_points

HOLD_FRAMES = 30
LOSE_FRAMES = 15
EDGE = 0.02
MIN_LEG_VISIBILITY = 0.5
MAX_BODY_SPAN = 0.85
UPRIGHT = 0.85
PART_NAMES = ("hips", "knees", "feet")


def inside_frame(landmark):
    return (EDGE <= landmark.x <= 1 - EDGE
            and EDGE <= landmark.y <= 1 - EDGE)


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


class ReadyCheck:
    def __init__(self, hold_frames=HOLD_FRAMES, lose_frames=LOSE_FRAMES):
        self.hold_frames = hold_frames
        self.lose_frames = lose_frames
        self.good_frames = 0
        self.lost_frames = 0
        self.ready = False

    def restart(self):
        """Go back to not ready, so the hold and the measuring happen again."""
        self.ready = False
        self.good_frames = 0
        self.lost_frames = 0

    def watch(self, problem):
        """Call every frame. Drops back to not ready if the view stays lost."""
        self.lost_frames = self.lost_frames + 1 if problem else 0
        if self.lost_frames >= self.lose_frames:
            self.restart()

    def update(self, problem):
        """Returns the message to show. Empty once ready."""
        if self.ready:
            return ""
        if problem:
            self.good_frames = 0
            return problem
        self.good_frames += 1
        if self.good_frames >= self.hold_frames:
            self.ready = True
            return ""
        return "hold still"
