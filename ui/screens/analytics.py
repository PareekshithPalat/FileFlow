from textual.app import ComposeResult
from textual.widgets import Label, DataTable, Button, Static
from textual.containers import Vertical, Horizontal, VerticalScroll, Container
from core.analytics import FileAnalytics
from core.duplicates import DuplicateDetector
import os
from pathlib import Path

class AnalyticsScreen(Container):
    def compose(self) -> ComposeResult:
        with VerticalScroll(classes="scroll-container"):
            yield Label("Storage Analytics", classes="screen-title")
            with Horizontal(id="analytics-cards"):
                yield Static("Total Size: 0 MB", id="total-size-card", classes="stat-card")
                yield Static("Old Files (90 days+): 0", id="old-files-card", classes="stat-card")
            
            yield Label("Usage by Category", classes="section-title")
            yield DataTable(id="category-table")

            yield Label("Duplicate Files Report", classes="section-title")
            with Horizontal(classes="action-bar"):
                yield Button("Scan for Duplicates", id="btn-scan-dupes")
                yield Button("Delete Selected", variant="error", id="btn-delete-dupes")
            
            yield DataTable(id="duplicate-table")

    def on_mount(self):
        self.refresh_stats()

    def refresh_stats(self):
        analytics = FileAnalytics()
        self.detector = DuplicateDetector()
        
        dest_path = self.app.config.get("destination_folder", "")
        if not dest_path:
            return

        stats = analytics.get_storage_usage(dest_path)
        self.duplicates = self.detector.find_duplicates(dest_path)
        
        # Update cards
        total_mb = stats["total_size"] / (1024 * 1024)
        self.query_one("#total-size-card").update(f"Total Size: {total_mb:.2f} MB")
        self.query_one("#old-files-card").update(f"Old Files (90 days+): {stats['older_than_90_days_count']}")

        # Update category table
        cat_table = self.query_one("#category-table")
        cat_table.clear(columns=True)
        cat_table.add_columns("Category", "Size (MB)", "Files Count")
        for category, size in stats["category_usage"].items():
            count = stats["type_distribution"].get(category, 0)
            cat_table.add_row(category, f"{size/(1024*1024):.2f}", str(count))

        # Update duplicate table
        self.populate_duplicate_table()

    def populate_duplicate_table(self):
        dup_table = self.query_one("#duplicate-table")
        dup_table.clear(columns=True)
        # Use row selection instead of a hard checkbox column for now if easier in Textual DataTable
        # But user asked for specific columns: Checkbox, File Name, Size, Path
        dup_table.add_columns("Delete?", "File Name", "Size (MB)", "Path")
        
        for file_hash, paths in self.duplicates.items():
            # Keep first, mark others for possible deletion
            for i, path in enumerate(paths):
                is_duplicate = i > 0
                size_mb = path.stat().st_size / (1024 * 1024)
                # We use "[ ]" for unchecked and "[x]" for checked text representation in the cell
                dup_table.add_row("[ ]" if is_duplicate else "KEEP", path.name, f"{size_mb:.2f}", str(path))

    def on_data_table_cell_selected(self, event: DataTable.CellSelected):
        # Explicitly check if the event came from the duplicate table and is still relevant
        if getattr(event.control, "id", None) == "duplicate-table" and self.is_mounted:
            if event.coordinate.column == 0:
                table = self.query_one("#duplicate-table")
                # Defensive bounds checking
                if event.coordinate.row < table.row_count and event.coordinate.column < table.column_count:
                    try:
                        value = table.get_cell_at(event.coordinate)
                        if value == "[ ]":
                            table.update_cell_at(event.coordinate, "[x]")
                        elif value == "[x]":
                            table.update_cell_at(event.coordinate, "[ ]")
                    except Exception:
                        # Catch-all to prevent TUI crashes from race conditions
                        pass

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "btn-scan-dupes":
            self.refresh_stats()
            self.app.notify("Duplicate scan complete.")
        elif event.button.id == "btn-delete-dupes":
            self.delete_selected_duplicates()

    def delete_selected_duplicates(self):
        table = self.query_one("#duplicate-table")
        to_delete = []
        for row_index in range(table.row_count):
            try:
                if table.get_cell_at((row_index, 0)) == "[x]":
                    path_str = table.get_cell_at((row_index, 3))
                    to_delete.append(path_str)
            except Exception:
                continue
        
        if not to_delete:
            self.app.notify("No files selected for deletion.")
            return

        # Simple confirmation via notification for now, or assume confirmation from click
        count = 0
        for path_str in to_delete:
            try:
                os.remove(path_str)
                count += 1
            except Exception as e:
                self.app.notify(f"Error deleting {path_str}: {e}", severity="error")
        
        self.app.notify(f"Deleted {count} duplicate files.")
        self.refresh_stats()
