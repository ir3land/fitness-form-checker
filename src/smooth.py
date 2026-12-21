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
            smoothed.append(tuple(
                sum(frame[i][axis] for frame in self.history) / count
                for axis in range(len(points[i]))))
        return smoothed