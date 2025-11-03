"""
Main ingestion pipeline
"""
import argparse
from pathlib import Path
from loguru import logger
from config import get_config
from utils.file_utils import read_file_content
from utils.spark_utils import get_spark_session, stop_spark_session
from ingestion.repository_cloner import RepositoryCloner
from ingestion.entity_extractor import EntityExtractor
from ingestion.graph_builder import GraphBuilder


def ingest_repository(repo_url: str, repo_name: str = None, use_spark: bool = True):
    """
    Main ingestion pipeline
    
    Args:
        repo_url: Git repository URL
        repo_name: Optional repository name
        use_spark: Whether to use Spark for distributed processing
    """
    logger.info("=" * 80)
    logger.info("PHASE 1: INGESTION & GRAPH CREATION")
    logger.info("=" * 80)
    
    config = get_config()
    
    # Step 1: Clone repository and collect files
    logger.info("\n[STEP 1] Cloning repository and collecting files...")
    cloner = RepositoryCloner()
    repo_path, code_files = cloner.clone_and_collect(repo_url, repo_name)
    
    if not code_files:
        logger.error("No code files found in repository!")
        return
    
    # Determine repo name
    if repo_name is None:
        repo_name = repo_path.name
    
    # Step 2: Extract entities from code files
    logger.info("\n[STEP 2] Extracting entities from code files...")
    extractor = EntityExtractor()
    
    if use_spark and len(code_files) > 10:
        # Use Spark for parallel processing
        logger.info("Using Spark for distributed processing...")
        spark_config = config.spark_config
        spark = get_spark_session(
            app_name=spark_config.get('app_name', 'SmartCodeAssistant'),
            master=spark_config.get('master', 'local[*]'),
            executor_memory=spark_config.get('executor_memory', '4g'),
            driver_memory=spark_config.get('driver_memory', '2g')
        )
        
        # Note: For simplicity, we'll process sequentially
        # In production, you'd want to properly distribute this across Spark
        entities_list = []
        for file_path in code_files:
            content = read_file_content(file_path)
            entities = extractor.extract_entities(file_path, content)
            entities_list.append(entities)
        
        stop_spark_session(spark)
    else:
        # Sequential processing
        logger.info("Processing files sequentially...")
        entities_list = []
        for i, file_path in enumerate(code_files, 1):
            logger.info(f"Processing {i}/{len(code_files)}: {file_path.name}")
            content = read_file_content(file_path)
            entities = extractor.extract_entities(file_path, content)
            entities_list.append(entities)
    
    logger.success(f"Extracted entities from {len(entities_list)} files")
    
    # Step 3: Build knowledge graph
    logger.info("\n[STEP 3] Building knowledge graph in Neo4j...")
    builder = GraphBuilder()
    builder.build_graph(entities_list, repo_name)
    builder.close()
    
    logger.info("\n" + "=" * 80)
    logger.success("INGESTION COMPLETE!")
    logger.info("=" * 80)
    logger.info(f"Repository: {repo_name}")
    logger.info(f"Files processed: {len(code_files)}")
    logger.info(f"Entities extracted: {len(entities_list)}")
    logger.info("\nYou can now query the knowledge graph using the query interface.")


def main():
    """Command line interface for ingestion"""
    parser = argparse.ArgumentParser(
        description='Smart Code Assistant - Repository Ingestion'
    )
    parser.add_argument(
        '--repo-url',
        required=True,
        help='Git repository URL to ingest'
    )
    parser.add_argument(
        '--repo-name',
        help='Optional repository name (defaults to repo folder name)'
    )
    parser.add_argument(
        '--no-spark',
        action='store_true',
        help='Disable Spark for processing (use sequential processing)'
    )
    parser.add_argument(
        '--config',
        help='Path to custom configuration file'
    )
    
    args = parser.parse_args()
    
    # Load configuration
    if args.config:
        get_config(args.config)
    else:
        get_config()
    
    # Run ingestion
    try:
        ingest_repository(
            repo_url=args.repo_url,
            repo_name=args.repo_name,
            use_spark=not args.no_spark
        )
    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
        raise


if __name__ == '__main__':
    main()
