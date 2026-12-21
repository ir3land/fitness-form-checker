"""Part 1: draw a skeleton on a video using MediaPipe pose tracking."""
import sys

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
from angles import angle_at, leg_points
from depth import DepthChecker, hip_depth
from reps import RepCounter
from smooth import PointSmoother
from angles import angle_at, leg_points, world_points

MODEL_PATH = "models/pose_landmarker_lite.task"
MIN_VISIBILITY = 0.5
CONNECTIONS = vision.PoseLandmarksConnections.POSE_LANDMARKS
MAX_SECONDS = float("inf")  # no limit; set a number to stop early

# HUD colours, in blue, green, red
ACCENT = (80, 255, 170)   # lime
WARN = (0, 140, 255)      # orange
WHITE = (255, 255, 255)
MUTED = (175, 175, 175)
FONT = cv2.FONT_HERSHEY_DUPLEX


def make_tracker():
    options = vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=MODEL_PATH),
        running_mode=vision.RunningMode.VIDEO,
    )
    return vision.PoseLandmarker.create_from_options(options)


def is_visible(landmark):
    return (landmark.visibility or 0) >= MIN_VISIBILITY


def to_pixels(landmark, width, height):
    return int(landmark.x * width), int(landmark.y * height)


def draw_skeleton(frame, landmarks):
    height, width = frame.shape[:2]
    for connection in CONNECTIONS:
        a, b = landmarks[connection.start], landmarks[connection.end]
        if is_visible(a) and is_visible(b):
            cv2.line(frame, to_pixels(a, width, height),
                     to_pixels(b, width, height), ACCENT, 3, cv2.LINE_AA)
    for landmark in landmarks:
        if is_visible(landmark):
            cv2.circle(frame, to_pixels(landmark, width, height),
                       6, (30, 30, 30), -1, cv2.LINE_AA)
            cv2.circle(frame, to_pixels(landmark, width, height),
                       4, WHITE, -1, cv2.LINE_AA)


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else "0"
    if source.isdigit():
        source = int(source)
    live = isinstance(source, int) or "://" in source
    video = cv2.VideoCapture(source)
    fps = video.get(cv2.CAP_PROP_FPS) or 30
    tracker = make_tracker()
    counter = RepCounter()
    checker = DepthChecker()
    smoother = PointSmoother()
    frame_number = 0

    while True:
        ok, frame = video.read()
        if not ok or (not live and frame_number / fps >= MAX_SECONDS):
            break

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        timestamp_ms = int(frame_number * 1000 / fps)
        result = tracker.detect_for_video(image, timestamp_ms)

        if result.pose_landmarks:
          landmarks = result.pose_landmarks[0]
          draw_skeleton(frame, landmarks)
          height, width = frame.shape[:2]
          side, flat = leg_points(landmarks, width, height)
          flat_angle = angle_at(*flat)
          world = result.pose_world_landmarks[0]
          hip, knee, ankle = smoother.update(side, world_points(world, side))
          angle = angle_at(hip, knee, ankle)
          depth = hip_depth(hip, knee)
          # stats card: darkened panel with a lime edge
          frame[20:250, 20:470] = (frame[20:250, 20:470] * 0.25).astype("uint8")
          cv2.rectangle(frame, (20, 20), (26, 250), ACCENT, -1)
          cv2.putText(frame, f"{side.upper()} KNEE", (250, 55), FONT, 0.6,
                      MUTED, 1, cv2.LINE_AA)
          cv2.putText(frame, f"{angle:.0f} deg", (250, 100), FONT, 1.2,
                      WHITE, 2, cv2.LINE_AA)
          cv2.putText(frame, f"2D {flat_angle:.0f} deg", (250, 130), FONT, 0.6,
                      MUTED, 1, cv2.LINE_AA)
          attempts = counter.update(angle)
          cue = checker.update(depth, counter.stage)
          cv2.putText(frame, "REPS", (45, 55), FONT, 0.6,
                      MUTED, 1, cv2.LINE_AA)
          cv2.putText(frame, f"{attempts}", (42, 125), FONT, 2.4,
                      WHITE, 4, cv2.LINE_AA)
          cv2.putText(frame, f"{checker.good} GOOD DEPTH", (45, 155), FONT, 0.6,
                      ACCENT, 1, cv2.LINE_AA)
          # depth bar: fills as the hip drops, tick marks the target
          status = cue or checker.verdict
          colour = ACCENT if status in ("stand up", "good depth") else WARN
          fill = min(max((depth + 1) / 1.25, 0), 1)
          target = int(45 + 400 * (checker.target + 1) / 1.25)
          cv2.rectangle(frame, (45, 180), (445, 192), (70, 70, 70), -1)
          cv2.rectangle(frame, (45, 180), (45 + int(400 * fill), 192),
                        ACCENT if depth >= checker.target else WARN, -1)
          cv2.line(frame, (target, 174), (target, 198), WHITE, 2)
          cv2.putText(frame, f"DEPTH {depth:.2f}", (45, 230), FONT, 0.6,
                      MUTED, 1, cv2.LINE_AA)
          cv2.putText(frame, status.upper(), (250, 232), FONT, 0.8,
                      colour, 2, cv2.LINE_AA)
        cv2.imshow("Form checker", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
        frame_number += 1

    video.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()