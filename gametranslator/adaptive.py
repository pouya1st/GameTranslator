"""Adjust draft frequency when the audio queue starts backing up."""
from dataclasses import dataclass


@dataclass
class AdaptiveLoad:
    low: bool = False
    quiet_windows: int = 0

    def observe(self, queue_size, realtime_factor):
        if queue_size >= 12 or realtime_factor >= .85:
            self.low = True
            self.quiet_windows = 0
        elif queue_size <= 2 and realtime_factor < .55:
            self.quiet_windows += 1
            if self.quiet_windows >= 3:
                self.low = False
        else:
            self.quiet_windows = 0
        return self.low
