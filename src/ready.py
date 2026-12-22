"""Part 11: the ready check shared by every exercise."""

HOLD_FRAMES = 30
LOSE_FRAMES = 15
EDGE = 0.02


def inside_frame(landmark):
    return (EDGE <= landmark.x <= 1 - EDGE
            and EDGE <= landmark.y <= 1 - EDGE)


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
