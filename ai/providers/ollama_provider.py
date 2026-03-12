import requests
from ..base import AIProvider

class OllamaProvider(AIProvider):
    def __init__(self, base_url: str):
        self.base_url = base_url

    def get_response(self, prompt: str) -> str:
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": "llama3",
                    "prompt": prompt,
                    "stream": False,
                    "system": "You are FileFlow AI. Always return file operations in JSON format if requested. Also provide short natural language explanations."
                },
                timeout=30
            )
            if response.status_code == 200:
                return response.json().get("response", "Error: No response from Ollama.")
            return f"Ollama Error: Status {response.status_code}"
        except Exception as e:
            return f"Ollama Error: {e}"
