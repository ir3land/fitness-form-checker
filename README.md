# Fitness form checker

A Python program that watches a video of a squat, tracks the body's joints, measures the knee angle on every frame, and counts reps. It runs on an ordinary video file or a webcam, with no special equipment.

**Status:** work in progress. Pose tracking, knee angle and rep counting work. Form checks (squat depth and others) and an accuracy report are next.

## What it does

- Draws a skeleton over the person in the video.
- Shows the knee angle in degrees, live.
- Counts each rep and shows whether the person is in the "up" or "down" stage.

## How it works

Every frame goes through four steps:

1. **Read a frame.** OpenCV reads one still image from the video or webcam.
2. **Find the joints.** MediaPipe's pose model returns 33 body points. Each has an x and y position (as a fraction of the frame, from 0 to 1) and a visibility score.
3. **Measure the knee.** The hip, knee and ankle positions are converted to pixels and turned into one angle using the dot product of the two arrows that start at the knee.
4. **Count the rep.** A two-stage counter marks a rep when the angle drops below 100 degrees and then rises back above 160 degrees.

The AI model only does step 2. Steps 3 and 4 are plain math and logic.

### Why two thresholds

Joint positions wobble by a few pixels from frame to frame. With a single threshold, readings that hover near the line cross it several times and one rep gets counted more than once. With two thresholds, the angle has to travel the full distance between them before the counter changes. In a test on three simulated squats with random wobble, a single line at 130 degrees counted 5 reps and the two-threshold counter counted 3.

### Which leg is measured

In a side view, one leg hides the other. The code adds up the visibility scores of the hip, knee and ankle on each side and measures the leg with the higher total.

## Project structure

```
src/
  track.py    Video loop, pose tracking, drawing
  angles.py   Joint angle math
  reps.py     Rep counter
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

Press `q` to quit.

For best results, film from the side with the whole body in frame and the camera held still.

## Settings

| Setting | File | Default | What it does |
| --- | --- | --- | --- |
| `MAX_SECONDS` | `src/track.py` | 5 | Stops after this many seconds of video |
| `MIN_VISIBILITY` | `src/track.py` | 0.5 | Joints scored below this are not drawn |
| `DOWN_ANGLE` | `src/reps.py` | 100 | Knee angle that marks the bottom of a rep |
| `UP_ANGLE` | `src/reps.py` | 160 | Knee angle that marks standing again |

## Known limits

- Tested on a small number of side-view squat clips. Accuracy has not been measured yet.
- Tracks one person. If someone else walks into the frame, the model may switch to them.
- Playback speed depends on how fast the computer processes frames, not on the video's frame rate. Measurements are not affected.
- The hidden leg's position is the model's guess, so front-on or angled views are less reliable.

## Roadmap

- [ ] Squat depth check ("good depth" or "too shallow" per rep)
- [ ] More fault checks, such as knees caving inward
- [ ] Push-up support using the elbow angle
- [ ] Accuracy report against labels from certified trainers
- [ ] Dumbbell and barbell exercises

## Built with

- [MediaPipe](https://ai.google.dev/edge/mediapipe/solutions/guide) for pose tracking
- [OpenCV](https://opencv.org/) for video and drawing
- [NumPy](https://numpy.org/) for the angle math
