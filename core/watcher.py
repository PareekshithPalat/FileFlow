import time
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from utils.logger import log_operation


class FileWatcherHandler(FileSystemEventHandler):
    def __init__(self, organizer, debounce_seconds=2):
        self.organizer = organizer
        self.debounce_seconds = debounce_seconds
        self.ignore_patterns = ["~*", "*.tmp", ".DS_Store"]

    def on_created(self, event):
        if event.is_directory:
            return

        file_path = Path(event.src_path)
        if self.should_ignore(file_path):
            return

        log_operation(
            f"New file detected: {file_path}. Waiting {self.debounce_seconds}s for debounce..."
        )
        time.sleep(self.debounce_seconds)

        if file_path.exists():
            self.organizer.organize_folder(source_path=file_path.parent)

    def should_ignore(self, path):
        return any(path.match(pattern) for pattern in self.ignore_patterns)


class FileWatcher:
    def __init__(self, organizer):
        self.organizer = organizer
        self.observer = None

    def start(self, path):
        watch_path = Path(path)
        if not watch_path.exists():
            raise FileNotFoundError(f"Watch path does not exist: {watch_path}")

        if self.observer and self.observer.is_alive():
            return

        log_operation(f"Starting watcher on {watch_path}")
        event_handler = FileWatcherHandler(self.organizer)
        self.observer = Observer()
        self.observer.schedule(event_handler, str(watch_path), recursive=False)
        self.observer.start()

    def stop(self):
        if self.observer:
            self.observer.stop()
            self.observer.join()
            self.observer = None
            log_operation("Watcher stopped")
