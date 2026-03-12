from textual.app import ComposeResult
from textual.widgets import Label, Button, ProgressBar, DirectoryTree, Input, LoadingIndicator, Static
from textual.containers import Vertical, Horizontal, Container, VerticalScroll
from textual.reactive import reactive
from pathlib import Path
import threading

class OrganizeScreen(Container):
    progress = reactive(0)
    total = reactive(0)
    status_msg = reactive("Ready")
    is_running = reactive(False)

    def compose(self) -> ComposeResult:
        with VerticalScroll(classes="scroll-container"):
            yield Label("Manual File Organization", classes="screen-title")
            
            with Horizontal(id="folder-selection"):
                with Vertical(classes="folder-input"):
                    yield Label("Source Folder:")
                    yield Input(placeholder="e.g. C:/Users/Name/Downloads", id="source-input")
                with Vertical(classes="folder-input"):
                    yield Label("Destination Folder:")
                    yield Input(placeholder="e.g. C:/Users/Name/Documents/FileFlow", id="dest-input")
            
            with Horizontal(id="actions"):
                yield Button("Organize Now", variant="success", id="btn-organize")
                yield Button("Dry Run", variant="primary", id="btn-dry-run")
                yield Button("Cancel", variant="error", id="btn-cancel", disabled=True)
            
            with Container(id="progress-container"):
                yield Label(self.status_msg, id="status-label")
                yield ProgressBar(total=100, show_percentage=True, id="org-progress")
                yield LoadingIndicator(id="org-loader")
            
            yield Label("History & Logs:", classes="section-title")
            yield Static("", id="org-logs")

    def on_mount(self):
        self.query_one("#org-loader").display = False
        config = self.app.config
        self.query_one("#source-input").value = config.get("source_folder", "")
        self.query_one("#dest-input").value = config.get("destination_folder", "")

    def watch_status_msg(self, msg):
        if self.is_mounted:
            self.query_one("#status-label").update(msg)

    def watch_progress(self, current):
        if self.is_mounted and self.total > 0:
            self.query_one("#org-progress").progress = (current / self.total) * 100

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "btn-organize":
            self.start_organization(dry_run=False)
        elif event.button.id == "btn-dry-run":
            self.start_organization(dry_run=True)
        elif event.button.id == "btn-cancel":
            self.app.organizer.cancel()

    def start_organization(self, dry_run=False):
        source = self.query_one("#source-input").value
        dest = self.query_one("#dest-input").value
        
        if not Path(source).exists():
            self.status_msg = f"Error: Source path does not exist."
            self.finish_org([], dry_run)
            return
        if not Path(dest).exists() and not dry_run:
            try:
                Path(dest).mkdir(parents=True, exist_ok=True)
            except Exception as e:
                self.status_msg = f"Error: Could not create destination: {e}"
                self.finish_org([], dry_run)
                return

        self.is_running = True
        self.query_one("#org-loader").display = True
        self.query_one("#btn-cancel").disabled = False
        self.query_one("#btn-organize").disabled = True
        self.query_one("#btn-dry-run").disabled = True
        self.status_msg = "Starting..." if not dry_run else "Starting Dry Run..."
        
        # Run in thread to not block TUI
        thread = threading.Thread(target=self.run_org_logic, args=(source, dest, dry_run))
        thread.start()

    def run_org_logic(self, source, dest, dry_run):
        def progress_cb(current, total):
            def update_ui():
                if total == -1:
                    self.status_msg = "Scanning directory... please wait"
                    self.query_one("#org-progress").display = False
                else:
                    self.query_one("#org-progress").display = True
                    self.progress = current
                    self.total = total
                    self.status_msg = f"Processing {current} of {total} files..."
            self.app.call_from_thread(update_ui)

        results = self.app.organizer.organize_folder(
            source_path=source, 
            dest_path=dest, 
            dry_run=dry_run, 
            progress_callback=progress_cb
        )

        self.app.call_from_thread(self.finish_org, results, dry_run)

    def finish_org(self, results, dry_run):
        self.is_running = False
        self.query_one("#org-loader").display = False
        self.query_one("#btn-cancel").disabled = True
        self.query_one("#btn-organize").disabled = False
        self.query_one("#btn-dry-run").disabled = False
        
        if self.app.organizer.is_cancelled:
            self.status_msg = f"Cancelled at {self.progress} of {self.total} files."
        elif not results:
            self.status_msg = "No matching files found to organize."
            self.query_one("#org-progress").display = False
        else:
            self.status_msg = f"Completed! {len(results)} operations performed."
            self.query_one("#org-progress").display = False
        
        log_text = "\n".join(results[-10:])
        self.query_one("#org-logs").update(log_text)
