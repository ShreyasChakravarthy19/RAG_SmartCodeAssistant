"""
Entity extraction using universal LLM client (supports local Ollama and cloud models)
"""
from pathlib import Path
from typing import Dict, List, Any
from loguru import logger
from config import get_config
from utils.ollama_client import get_llm_client
import json


class EntityExtractor:
    """Extracts code entities using LLM"""
    
    def __init__(self):
        self.config = get_config()
        self.llm = get_llm_client()
        
        logger.info(f"EntityExtractor initialized with LLM provider: {self.llm.provider}")
    
    def _create_extraction_prompt(self, file_path: str, language: str, code: str) -> str:
        """Create prompt for entity extraction"""
        return f"""You are an expert code analyzer. Analyze the following code and extract key entities and their relationships.

File: {file_path}
Language: {language}

Code:
```
{code}
```

Extract the following information and output ONLY valid JSON (no additional text):
1. Classes: name, description, methods, parent classes
2. Functions: name, description, parameters, return type, calls to other functions
3. Imports/Dependencies: module names
4. Interfaces (if applicable)

Output format (JSON only):
{{
  "classes": [
    {{"name": "ClassName", "description": "brief description", "methods": ["method1", "method2"], "inherits": ["ParentClass"]}}
  ],
  "functions": [
    {{"name": "function_name", "description": "brief description", "parameters": ["param1", "param2"], "calls": ["other_function"]}}
  ],
  "imports": ["module1", "module2"],
  "interfaces": []
}}

IMPORTANT: Return ONLY the JSON object, no markdown, no explanations."""
    
    def extract_entities(self, file_path: Path, code_content: str) -> Dict[str, Any]:
        """
        Extract entities from code file
        
        Args:
            file_path: Path to the code file
            code_content: Content of the code file
        
        Returns:
            Dictionary containing extracted entities
        """
        try:
            # Determine language from file extension
            language = self._get_language(file_path)
            
            # Truncate very long code
            max_length = 4000
            if len(code_content) > max_length:
                code_content = code_content[:max_length] + "\n# ... (truncated)"
                logger.warning(f"Code truncated for {file_path}")
            
            # Create prompt
            prompt = self._create_extraction_prompt(
                file_path=str(file_path),
                language=language,
                code=code_content
            )
            
            # Run extraction using universal LLM client
            logger.info(f"Extracting entities from {file_path}")
            response = self.llm.generate(prompt)
            
            # Parse JSON response
            entities = self._parse_response(response, file_path)
            
            # Add metadata
            entities['file_path'] = str(file_path)
            entities['language'] = language
            
            logger.success(f"Extracted entities from {file_path}")
            return entities
        
        except Exception as e:
            logger.error(f"Failed to extract entities from {file_path}: {e}")
            return self._empty_entities(str(file_path), self._get_language(file_path))
    
    def _parse_response(self, response: str, file_path: Path) -> Dict[str, Any]:
        """Parse LLM response into structured data"""
        try:
            # Remove markdown code blocks if present
            response = response.strip()
            if response.startswith('```'):
                lines = response.split('\n')
                response = '\n'.join(lines[1:-1])
            
            # Parse JSON
            entities = json.loads(response)
            
            # Validate structure
            if 'classes' not in entities:
                entities['classes'] = []
            if 'functions' not in entities:
                entities['functions'] = []
            if 'imports' not in entities:
                entities['imports'] = []
            if 'interfaces' not in entities:
                entities['interfaces'] = []
            
            return entities
        
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response for {file_path}: {e}")
            logger.debug(f"Response: {response}")
            return self._empty_entities(str(file_path), self._get_language(file_path))
    
    def _get_language(self, file_path: Path) -> str:
        """Determine programming language from file extension"""
        extension_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.java': 'java',
            '.cpp': 'c++',
            '.c': 'c',
            '.h': 'c/c++',
            '.go': 'go',
            '.rs': 'rust',
            '.rb': 'ruby',
        }
        return extension_map.get(file_path.suffix, 'unknown')
    
    def _empty_entities(self, file_path: str, language: str) -> Dict[str, Any]:
        """Return empty entities structure"""
        return {
            'file_path': file_path,
            'language': language,
            'classes': [],
            'functions': [],
            'imports': [],
            'interfaces': []
        }
    
    def batch_extract(self, files_and_contents: List[tuple[Path, str]]) -> List[Dict[str, Any]]:
        """
        Extract entities from multiple files
        
        Args:
            files_and_contents: List of (file_path, content) tuples
        
        Returns:
            List of extracted entities
        """
        results = []
        total = len(files_and_contents)
        
        for i, (file_path, content) in enumerate(files_and_contents, 1):
            logger.info(f"Processing file {i}/{total}: {file_path}")
            entities = self.extract_entities(file_path, content)
            results.append(entities)
        
        return results
