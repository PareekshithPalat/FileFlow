import anthropic
from ..base import AIProvider

class ClaudeProvider(AIProvider):
    def __init__(self, api_key: str):
        self.client = anthropic.Anthropic(api_key=api_key) if api_key else None

    def get_response(self, prompt: str) -> str:
        if not self.client:
            return "Error: Claude API key not set."
        
        try:
            response = self.client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=1024,
                system="You are FileFlow AI. Always return file operations in JSON format if requested. Also provide short natural language explanations.",
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        except Exception as e:
            return f"Claude AI Error: {e}"
