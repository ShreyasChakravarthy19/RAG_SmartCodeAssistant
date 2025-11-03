"""
Repository cloning and file collection
"""
from pathlib import Path
from typing import List
from loguru import logger
from utils.file_utils import clone_repository, get_code_files
from config import get_config


class RepositoryCloner:
    """Handles repository cloning and file discovery"""
    
    def __init__(self):
        self.config = get_config()
        self.clone_dir = self.config.get('repository.clone_dir', './data/repositories')
        self.supported_extensions = self.config.get(
            'repository.supported_extensions',
            ['.py', '.js', '.java']
        )
        self.max_file_size_mb = self.config.get('repository.max_file_size_mb', 5)
    
    def clone_and_collect(self, repo_url: str, repo_name: str = None) -> tuple[Path, List[Path]]:
        """
        Clone repository and collect code files
        
        Args:
            repo_url: Git repository URL
            repo_name: Optional repository name
        
        Returns:
            Tuple of (repository path, list of code files)
        """
        logger.info(f"Starting repository cloning for: {repo_url}")
        
        # Clone repository
        repo_path = clone_repository(repo_url, self.clone_dir, repo_name)
        
        # Collect code files
        code_files = get_code_files(
            repo_path,
            self.supported_extensions,
            self.max_file_size_mb
        )
        
        logger.success(f"Repository cloned and {len(code_files)} files collected")
        return repo_path, code_files
