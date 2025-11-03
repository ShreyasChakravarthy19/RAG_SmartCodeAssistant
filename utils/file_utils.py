"""
File utilities for repository cloning and file operations
"""
import os
import git
from pathlib import Path
from typing import List, Set
from loguru import logger


def clone_repository(repo_url: str, clone_dir: str, repo_name: str = None) -> Path:
    """
    Clone a git repository to the specified directory
    
    Args:
        repo_url: URL of the git repository
        clone_dir: Directory to clone the repository into
        repo_name: Optional name for the repository directory
    
    Returns:
        Path to the cloned repository
    """
    try:
        # Extract repo name from URL if not provided
        if repo_name is None:
            repo_name = repo_url.rstrip('/').split('/')[-1]
            if repo_name.endswith('.git'):
                repo_name = repo_name[:-4]
        
        # Create clone directory if it doesn't exist
        clone_path = Path(clone_dir) / repo_name
        clone_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Clone or update repository
        if clone_path.exists():
            logger.info(f"Repository already exists at {clone_path}, pulling latest changes...")
            repo = git.Repo(clone_path)
            origin = repo.remotes.origin
            origin.pull()
        else:
            logger.info(f"Cloning repository from {repo_url} to {clone_path}...")
            git.Repo.clone_from(repo_url, clone_path)
        
        logger.success(f"Repository ready at {clone_path}")
        return clone_path
    
    except Exception as e:
        logger.error(f"Failed to clone repository: {e}")
        raise


def get_code_files(
    repo_path: Path,
    supported_extensions: List[str],
    max_file_size_mb: float = 5
) -> List[Path]:
    """
    Get all code files from the repository
    
    Args:
        repo_path: Path to the repository
        supported_extensions: List of file extensions to include
        max_file_size_mb: Maximum file size in MB
    
    Returns:
        List of file paths
    """
    code_files = []
    max_size_bytes = max_file_size_mb * 1024 * 1024
    
    # Directories to skip
    skip_dirs = {'.git', '__pycache__', 'node_modules', 'venv', 'env', 
                 '.venv', 'build', 'dist', 'target', '.idea', '.vscode'}
    
    logger.info(f"Scanning repository at {repo_path} for code files...")
    
    for root, dirs, files in os.walk(repo_path):
        # Remove skip directories from dirs in-place to prevent walking into them
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        
        for file in files:
            file_path = Path(root) / file
            
            # Check extension
            if file_path.suffix in supported_extensions:
                # Check file size
                try:
                    if file_path.stat().st_size <= max_size_bytes:
                        code_files.append(file_path)
                    else:
                        logger.warning(f"Skipping large file: {file_path}")
                except Exception as e:
                    logger.warning(f"Error checking file {file_path}: {e}")
    
    logger.info(f"Found {len(code_files)} code files")
    return code_files


def read_file_content(file_path: Path) -> str:
    """
    Read content from a file with error handling
    
    Args:
        file_path: Path to the file
    
    Returns:
        File content as string
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        # Try with different encoding
        try:
            with open(file_path, 'r', encoding='latin-1') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Failed to read file {file_path}: {e}")
            return ""
    except Exception as e:
        logger.error(f"Failed to read file {file_path}: {e}")
        return ""


def get_relative_path(file_path: Path, repo_path: Path) -> str:
    """
    Get relative path of file from repository root
    
    Args:
        file_path: Absolute file path
        repo_path: Repository root path
    
    Returns:
        Relative path as string
    """
    try:
        return str(file_path.relative_to(repo_path))
    except ValueError:
        return str(file_path)
