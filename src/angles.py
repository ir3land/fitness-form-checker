"""Part 2: joint angles from pose landmarks."""
import numpy as np
from mediapipe.tasks.python import vision


P = vision.PoseLandmark
LEGS = {
    "left": (P.LEFT_HIP, P.LEFT_KNEE, P.LEFT_ANKLE),
    "right": (P.RIGHT_HIP, P.RIGHT_KNEE, P.RIGHT_ANKLE),
}


def angle_at(a, b, c):
    """Angle in degrees at point b, between the lines b->a and b->c.""" # a = hip, b = knee, c =
    a, b, c = np.array(a), np.array(b), np.array(c)
    ba, bc = a - b, c - b
    cosine = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc))
    return float(np.degrees(np.arccos(np.clip(cosine, -1.0, 1.0))))


def clearer_side(landmarks):
    def score(side):
        return sum(landmarks[i].visibility or 0 for i in LEGS[side])
    return max(LEGS, key=score)


def leg_points(landmarks, width, height):
    """The clearer leg's hip, knee and ankle as pixel positions."""
    side = clearer_side(landmarks)
    points = [(landmarks[i].x * width, landmarks[i].y * height)
              for i in LEGS[side]]
    return side, points

def world_points(world_landmarks, side):
    """One leg's hip, knee and ankle as 3D positions in metres."""
    return [(world_landmarks[i].x, world_landmarks[i].y, world_landmarks[i].z)
            for i in LEGS[side]]