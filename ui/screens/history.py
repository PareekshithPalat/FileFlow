from textual.app import ComposeResult
from textual.widgets import Label, DataTable, Button, Static
from textual.containers import Vertical, Horizontal, VerticalScroll, Container
import time

class HistoryScreen(Container):
    def compose(self) -> ComposeResult:
        with VerticalScroll(classes="scroll-container"):
            yield Label("Operation History", classes="screen-title")
            yield Label("Last 10 operations can be undone.", classes="subtitle")
            
            yield DataTable(id="history-table")
            
            with Horizontal(id="history-actions"):
                yield Button("Undo Last", variant="warning", id="btn-undo")
                yield Button("Clear History", variant="error", id="btn-clear-logs")

    def on_mount(self):
        self.refresh_history()

    def on_show(self):
        self.refresh_history()

    def refresh_history(self):
        table = self.query_one("#history-table")
        table.clear(columns=True)
        table.add_columns("Batch", "File Name", "Size (MB)", "Time")
        
        for i, batch in enumerate(reversed(self.app.organizer.history)):
            batch_num = len(self.app.organizer.history) - i
            for entry in batch:
                from pathlib import Path
                name = Path(entry["old_path"]).name
                size_mb = entry["size"] / (1024 * 1024)
                timestr = time.strftime("%H:%M:%S", time.localtime(entry["timestamp"]))
                table.add_row(f"#{batch_num}", name, f"{size_mb:.2f}", timestr)

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "btn-undo":
            msg = self.app.organizer.undo_last_operation()
            self.notify(msg)
            self.refresh_history()
        elif event.button.id == "btn-clear-logs":
            self.app.organizer.history.clear()
            self.refresh_history()
            self.notify("History cleared.")
