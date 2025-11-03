"""
Configuration loader for Smart Code Assistant
"""
import os
import yaml
from pathlib import Path
from typing import Dict, Any
from loguru import logger


class Config:
    """Configuration manager for the application"""
    
    def __init__(self, config_path: str = None):
        if config_path is None:
            # Default to config/config.yaml in project root
            project_root = Path(__file__).parent.parent
            config_path = project_root / "config" / "config.yaml"
        
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self._setup_logging()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        try:
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f)
            logger.info(f"Configuration loaded from {self.config_path}")
            return config
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            raise
    
    def _setup_logging(self):
        """Setup logging based on configuration"""
        log_config = self.config.get('logging', {})
        log_file = log_config.get('file', 'logs/app.log')
        
        # Create logs directory if it doesn't exist
        log_dir = Path(log_file).parent
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # Configure logger
        logger.add(
            log_file,
            rotation=log_config.get('rotation', '500 MB'),
            level=log_config.get('level', 'INFO'),
            format=log_config.get('format')
        )
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key (supports nested keys with dot notation)"""
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default
        
        return value
    
    @property
    def neo4j_config(self) -> Dict[str, Any]:
        """Get Neo4j configuration"""
        return self.config.get('neo4j', {})
    
    @property
    def ollama_config(self) -> Dict[str, Any]:
        """Get Ollama configuration"""
        return self.config.get('ollama', {})
    
    @property
    def spark_config(self) -> Dict[str, Any]:
        """Get Spark configuration"""
        return self.config.get('spark', {})
    
    @property
    def repository_config(self) -> Dict[str, Any]:
        """Get repository configuration"""
        return self.config.get('repository', {})
    
    @property
    def extraction_config(self) -> Dict[str, Any]:
        """Get extraction configuration"""
        return self.config.get('extraction', {})
    
    @property
    def query_config(self) -> Dict[str, Any]:
        """Get query configuration"""
        return self.config.get('query', {})


# Global configuration instance
_config = None

def get_config(config_path: str = None) -> Config:
    """Get global configuration instance"""
    global _config
    if _config is None:
        _config = Config(config_path)
    return _config
