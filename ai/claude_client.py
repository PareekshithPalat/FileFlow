import anthropic
from utils.config import load_config
from utils.logger import log_operation

class ClaudeClient:
    def __init__(self):
        self.config = load_config()
        self.api_key = self.config.get("ai_api_key", "")
        self.client = None
        if self.api_key:
            self.client = anthropic.Anthropic(api_key=self.api_key)

    def get_response(self, prompt):
        if not self.client:
            return "AI unavailable - API key missing in settings."
        
        try:
            message = self.client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=1024,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                system="""You are FileFlow AI, an intelligent file organizer assistant. 
                If the user asks for a file operation (move, search/find, create folder), include a JSON block in your response using this format:
                {"action": "move", "filter": ".pdf", "destination": "Documents"}
                {"action": "search", "query": "filename"}
                {"action": "create_folder", "name": "New Folder"}
                
                Always explain what you are doing in natural language as well."""
            )
            return message.content[0].text
        except Exception as e:
            log_operation(f"AI Error: {e}")
            return "AI unavailable - try again later."

    def parse_command(self, user_input):
        # In a real implementation, we would use Claude to return structured instructions.
        # For this version, we'll ask Claude to describe the action and we'll summarize it.
        prompt = f"The user said: '{user_input}'. If this is a command to move files, explain what should be moved and where in a short sentence. If it's a question, answer it."
        return self.get_response(prompt)
