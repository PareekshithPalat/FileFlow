from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.widgets import Button, Input, Label, Select, Switch

from utils.config import clone_default_config, save_config


class SettingsScreen(Container):
    def compose(self) -> ComposeResult:
        with Horizontal(id="settings-header"):
            yield Label("Application Settings", classes="screen-title")
            with Horizontal(id="settings-actions-top"):
                yield Button("Save Changes", variant="success", id="btn-save-settings")
                yield Button("Reset", variant="error", id="btn-reset-settings")

        with VerticalScroll(classes="scroll-container"):
            with Vertical(classes="settings-container"):
                with Container(classes="settings-group"):
                    yield Label("Folders", classes="section-title")
                    yield Label("Source Folder:")
                    yield Input(id="set-source-folder")
                    yield Label("Destination Folder:")
                    yield Input(id="set-dest-folder")

                with Container(classes="settings-group"):
                    yield Label("AI Service", classes="section-title")
                    yield Label("Provider:")
                    yield Select(
                        [
                            ("Claude (Anthropic)", "claude"),
                            ("OpenAI (GPT-3.5)", "openai"),
                            ("Ollama (Local LLM)", "ollama"),
                        ],
                        value="claude",
                        id="set-ai-provider",
                    )

                    with Container(id="config-claude", classes="provider-config"):
                        yield Label("Claude API Key:")
                        yield Input(id="set-claude-key", password=True)

                    with Container(id="config-openai", classes="provider-config"):
                        yield Label("OpenAI API Key:")
                        yield Input(id="set-openai-key", password=True)

                    with Container(id="config-ollama", classes="provider-config"):
                        yield Label("Ollama Base URL:")
                        yield Input(id="set-ollama-url", placeholder="http://localhost:11434")

                with Container(classes="settings-group"):
                    yield Label("Automation", classes="section-title")
                    with Horizontal(classes="settings-row"):
                        yield Label("Real-time Monitoring (Watchdog)")
                        yield Switch(id="set-auto-mode")

    def on_mount(self):
        self.load_form(self.app.config)

    def on_show(self):
        self.load_form(self.app.config)

    def load_form(self, config):
        self.query_one("#set-source-folder", Input).value = config.get("source_folder", "")
        self.query_one("#set-dest-folder", Input).value = config.get("destination_folder", "")

        provider = config.get("ai_provider", "claude")
        self.query_one("#set-ai-provider", Select).value = provider
        self.query_one("#set-claude-key", Input).value = config.get("ai_api_key", "")
        self.query_one("#set-openai-key", Input).value = config.get("openai_api_key", "")
        self.query_one("#set-ollama-url", Input).value = config.get(
            "ollama_base_url", "http://localhost:11434"
        )
        self.query_one("#set-auto-mode", Switch).value = config.get("auto_mode", False)
        self.update_provider_visibility(provider)

    def on_select_changed(self, event: Select.Changed):
        if event.select.id == "set-ai-provider":
            self.update_provider_visibility(str(event.value))

    def update_provider_visibility(self, provider: str):
        self.query_one("#config-claude").display = provider == "claude"
        self.query_one("#config-openai").display = provider == "openai"
        self.query_one("#config-ollama").display = provider == "ollama"

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "btn-save-settings":
            self.save_settings()
        elif event.button.id == "btn-reset-settings":
            self.reset_settings()

    def save_settings(self):
        new_config = self.app.config.copy()
        new_config["source_folder"] = self.query_one("#set-source-folder", Input).value.strip()
        new_config["destination_folder"] = self.query_one("#set-dest-folder", Input).value.strip()

        provider_val = self.query_one("#set-ai-provider", Select).value
        if provider_val == Select.BLANK:
            new_config["ai_provider"] = "claude"
        else:
            new_config["ai_provider"] = str(provider_val)

        new_config["ai_api_key"] = self.query_one("#set-claude-key", Input).value.strip()
        new_config["openai_api_key"] = self.query_one("#set-openai-key", Input).value.strip()
        new_config["ollama_base_url"] = self.query_one("#set-ollama-url", Input).value.strip()
        new_config["auto_mode"] = self.query_one("#set-auto-mode", Switch).value

        old_auto = self.app.config.get("auto_mode", False)
        old_source = self.app.config.get("source_folder", "")
        save_config(new_config)
        self.app.config = new_config
        if old_auto != new_config["auto_mode"] or old_source != new_config["source_folder"]:
            self.app.update_watcher_state()

        self.notify("Settings saved!")

    def reset_settings(self):
        default_config = clone_default_config()
        save_config(default_config)
        self.app.config = default_config
        self.load_form(default_config)
        self.app.update_watcher_state()
        self.notify("Settings reset to defaults.")
