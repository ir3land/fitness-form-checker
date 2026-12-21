# Fitness form checker

A Python program that watches a video of a squat, tracks the body's joints, counts reps, and says whether each rep reached good depth. It runs on an ordinary video file or a webcam, with no special equipment.

**Status:** work in progress. Pose tracking, the starting check, rep counting and the squat depth check work. More form checks and an accuracy report are next.

## What it does

- Draws a skeleton over the person in the video.
- Checks the camera can see your legs and waits for you to stand still before it starts counting.
- Shows the knee angle in degrees, live.
- Counts each rep and marks it "good depth" or "too shallow".
- Shows a cue while you squat ("go lower" or "stand up") and a depth bar with a tick at the target.

## How it works

Every frame goes through six steps:

1. **Read a frame.** OpenCV reads one still image from the video or webcam.
2. **Find the joints.** MediaPipe's pose model returns 33 body points. Each has a position in the frame (x and y from 0 to 1), a visibility score, and a 3D position in metres.
3. **Check the view.** Hips, knees and feet must be inside the frame, the body must not fill the frame, and the measured leg must be visible. If not, a message says what to fix.
4. **Measure the knee.** The 3D hip, knee and ankle positions are averaged over the last 5 frames to reduce wobble, then turned into one angle using the dot product of the two arrows that start at the knee. The 2D angle from the picture is shown next to it for comparison.
5. **Count the rep.** A two-stage counter marks a rep when the knee bends well below your standing angle and then straightens again.
6. **Judge the depth.** The deepest point of each rep is compared with the depth target.

The AI model only does step 2. The rest is plain math and logic.

### The starting check

Counting does not begin until you stand upright, in view, for 30 frames in a row (about one second). During that hold the program learns two things about you:

- **Your standing knee angle.** The rep counter sets its two lines from this instead of from fixed numbers, because a straight leg rarely measures exactly 180 degrees.
- **Which way is up.** The direction from ankle to hip is averaged, so depth is still measured correctly if the camera is tilted.

If the view is lost for 15 frames in a row, the program goes back to the starting check.

### Why two thresholds

Joint positions wobble a little from frame to frame. With a single threshold, readings that hover near the line cross it several times and one rep gets counted more than once. With two thresholds, the angle has to travel the full distance between them before the counter changes. In a test on three simulated squats with random wobble, a single line at 130 degrees counted 5 reps and the two-threshold counter counted 3.

A rep starts when the knee angle drops 35 degrees below your standing angle, and is counted when it comes back to within 12 degrees of it.

### How depth is measured

Depth is how far the hip is below the knee, divided by the length of the thigh. It is about -1 when standing, 0 when the hip is level with the knee, and positive when the hip is lower. A rep is "good depth" if its deepest point reaches the target of -0.15, which is just above knee level.

### Which leg is measured

In a side view, one leg hides the other. The code adds up the visibility scores of the hip, knee and ankle on each side and measures the leg with the higher total.

## Project structure

```
src/
  track.py    Video loop, pose tracking, drawing
  angles.py   Joint angle math
  ready.py    View check and starting check
  smooth.py   Joint smoothing
  reps.py     Rep counter
  depth.py    Squat depth and up direction
models/       MediaPipe model file (not in the repo, see Setup)
videos/       Your own clips (not in the repo)
```

## Setup

Requires Python 3 on macOS, Linux or Windows. Developed with MediaPipe 1.5.0 on a Mac.

```bash
git clone https://github.com/ir3land/fitness-form-checker.git
cd fitness-form-checker
python3 -m venv venv
source venv/bin/activate
pip install mediapipe opencv-python
mkdir models videos
```

Then download the model:

1. Open the [MediaPipe Pose Landmarker guide](https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker) and find the Models section.
2. Download **Pose landmarker (lite)**.
3. Save it as `models/pose_landmarker_lite.task`.

## Usage

Run on a video file:

```bash
python src/track.py videos/squat.mp4
```

Run on the webcam:

```bash
python src/track.py
```

Run both from the project folder, so the program can find the model file. Press `q` to quit.

Start standing upright and hold still until the stats appear, then squat. For best results, film from the side with the whole body in frame and the camera held still.

## Settings

| Setting | File | Default | What it does |
| --- | --- | --- | --- |
| `MAX_SECONDS` | `src/track.py` | 30 | Stops a video file after this many seconds (the webcam is not limited) |
| `MIN_VISIBILITY` | `src/track.py` | 0.5 | Joints scored below this are not drawn |
| `HOLD_FRAMES` | `src/ready.py` | 30 | Frames you must stand still before counting starts |
| `LOSE_FRAMES` | `src/ready.py` | 15 | Frames without a clear view before the starting check runs again |
| `WINDOW` | `src/smooth.py` | 5 | Frames averaged to smooth the joints |
| `ATTEMPT_DROP` | `src/reps.py` | 35 | Degrees below standing that start a rep |
| `UP_DROP` | `src/reps.py` | 12 | Degrees below standing that count as standing again |
| `DEPTH_TARGET` | `src/depth.py` | -0.15 | Depth a rep must reach to be "good depth" |

## Known limits

- Tested on a small number of side-view squat clips. Accuracy has not been measured yet.
- Tracks one person. If someone else walks into the frame, the model may switch to them.
- Playback speed depends on how fast the computer processes frames, not on the video's frame rate. Measurements are not affected.
- The hidden leg's position is the model's guess, so front-on or angled views are less reliable.
- A clip that starts mid-squat, or never shows you standing still, is not counted until the starting check passes.
- The on-screen stats are a fixed size, so they look small on 4K video.

## Roadmap

- [x] Squat depth check ("good depth" or "too shallow" per rep)
- [ ] More fault checks, such as knees caving inward
- [ ] Push-up support using the elbow angle
- [ ] Accuracy report against labels from certified trainers
- [ ] Dumbbell and barbell exercises

## Built with

- [MediaPipe](https://ai.google.dev/edge/mediapipe/solutions/guide) for pose tracking
- [OpenCV](https://opencv.org/) for video and drawing
- [NumPy](https://numpy.org/) for the angle math
