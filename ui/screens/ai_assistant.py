from textual.app import ComposeResult
from textual.widgets import Label, Input, Button, RichLog, Static
from textual.containers import Vertical, Horizontal, VerticalScroll, Container
import threading
from ai.factory import MultiLLMFactory
from ai.commands import parse_ai_command, execute_ai_command

class AIAssistantScreen(Container):
    def compose(self) -> ComposeResult:
        with Vertical():
            yield Label("AI Assistant", classes="screen-title")
            yield Label("Ask me to move files, search, or explain things.", classes="subtitle")
            yield RichLog(id="chat-log", highlight=True, markup=True)
            with Horizontal(id="ai-input-area"):
                yield Input(placeholder="e.g., 'Move all PDFs to Documents'", id="chat-input")
                yield Button("Send", variant="primary", id="btn-send")

    def on_mount(self):
        self.refresh_ai_state()

    def on_show(self):
        self.refresh_ai_state()

    def refresh_ai_state(self):
        # Refresh client with latest config
        new_provider = str(self.app.config.get("ai_provider", "claude")).upper()
        
        # Avoid redundant log messages
        if hasattr(self, "current_provider") and self.current_provider == new_provider:
            return
            
        self.current_provider = new_provider
        self.ai_client = MultiLLMFactory.get_provider(self.app.config)
        
        chat_log = self.query_one("#chat-log")
        chat_log.write(f"[bold cyan]SYSTEM:[/bold cyan] Switched to AI Provider: [bold green]{new_provider}[/bold green]")
        chat_log.scroll_end()

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "btn-send":
            self.send_message()

    def on_input_submitted(self, event: Input.Submitted):
        if event.input.id == "chat-input":
            self.send_message()

    def send_message(self):
        input_widget = self.query_one("#chat-input")
        message = input_widget.value.strip()
        if not message:
            return

        chat_log = self.query_one("#chat-log")
        chat_log.write(f"[bold green]You:[/bold green] {message}")
        input_widget.value = ""
        chat_log.scroll_end()

        # Update client in case settings changed
        self.ai_client = MultiLLMFactory.get_provider(self.app.config)

        def get_ai_response():
            response = self.ai_client.get_response(message)
            self.app.call_from_thread(self.handle_ai_response, response)

        threading.Thread(target=get_ai_response).start()

    def handle_ai_response(self, response):
        chat_log = self.query_one("#chat-log")
        
        # Check for commands
        command = parse_ai_command(response)
        if command:
            # Show the natural explanation if present
            # We assume the AI might have nested the JSON or just returned JSON.
            # parse_ai_command should extract the JSON part.
            chat_log.write(f"[bold magenta]AI:[/bold magenta] {response}")
            chat_log.write(f"[italic yellow]Executing command: {command['action']}...[/italic yellow]")
            
            # Execute in thread to avoid UI lag
            def run_cmd():
                res = execute_ai_command(command, self.app)
                self.app.call_from_thread(chat_log.write, f"[bold green]System:[/bold green] {res}")
                self.app.call_from_thread(chat_log.scroll_end)
            
            threading.Thread(target=run_cmd).start()
        else:
            chat_log.write(f"[bold magenta]AI:[/bold magenta] {response}")
        
        chat_log.scroll_end()
