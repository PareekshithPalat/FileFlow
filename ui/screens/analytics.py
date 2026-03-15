import os

from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Button, DataTable, Label, Static

from core.analytics import FileAnalytics
from core.duplicates import DuplicateDetector


class AnalyticsScreen(VerticalScroll):
    def compose(self) -> ComposeResult:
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

    def on_show(self):
        self.refresh_stats()

    def refresh_stats(self):
        analytics = FileAnalytics()
        detector = DuplicateDetector()

        dest_path = self.app.config.get("destination_folder", "")
        if not dest_path:
            return

        stats = analytics.get_storage_usage(dest_path)
        self.duplicates = detector.find_duplicates(dest_path)

        total_mb = stats["total_size"] / (1024 * 1024)
        self.query_one("#total-size-card").update(f"Total Size: {total_mb:.2f} MB")
        self.query_one("#old-files-card").update(
            f"Old Files (90 days+): {stats['older_than_90_days_count']}"
        )

        cat_table = self.query_one("#category-table", DataTable)
        cat_table.clear(columns=True)
        cat_table.add_columns("Category", "Size (MB)", "Files Count")
        for category, size in sorted(stats["category_usage"].items()):
            count = stats["category_counts"].get(category, 0)
            cat_table.add_row(category, f"{size / (1024 * 1024):.2f}", str(count))

        self.populate_duplicate_table()

    def populate_duplicate_table(self):
        dup_table = self.query_one("#duplicate-table", DataTable)
        dup_table.clear(columns=True)
        dup_table.add_columns("Delete?", "File Name", "Size (MB)", "Path")

        for paths in self.duplicates.values():
            for index, path in enumerate(paths):
                is_duplicate = index > 0
                try:
                    size_mb = path.stat().st_size / (1024 * 1024)
                except FileNotFoundError:
                    continue
                dup_table.add_row("[ ]" if is_duplicate else "KEEP", path.name, f"{size_mb:.2f}", str(path))

    def on_data_table_cell_selected(self, event: DataTable.CellSelected):
        if getattr(event.control, "id", None) != "duplicate-table" or not self.is_mounted:
            return

        if event.coordinate.column != 0:
            return

        table = self.query_one("#duplicate-table", DataTable)
        if event.coordinate.row >= table.row_count or event.coordinate.column >= table.column_count:
            return

        try:
            value = table.get_cell_at(event.coordinate)
            if value == "[ ]":
                table.update_cell_at(event.coordinate, "[x]")
            elif value == "[x]":
                table.update_cell_at(event.coordinate, "[ ]")
        except Exception:
            return

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "btn-scan-dupes":
            self.refresh_stats()
            self.app.notify("Duplicate scan complete.")
        elif event.button.id == "btn-delete-dupes":
            self.delete_selected_duplicates()

    def delete_selected_duplicates(self):
        table = self.query_one("#duplicate-table", DataTable)
        to_delete = []
        for row_index in range(table.row_count):
            try:
                if table.get_cell_at((row_index, 0)) == "[x]":
                    to_delete.append(table.get_cell_at((row_index, 3)))
            except Exception:
                continue

        if not to_delete:
            self.app.notify("No files selected for deletion.")
            return

        deleted_count = 0
        for path_str in to_delete:
            try:
                os.remove(path_str)
                deleted_count += 1
            except Exception as error:
                self.app.notify(f"Error deleting {path_str}: {error}", severity="error")

        self.app.notify(f"Deleted {deleted_count} duplicate files.")
        self.refresh_stats()
