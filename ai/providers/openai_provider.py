from ..base import AIProvider
import requests

class OpenAIProvider(AIProvider):
    def __init__(self, api_key: str):
        self.api_key = api_key

    def get_response(self, prompt: str) -> str:
        if not self.api_key:
            return "Error: OpenAI API key not set."
        
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            data = {
                "model": "gpt-3.5-turbo", # Default to lightweight for speed
                "messages": [
                    {"role": "system", "content": "You are FileFlow AI. Always return file operations in JSON format if requested. Also provide short natural language explanations."},
                    {"role": "user", "content": prompt}
                ]
            }
            response = requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=data, timeout=30)
            if response.status_code == 200:
                return response.json()["choices"][0]["message"]["content"]
            return f"OpenAI Error: {response.text}"
        except Exception as e:
            return f"OpenAI Error: {e}"
