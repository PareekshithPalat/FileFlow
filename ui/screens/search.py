import os
import subprocess
import threading
import time
from pathlib import Path

import pyperclip
from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Button, Checkbox, Input, Label, LoadingIndicator, Select, Tree


class SearchScreen(VerticalScroll):
    def compose(self) -> ComposeResult:
        yield Label("Advanced File Search", classes="screen-title")

        with Horizontal(id="search-controls"):
            yield Input(placeholder="Search term...", id="search-input")
            yield Input(placeholder=".ext", id="ext-input", classes="small-input")
            yield Select(
                [
                    ("All time", "all"),
                    ("Last 24h", "1"),
                    ("Last 7 days", "7"),
                    ("Last 30 days", "30"),
                ],
                value="all",
                id="date-filter",
            )

        with Horizontal(classes="search-options"):
            yield Checkbox("Search Content", id="search-content")
            yield Checkbox("System-wide", id="search-system")

        with Horizontal(id="search-actions"):
            yield Button("Search Now", variant="success", id="btn-search")
            yield Button("Open Folder", id="btn-open-folder")
            yield LoadingIndicator(id="search-loader")
            yield Label("Select to copy path", id="search-hint")

        yield Label("Results:", classes="section-title")
        yield Tree("Matches", id="search-results")

    def on_mount(self):
        self.query_one("#search-loader").display = False

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "btn-search":
            self.trigger_search()
        elif event.button.id == "btn-open-folder":
            node = self.query_one("#search-results", Tree).cursor_node
            if node and node.data:
                self.action_open_folder(node.data)

    def trigger_search(self):
        query = self.query_one("#search-input", Input).value.lower().strip()
        ext_filter = self.query_one("#ext-input", Input).value.lower().strip()
        date_filter = self.query_one("#date-filter", Select).value
        search_content = self.query_one("#search-content", Checkbox).value
        search_system = self.query_one("#search-system", Checkbox).value

        self.query_one("#search-loader").display = True
        thread = threading.Thread(
            target=self.perform_search,
            args=(query, ext_filter, date_filter, search_content, search_system),
            daemon=True,
        )
        thread.start()

    def perform_search(self, query, ext_filter, date_filter, search_content, search_system):
        if not query:
            self.app.call_from_thread(self.display_results, [], None)
            return

        paths_to_search = []
        if search_system:
            paths_to_search.append(Path.home())
        else:
            source = self.app.config.get("source_folder")
            if source:
                paths_to_search.append(Path(source))
            dest = self.app.config.get("destination_folder")
            if dest:
                paths_to_search.append(Path(dest))

        matches = []
        now = time.time()
        error_message = None

        try:
            for base_path in paths_to_search:
                if not base_path.exists():
                    continue

                depth = 3 if search_system else 8
                for path in self.walk_limited(base_path, depth):
                    if not path.is_file():
                        continue

                    name_match = query in path.name.lower()
                    content_match = False
                    if search_content and not name_match:
                        try:
                            if path.stat().st_size < 1024 * 512:
                                with open(path, "r", errors="ignore") as file_handle:
                                    if query in file_handle.read(50000).lower():
                                        content_match = True
                        except Exception:
                            continue

                    if not (name_match or content_match):
                        continue

                    if ext_filter and path.suffix.lower() != ext_filter:
                        continue

                    if date_filter != "all" and now - path.stat().st_mtime > (int(date_filter) * 86400):
                        continue

                    matches.append(path)
                    if len(matches) >= 100:
                        break

                if len(matches) >= 100:
                    break
        except Exception as error:
            error_message = f"Search Error: {error}"
        finally:
            self.app.call_from_thread(self.display_results, matches, error_message)

    def walk_limited(self, path, max_depth):
        path = str(path)
        base_sep_count = path.count(os.sep)
        for root, dirs, files in os.walk(path):
            current_sep_count = root.count(os.sep)
            if current_sep_count - base_sep_count >= max_depth:
                del dirs[:]
            for filename in files:
                yield Path(root) / filename

    def display_results(self, matches, error_message=None):
        self.query_one("#search-loader").display = False
        tree = self.query_one("#search-results", Tree)
        tree.clear()
        tree.root.expand()

        if error_message:
            self.app.notify(error_message, severity="error")

        if not matches:
            self.app.notify("No matches found.")
            return

        for path in matches:
            try:
                stats = path.stat()
                size_mb = stats.st_size / (1024 * 1024)
                node = tree.root.add(f"{path.name} ({size_mb:.2f} MB)", expand=False)
                node.data = str(path)
                child = node.add_leaf(f"Path: {path}")
                child.data = str(path)
            except Exception:
                continue

    def on_tree_node_selected(self, event: Tree.NodeSelected):
        path_str = event.node.data or getattr(event.node.parent, "data", None)
        if path_str:
            pyperclip.copy(path_str)
            self.app.notify(f"Copied to clipboard: {Path(path_str).name}")

    def action_open_folder(self, path_str):
        path = Path(path_str)
        folder = path.parent if path.is_file() else path
        try:
            if os.name == "nt":
                os.startfile(folder)
            elif os.name == "posix":
                subprocess.run(["xdg-open", str(folder)], check=False)
            else:
                subprocess.run(["open", str(folder)], check=False)
            self.app.notify(f"Opening {folder}")
        except Exception as error:
            self.app.notify(f"Could not open folder: {error}", severity="error")
