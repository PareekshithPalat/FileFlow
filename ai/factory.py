from .providers.claude_provider import ClaudeProvider
from .providers.openai_provider import OpenAIProvider
from .providers.ollama_provider import OllamaProvider

class MultiLLMFactory:
    @staticmethod
    def get_provider(config: dict):
        provider_name = config.get("ai_provider", "claude").lower()
        
        if provider_name == "openai":
            return OpenAIProvider(config.get("openai_api_key"))
        elif provider_name == "ollama":
            return OllamaProvider(config.get("ollama_base_url", "http://localhost:11434"))
        else:
            return ClaudeProvider(config.get("ai_api_key"))
