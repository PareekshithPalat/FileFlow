from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Static, ListView, ListItem, Label, ContentSwitcher
from textual.containers import Container, Horizontal, Vertical
from textual.binding import Binding
from ui.screens.dashboard import DashboardScreen
from ui.screens.organize import OrganizeScreen
from ui.screens.search import SearchScreen
from ui.screens.ai_assistant import AIAssistantScreen
from ui.screens.analytics import AnalyticsScreen
from ui.screens.settings import SettingsScreen
from ui.screens.history import HistoryScreen
from core.organizer import FileOrganizer
from utils.config import load_config

class FileFlowApp(App):
    CSS_PATH = "ui/styles.tcss"
    
    BINDINGS = [
        Binding("1", "switch_screen('dash')", "Dashboard"),
        Binding("2", "switch_screen('org')", "Organize"),
        Binding("3", "switch_screen('search')", "Search"),
        Binding("4", "switch_screen('ai')", "AI Assistant"),
        Binding("5", "switch_screen('analytics')", "Analytics"),
        Binding("6", "switch_screen('history')", "History"),
        Binding("7", "switch_screen('settings')", "Settings"),
        Binding("ctrl+q", "quit", "Quit"),
        Binding("ctrl+o", "trigger_organize", "Organize Now"),
        Binding("escape", "cancel_operation", "Cancel"),
    ]

    def __init__(self):
        super().__init__()
        self.organizer = FileOrganizer()
        from core.watcher import FileWatcher
        self.watcher = FileWatcher(self.organizer)
        self.config = load_config()

    def on_mount(self):
        self.update_watcher_state()

    def update_watcher_state(self):
        source = self.config.get("source_folder", "")
        if self.config.get("auto_mode") and source:
            try:
                self.watcher.start(source)
                self.notify("File Monitor started. [green]Active[/green]")
            except Exception as e:
                self.notify(f"Failed to start monitor: {e}", severity="error")
        else:
            self.watcher.stop()
            self.notify("File Monitor stopped. [yellow]Inactive[/yellow]")

    def action_cancel_operation(self):
        if self.organizer.is_running:
            self.organizer.cancel()
            self.notify("Operation cancelled")
        else:
            # Maybe they want to clear notification or something else?
            pass

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal():
            with Vertical(id="sidebar"):
                with Vertical(id="sidebar-header"):
                    yield Label("FileFlow", id="app-title")
                    yield Label("SEAMLESS DATA MANAGEMENT", id="app-tagline")
                
                yield ListView(
                    ListItem(Label("󰋜  Dashboard"), id="nav-dash"),
                    ListItem(Label("󰉋  Organize"), id="nav-org"),
                    ListItem(Label("󰍉  Search"), id="nav-search"),
                    ListItem(Label("󰧑  AI Assistant"), id="nav-ai"),
                    ListItem(Label("󰄄  Analytics"), id="nav-analytics"),
                    ListItem(Label("󰋚  History"), id="nav-history"),
                    ListItem(Label("󰒓  Settings"), id="nav-settings"),
                    id="nav-list"
                )
                yield Label("v1.0.0", id="app-version")
            
            with ContentSwitcher(initial="dash"):
                yield DashboardScreen(id="dash")
                yield OrganizeScreen(id="org")
                yield SearchScreen(id="search")
                yield AIAssistantScreen(id="ai")
                yield AnalyticsScreen(id="analytics")
                yield HistoryScreen(id="history")
                yield SettingsScreen(id="settings")
        yield Footer()

    def on_list_view_selected(self, event: ListView.Selected):
        nav_id = event.item.id
        screen_id = nav_id.replace("nav-", "")
        self.query_one(ContentSwitcher).current = screen_id

    def action_switch_screen(self, screen_id: str):
        self.query_one(ContentSwitcher).current = screen_id
        # Update selection in ListView
        nav_list = self.query_one("#nav-list")
        for i, item in enumerate(nav_list.children):
            if item.id == f"nav-{screen_id}":
                nav_list.index = i
                break

    def action_trigger_organize(self):
        self.action_switch_screen("org")
        # Logic to trigger organize in OrganizeScreen
        pass

if __name__ == "__main__":
    app = FileFlowApp()
    app.run()
