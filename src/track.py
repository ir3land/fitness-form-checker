"""Part 1: draw a skeleton on a video using MediaPipe pose tracking."""
import sys

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
from angles import angle_at, leg_points
from depth import DepthChecker, hip_depth
from reps import RepCounter
from smooth import PointSmoother

MODEL_PATH = "models/pose_landmarker_lite.task"
MIN_VISIBILITY = 0.5
CONNECTIONS = vision.PoseLandmarksConnections.POSE_LANDMARKS
MAX_SECONDS = float("inf")  # no limit; set a number to stop early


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
                     to_pixels(b, width, height), (255, 255, 255), 2)
    for landmark in landmarks:
        if is_visible(landmark):
            cv2.circle(frame, to_pixels(landmark, width, height),
                       5, (0, 200, 0), -1) # in blue, green, red


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else 0
    video = cv2.VideoCapture(source)
    fps = video.get(cv2.CAP_PROP_FPS) or 30
    tracker = make_tracker()
    counter = RepCounter()
    checker = DepthChecker()
    smoother = PointSmoother()
    frame_number = 0

    while True:
        ok, frame = video.read()
        if not ok or frame_number / fps >= MAX_SECONDS:
            break

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        timestamp_ms = int(frame_number * 1000 / fps)
        result = tracker.detect_for_video(image, timestamp_ms)

        if result.pose_landmarks:
          landmarks = result.pose_landmarks[0]
          draw_skeleton(frame, landmarks)
          height, width = frame.shape[:2]
          side, points = leg_points(landmarks, width, height)
          hip, knee, ankle = smoother.update(side, points)
          angle = angle_at(hip, knee, ankle)
          counter.update(angle)
          verdict = checker.update(hip_depth(hip, knee), counter.stage)
          cv2.putText(frame, verdict, (30, 180),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 255), 3)

        cv2.putText(frame, f"Reps: {counter.count}", (30, 100),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 255), 3)
        cv2.imshow("Form checker", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
        frame_number += 1

    video.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()