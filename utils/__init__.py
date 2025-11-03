"""
Utility functions for the Smart Code Assistant
"""
from .file_utils import clone_repository, get_code_files, read_file_content
from .spark_utils import get_spark_session, process_files_with_spark
from .neo4j_utils import Neo4jConnection, create_indexes

__all__ = [
    'clone_repository',
    'get_code_files',
    'read_file_content',
    'get_spark_session',
    'process_files_with_spark',
    'Neo4jConnection',
    'create_indexes'
]
