from textual.app import ComposeResult
from textual.widgets import Static, Label, DataTable
from textual.containers import Vertical, Horizontal, Container
from core.analytics import FileAnalytics
from utils.logger import get_recent_logs

class DashboardScreen(Container):
    def compose(self) -> ComposeResult:
        with Vertical():
            yield Label("System Dashboard", classes="screen-title")
            
            with Horizontal(id="dash-stats"):
                with Container(classes="stat-card"):
                    yield Label("Total Managed", classes="stat-label")
                    yield Label("0", id="dash-total-files", classes="stat-value")
                with Container(classes="stat-card"):
                    yield Label("Storage Used", classes="stat-label")
                    yield Label("0.0 MB", id="dash-total-size", classes="stat-value")
                with Container(classes="stat-card"):
                    yield Label("AI Status", classes="stat-label")
                    yield Label("Active", id="dash-ai-status", classes="stat-value")

            with Vertical(id="dash-activity-container"):
                yield Label("Recent Activity", classes="section-title")
                yield DataTable(id="dash-activity-table")

    def on_mount(self):
        table = self.query_one("#dash-activity-table")
        table.add_columns("Time", "Action", "Status")
        self.refresh_dashboard()

    def refresh_dashboard(self):
        analytics = FileAnalytics()
        dest_path = self.app.config.get("destination_folder", "")
        
        if dest_path:
            stats = analytics.get_storage_usage(dest_path)
            total_files = sum(stats['type_distribution'].values())
            total_size_mb = stats['total_size'] / (1024 * 1024)
            
            self.query_one("#dash-total-files").update(str(total_files))
            self.query_one("#dash-total-size").update(f"{total_size_mb:.1f} MB")
        
        # Update AI Status
        provider = self.app.config.get("ai_provider", "claude").upper()
        self.query_one("#dash-ai-status").update(provider)

        # Update Table
        table = self.query_one("#dash-activity-table")
        table.clear()
        logs = get_recent_logs(8)
        for log in logs:
            parts = log.split(" - ", 2)
            if len(parts) == 3:
                table.add_row(parts[0], parts[1], parts[2])
            else:
                table.add_row("-", "Log", log)
