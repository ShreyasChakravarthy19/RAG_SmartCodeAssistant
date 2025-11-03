"""
Universal LLM client supporting Ollama (local), GitHub Models, OpenAI, Anthropic, Groq
"""
import os
from typing import Optional
from loguru import logger
from config import get_config


class LLMClient:
    def __init__(self, config: dict):
        self.provider = config.get("provider", "groq")
        self.config = config
        
        # Get API keys from environment variables first, then config
        if self.provider == "github":
            api_key = os.getenv("GITHUB_TOKEN") or config.get("github", {}).get("api_key", "")
        elif self.provider == "groq":
            api_key = os.getenv("GROQ_API_KEY") or config.get("groq", {}).get("api_key", "")
        elif self.provider == "openai":
            api_key = os.getenv("OPENAI_API_KEY") or config.get("openai", {}).get("api_key", "")
        elif self.provider == "anthropic":
            api_key = os.getenv("ANTHROPIC_API_KEY") or config.get("anthropic", {}).get("api_key", "")
        else:
            api_key = ""
        
        if not api_key and self.provider != "ollama":
            raise ValueError(f"{self.provider.upper()} token required. Set in config.yaml or {self.provider.upper()}_API_KEY env var")
        
        # Initialize the appropriate client
        self._init_client(provider_config)
        logger.info(f"LLMClient initialized with provider: {self.provider}, model: {self.model}")
    
    def _init_client(self, provider_config: dict):
        """Initialize provider-specific client"""
        if self.provider == 'ollama':
            import ollama
            self.client = ollama
            self.client_type = 'ollama'
            
        elif self.provider == 'github':
            from openai import OpenAI
            api_key = provider_config.get('api_key') or os.getenv('GITHUB_TOKEN')
            if not api_key:
                raise ValueError("GitHub token required. Set in config.yaml or GITHUB_TOKEN env var")
            
            self.client = OpenAI(
                base_url=provider_config.get('base_url', 'https://models.inference.ai.azure.com'),
                api_key=api_key
            )
            self.client_type = 'openai'
            
        elif self.provider == 'openai':
            from openai import OpenAI
            api_key = provider_config.get('api_key') or os.getenv('OPENAI_API_KEY')
            if not api_key:
                raise ValueError("OpenAI API key required. Set in config.yaml or OPENAI_API_KEY env var")
            
            self.client = OpenAI(api_key=api_key)
            self.client_type = 'openai'
            
        elif self.provider == 'groq':
            from groq import Groq
            api_key = provider_config.get('api_key') or os.getenv('GROQ_API_KEY')
            if not api_key:
                raise ValueError("Groq API key required. Set in config.yaml or GROQ_API_KEY env var")
            
            self.client = Groq(api_key=api_key)
            self.client_type = 'groq'
            
        elif self.provider == 'anthropic':
            from anthropic import Anthropic
            api_key = provider_config.get('api_key') or os.getenv('ANTHROPIC_API_KEY')
            if not api_key:
                raise ValueError("Anthropic API key required. Set in config.yaml or ANTHROPIC_API_KEY env var")
            
            self.client = Anthropic(api_key=api_key)
            self.client_type = 'anthropic'
        else:
            raise ValueError(f"Unknown provider: {self.provider}")
    
    def generate(self, prompt: str, **kwargs) -> str:
        """
        Generate text completion using configured LLM provider
        
        Args:
            prompt: The input prompt
            **kwargs: Additional generation parameters
            
        Returns:
            Generated text
        """
        try:
            logger.debug(f"Generating with {self.provider}, prompt length: {len(prompt)}")
            
            if self.client_type == 'ollama':
                options = {
                    'temperature': kwargs.get('temperature', self.temperature),
                }
                response = self.client.generate(
                    model=self.model,
                    prompt=prompt,
                    options=options
                )
                result = response.get('response', '')
                
            elif self.client_type == 'openai':
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=kwargs.get('temperature', self.temperature),
                    max_tokens=kwargs.get('max_tokens', self.max_tokens)
                )
                result = response.choices[0].message.content
                
            elif self.client_type == 'groq':
                # Groq uses OpenAI-compatible API
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=kwargs.get('temperature', self.temperature),
                    max_tokens=kwargs.get('max_tokens', self.max_tokens)
                )
                result = response.choices[0].message.content
                
            elif self.client_type == 'anthropic':
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=kwargs.get('max_tokens', self.max_tokens),
                    temperature=kwargs.get('temperature', self.temperature),
                    messages=[{"role": "user", "content": prompt}]
                )
                result = response.content[0].text
            else:
                raise ValueError(f"Unknown client type: {self.client_type}")
            
            logger.debug(f"Generated response length: {len(result)}")
            return result
            
        except Exception as e:
            logger.error(f"Error generating with {self.provider}: {e}")
            raise


# Singleton instance
_client = None

def get_llm_client() -> LLMClient:
    """Get singleton LLM client instance"""
    global _client
    if _client is None:
        _client = LLMClient()
    return _client

# Backward compatibility
get_ollama_client = get_llm_client
