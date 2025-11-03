"""
Apache Spark utilities for distributed processing
"""
from pyspark.sql import SparkSession
from pyspark import SparkConf
from typing import List, Callable, Any
from pathlib import Path
from loguru import logger


def get_spark_session(app_name: str = "SmartCodeAssistant", 
                      master: str = "local[*]",
                      executor_memory: str = "4g",
                      driver_memory: str = "2g") -> SparkSession:
    """
    Create or get existing Spark session
    
    Args:
        app_name: Name of the Spark application
        master: Spark master URL
        executor_memory: Memory for executors
        driver_memory: Memory for driver
    
    Returns:
        SparkSession instance
    """
    try:
        conf = SparkConf()
        conf.setAppName(app_name)
        conf.setMaster(master)
        conf.set("spark.executor.memory", executor_memory)
        conf.set("spark.driver.memory", driver_memory)
        conf.set("spark.sql.adaptive.enabled", "true")
        conf.set("spark.sql.adaptive.coalescePartitions.enabled", "true")
        
        spark = SparkSession.builder.config(conf=conf).getOrCreate()
        
        logger.info(f"Spark session created: {app_name}")
        logger.info(f"Spark version: {spark.version}")
        logger.info(f"Master: {master}")
        
        return spark
    
    except Exception as e:
        logger.error(f"Failed to create Spark session: {e}")
        raise


def process_files_with_spark(
    spark: SparkSession,
    file_paths: List[Path],
    process_func: Callable[[str, str], Any],
    num_partitions: int = None
) -> List[Any]:
    """
    Process files in parallel using Spark
    
    Args:
        spark: SparkSession instance
        file_paths: List of file paths to process
        process_func: Function to process each file (takes file_path and content)
        num_partitions: Number of partitions (default: number of cores)
    
    Returns:
        List of processing results
    """
    try:
        # Convert paths to strings
        file_path_strings = [str(fp) for fp in file_paths]
        
        # Determine number of partitions
        if num_partitions is None:
            num_partitions = spark.sparkContext.defaultParallelism
        
        logger.info(f"Processing {len(file_path_strings)} files with {num_partitions} partitions")
        
        # Create RDD from file paths
        files_rdd = spark.sparkContext.parallelize(file_path_strings, num_partitions)
        
        # Process files
        def process_file_wrapper(file_path: str):
            """Wrapper to read and process file"""
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                return process_func(file_path, content)
            except Exception as e:
                logger.error(f"Error processing file {file_path}: {e}")
                return None
        
        # Map and collect results
        results = files_rdd.map(process_file_wrapper).filter(lambda x: x is not None).collect()
        
        logger.info(f"Processed {len(results)} files successfully")
        return results
    
    except Exception as e:
        logger.error(f"Failed to process files with Spark: {e}")
        raise


def stop_spark_session(spark: SparkSession):
    """
    Stop Spark session
    
    Args:
        spark: SparkSession instance to stop
    """
    try:
        spark.stop()
        logger.info("Spark session stopped")
    except Exception as e:
        logger.error(f"Error stopping Spark session: {e}")
