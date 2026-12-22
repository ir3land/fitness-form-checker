"""Part 12: the tracker. It runs the camera and the ready check for any exercise."""
import argparse

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

from pushup import PushUp
from ready import ReadyCheck
from squat import Squat

MODEL_PATH = "models/pose_landmarker_lite.task"
MIN_VISIBILITY = 0.5
MAX_SECONDS = 30
CONNECTIONS = vision.PoseLandmarksConnections.POSE_LANDMARKS
EXERCISES = {"squat": Squat, "pushup": PushUp}

# HUD colours, in blue, green, red
ACCENT = (80, 255, 170)   # lime
WARN = (0, 140, 255)      # orange
WHITE = (255, 255, 255)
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


def show(frame, text, row=0):
    # each row is a darkened strip with a lime edge; rows stack into one card
    top = 20 + 60 * row
    frame[top:top + 60, 20:540] = (
        frame[top:top + 60, 20:540] * 0.25).astype("uint8")
    cv2.rectangle(frame, (20, top), (26, top + 60), ACCENT, -1)
    cv2.putText(frame, text.upper(), (45, top + 39), FONT, 0.8,
                WHITE, 2, cv2.LINE_AA)


def read_command():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", nargs="?", default="0",
                        help="video file, camera number or stream address")
    parser.add_argument("--exercise", choices=EXERCISES, default="squat")
    return parser.parse_args()


def main():
    command = read_command()
    source = command.source
    if source.isdigit():
        source = int(source)
    live = isinstance(source, int) or "://" in source
    video = cv2.VideoCapture(source)
    fps = video.get(cv2.CAP_PROP_FPS) or 30
    tracker = make_tracker()
    exercise = EXERCISES[command.exercise]()
    ready = ReadyCheck()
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
            world = result.pose_world_landmarks[0]
            height, width = frame.shape[:2]
            side, flat, raw = exercise.points(landmarks, world, width, height)
            view = exercise.view_problem(landmarks, side)
            if not view:
                draw_skeleton(frame, landmarks)
            ready.watch(view)
            was_ready = ready.ready
            pose = exercise.start_problem(landmarks, world, side)
            message = ready.update(pose)

            if not ready.ready:
                if ready.good_frames > 0:
                    message = f"hold still {exercise.hold(raw)}"
                else:
                    exercise.reset()
                show(frame, message)
            elif view:
                show(frame, view)
            else:
                if not was_ready:
                    exercise.calibrate()
                lines, moved, numbers = exercise.measure(
                    side, flat, raw, pose)
                for row, line in enumerate(lines):
                    show(frame, line, row)
                cv2.putText(frame, f"{numbers['reps']}", (140, 132), FONT, 2.0,
                            WHITE, 4, cv2.LINE_AA)
                cv2.putText(frame, numbers["tally"].upper(), (250, 119), FONT,
                            0.6, ACCENT, 2, cv2.LINE_AA)
                # cue: lime when the rep is on track, orange when it is not
                cv2.putText(frame, numbers["status"].upper(), (260, 179), FONT,
                            0.8, ACCENT if numbers["on_track"] else WARN,
                            2, cv2.LINE_AA)
                # progress bar under the lines, tick marks the goal
                show(frame, "", len(lines))
                bar = 34 + 60 * len(lines)
                reached = numbers["progress"] >= numbers["goal"]
                cv2.rectangle(frame, (45, bar), (515, bar + 12),
                              (70, 70, 70), -1)
                cv2.rectangle(frame, (45, bar),
                              (45 + int(470 * numbers["progress"]), bar + 12),
                              ACCENT if reached else WARN, -1)
                goal = 45 + int(470 * numbers["goal"])
                cv2.line(frame, (goal, bar - 6), (goal, bar + 18), WHITE, 2)
                if moved:
                    ready.restart()
                    show(frame, "camera moved: hold still", len(lines))
        else:
            ready.watch("no person")
            show(frame, "no person found")

        cv2.imshow("Form checker", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
        frame_number += 1

    video.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
