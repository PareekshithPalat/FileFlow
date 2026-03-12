from textual.app import ComposeResult
from textual.widgets import Label, Tree, Input, Button, Select, LoadingIndicator, Checkbox, Static
from textual.containers import Vertical, Horizontal, VerticalScroll, Container
from pathlib import Path
import os
import time
import pyperclip
import subprocess
import threading

class SearchScreen(Container):
    def compose(self) -> ComposeResult:
        with VerticalScroll(classes="scroll-container"):
            yield Label("Advanced File Search", classes="screen-title")
            
            with Horizontal(id="search-controls"):
                yield Input(placeholder="Search term...", id="search-input")
                yield Input(placeholder=".ext", id="ext-input", classes="small-input")
                yield Select([
                    ("All time", "all"),
                    ("Last 24h", "1"),
                    ("Last 7 days", "7"),
                    ("Last 30 days", "30")
                ], value="all", id="date-filter")
            
            with Horizontal(classes="search-options"):
                yield Checkbox("Search Content", id="search-content")
                yield Checkbox("System-wide", id="search-system")
            
            with Horizontal(id="search-actions"):
                yield Button("Search Now", variant="success", id="btn-search")
                yield Button("Open Folder", id="btn-open-folder")
                yield LoadingIndicator(id="search-loader")
                yield Label("Click to copy | Double-click to open", id="search-hint")

            yield Label("Results:", classes="section-title")
            yield Tree("Matches", id="search-results")

    def on_mount(self):
        self.query_one("#search-loader").display = False

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "btn-search":
            self.trigger_search()
        elif event.button.id == "btn-open-folder":
            node = self.query_one("#search-results").cursor_node
            if node and node.data:
                self.action_open_folder(node.data)

    def trigger_search(self):
        self.query_one("#search-loader").display = True
        thread = threading.Thread(target=self.perform_search)
        thread.start()

    def perform_search(self):
        query = self.query_one("#search-input").value.lower()
        if not query:
            self.app.call_from_thread(self.display_results, [])
            return

        ext_filter = self.query_one("#ext-input").value.lower()
        date_filter = self.query_one("#date-filter").value
        search_content = self.query_one("#search-content").value
        search_system = self.query_one("#search-system").value
        
        # Determine search paths
        paths_to_search = []
        if search_system:
            paths_to_search.append(Path.home())
        else:
            source = self.app.config.get("source_folder")
            if source: paths_to_search.append(Path(source))
            dest = self.app.config.get("destination_folder")
            if dest: paths_to_search.append(Path(dest))

        matches = []
        now = time.time()
        
        try:
            for base_path in paths_to_search:
                if not base_path.exists(): continue
                
                # Limit depth for system search to avoid hang
                depth = 3 if search_system else 8
                for path in self.walk_limited(base_path, depth):
                    if not path.is_file(): continue
                    
                    # Term matches name or content
                    name_match = query in path.name.lower()
                    content_match = False
                    if search_content and not name_match:
                        try:
                            # Only read small text-like files for content search
                            if path.stat().st_size < 1024 * 512:
                                with open(path, 'r', errors='ignore') as f:
                                    # Basic heuristic: if 'query' is in first 50k chars
                                    if query in f.read(50000).lower():
                                        content_match = True
                        except: pass
                    
                    if not (name_match or content_match): continue
                    
                    if ext_filter and not path.suffix.lower().endswith(ext_filter):
                        continue
                    
                    if date_filter != "all":
                        if now - path.stat().st_mtime > (int(date_filter) * 86400):
                            continue
                    
                    matches.append(path)
                    if len(matches) > 100: break # Safety limit
        except Exception as e:
            self.app.notify(f"Search Error: {e}", severity="error")
        finally:
            self.app.call_from_thread(self.display_results, matches)

    def walk_limited(self, path, max_depth):
        path = str(path)
        base_sep_count = path.count(os.sep)
        for root, dirs, files in os.walk(path):
            current_sep_count = root.count(os.sep)
            if current_sep_count - base_sep_count >= max_depth:
                del dirs[:] # Don't go deeper
            for f in files:
                yield Path(root) / f

    def display_results(self, matches):
        self.query_one("#search-loader").display = False
        tree = self.query_one("#search-results")
        tree.clear()
        tree.root.expand()
        
        if not matches:
            self.app.notify("No matches found.")
            return

        for path in matches:
            try:
                stats = path.stat()
                size_mb = stats.st_size / (1024 * 1024)
                label = f"{path.name} ({size_mb:.2f} MB)"
                node = tree.root.add(label, expand=False)
                node.data = str(path)
                node.add_leaf(f"Path: {path}")
            except: continue

    def on_tree_node_selected(self, event: Tree.NodeSelected):
        path_str = event.node.data
        if not path_str and event.node.parent:
            path_str = event.node.parent.data
            
        if path_str:
            pyperclip.copy(path_str)
            self.app.notify(f"Copied to clipboard: {Path(path_str).name}")

    def on_tree_node_double_clicked(self, event: Tree.NodeSelected):
        path_str = event.node.data
        if not path_str and event.node.parent:
            path_str = event.node.parent.data
            
        if path_str and Path(path_str).exists():
            self.action_open_folder(path_str)

    def action_open_folder(self, path_str):
        path = Path(path_str)
        folder = path.parent
        try:
            if os.name == 'nt':
                os.startfile(folder)
            elif os.name == 'posix':
                subprocess.run(['xdg-open', str(folder)])
            else:
                subprocess.run(['open', str(folder)])
            self.app.notify(f"Opening {folder}")
        except Exception as e:
            self.app.notify(f"Could not open folder: {e}", severity="error")
