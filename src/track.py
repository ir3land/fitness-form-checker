"""Part 1: draw a skeleton on a video using MediaPipe pose tracking."""
import sys

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

from angles import angle_at, leg_points, world_points
from depth import DepthChecker, UpFinder, UpKeeper, hip_depth
from ready import ReadyCheck, start_problem, view_problem
from reps import RepCounter
from smooth import PointSmoother

MODEL_PATH = "models/pose_landmarker_lite.task"
MIN_VISIBILITY = 0.5
MAX_SECONDS = 30
CONNECTIONS = vision.PoseLandmarksConnections.POSE_LANDMARKS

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
    ready = ReadyCheck()
    up_finder = UpFinder()
    keeper = UpKeeper()
    standing = []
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
            side, flat = leg_points(landmarks, width, height)
            raw = world_points(world, side)
            view = view_problem(landmarks, side)
            if not view:
                draw_skeleton(frame, landmarks)
            ready.watch(view)
            was_ready = ready.ready
            pose = start_problem(landmarks, world, side)
            message = ready.update(pose)

            if not ready.ready:
                if ready.good_frames > 0:
                    up_finder.add(raw[0], raw[2])
                    standing.append(angle_at(*raw))
                    message = f"hold still (knee {standing[-1]:.0f})"
                else:
                    up_finder.reset()
                    standing.clear()
                    counter.stage = "up"
                    checker.deepest = None
                show(frame, message)
            elif view:
                show(frame, view)
            else:
                if not was_ready and standing:
                    keeper.set(up_finder.direction())
                    counter.calibrate(sum(standing) / len(standing))
                    up_finder.reset()
                    standing.clear()
                flat_angle = angle_at(*flat)
                hip, knee, ankle = smoother.update(side, raw)
                angle = angle_at(hip, knee, ankle)
                depth = hip_depth(hip, knee, keeper.up)
                attempts = counter.update(angle)
                cue = checker.update(depth, counter.stage)
                show(frame, f"{side} knee 3D {angle:.0f} / 2D {flat_angle:.0f}")
                tally = f"{checker.good} good, {checker.borderline} borderline"
                show(frame, "reps", 1)
                cv2.putText(frame, f"{attempts}", (140, 132), FONT, 2.0,
                            WHITE, 4, cv2.LINE_AA)
                cv2.putText(frame, tally.upper(), (250, 119), FONT, 0.6,
                            ACCENT, 2, cv2.LINE_AA)
                show(frame, f"depth {depth:.2f}", 2)
                # cue: lime when the rep is on track, orange when it is not
                status = cue or checker.verdict
                cv2.putText(frame, status.upper(), (260, 179), FONT, 0.8,
                            ACCENT if status in ("stand up", "good depth")
                            else WARN, 2, cv2.LINE_AA)
                # depth bar: fills as the hip drops, tick marks the target
                show(frame, "", 3)
                fill = min(max((depth + 1) / 1.25, 0), 1)
                target = int(45 + 470 * (checker.target + 1) / 1.25)
                cv2.rectangle(frame, (45, 214), (515, 226), (70, 70, 70), -1)
                cv2.rectangle(frame, (45, 214), (45 + int(470 * fill), 226),
                              ACCENT if depth >= checker.target else WARN, -1)
                cv2.line(frame, (target, 208), (target, 232), WHITE, 2)
                standing_now = counter.stage == "up" and not pose
                if standing_now and keeper.follow(hip, ankle):
                    ready.restart()
                    show(frame, "camera moved: hold still", 3)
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
