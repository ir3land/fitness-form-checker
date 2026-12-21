"""Part 5: smooth joint positions to reduce wobble."""
from collections import deque

WINDOW = 5


class PointSmoother:
    def __init__(self, window=WINDOW):
        self.history = deque(maxlen=window)
        self.side = None

    def update(self, side, points):
        if side != self.side:
            self.history.clear()
            self.side = side
        self.history.append(points)
        count = len(self.history)
        smoothed = []
        for i in range(len(points)):
            x = sum(frame[i][0] for frame in self.history) / count
            y = sum(frame[i][1] for frame in self.history) / count
            smoothed.append((x, y))
        return smoothed