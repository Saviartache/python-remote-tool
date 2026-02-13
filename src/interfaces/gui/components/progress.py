"""Live spinner / progress indicator for long-running operations."""

import threading


class LiveProgress:
    """Writes a rotating spinner to the logger while a task runs."""

    def __init__(self, logger, root) -> None:
        self.logger = logger
        self.root = root

    def start(self, label: str, interval_sec: float = 0.8) -> threading.Event:
        stop_event = threading.Event()

        def runner():
            spinner = ["|", "/", "-", "\\"]
            idx = 0
            while not stop_event.is_set():
                self.logger.log(f"{label} {spinner[idx % len(spinner)]}", "grey")
                idx += 1
                stop_event.wait(interval_sec)

        threading.Thread(target=runner, daemon=True).start()
        return stop_event
