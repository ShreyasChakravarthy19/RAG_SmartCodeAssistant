"""
Neo4j database utilities
"""
from neo4j import GraphDatabase
from typing import Dict, List, Any, Optional
from loguru import logger


class Neo4jConnection:
    """Neo4j database connection manager"""
    
    def __init__(self, uri: str, username: str, password: str, database: str = "neo4j"):
        """
        Initialize Neo4j connection
        
        Args:
            uri: Neo4j connection URI
            username: Database username
            password: Database password
            database: Database name
        """
        self.uri = uri
        self.username = username
        self.password = password
        self.database = database
        self.driver = None
        self.connect()
    
    def connect(self):
        """Establish connection to Neo4j"""
        try:
            self.driver = GraphDatabase.driver(
                self.uri,
                auth=(self.username, self.password)
            )
            # Test connection
            with self.driver.session(database=self.database) as session:
                result = session.run("RETURN 1 AS num")
                result.single()
            logger.success(f"Connected to Neo4j at {self.uri}")
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            raise
    
    def close(self):
        """Close Neo4j connection"""
        if self.driver:
            self.driver.close()
            logger.info("Neo4j connection closed")
    
    def execute_query(self, query: str, parameters: Dict = None) -> List[Dict]:
        """
        Execute a Cypher query
        
        Args:
            query: Cypher query string
            parameters: Query parameters
        
        Returns:
            List of result records as dictionaries
        """
        try:
            with self.driver.session(database=self.database) as session:
                result = session.run(query, parameters or {})
                return [dict(record) for record in result]
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            logger.error(f"Query: {query}")
            raise
    
    def execute_write(self, query: str, parameters: Dict = None) -> Any:
        """
        Execute a write transaction
        
        Args:
            query: Cypher query string
            parameters: Query parameters
        
        Returns:
            Query result
        """
        try:
            with self.driver.session(database=self.database) as session:
                result = session.write_transaction(
                    lambda tx: tx.run(query, parameters or {}).data()
                )
                return result
        except Exception as e:
            logger.error(f"Write transaction failed: {e}")
            logger.error(f"Query: {query}")
            raise
    
    def clear_database(self):
        """Clear all nodes and relationships from the database"""
        try:
            query = "MATCH (n) DETACH DELETE n"
            self.execute_write(query)
            logger.warning("Database cleared")
        except Exception as e:
            logger.error(f"Failed to clear database: {e}")
            raise
    
    def create_node(self, label: str, properties: Dict) -> int:
        """
        Create a node with given label and properties
        
        Args:
            label: Node label
            properties: Node properties
        
        Returns:
            Node ID
        """
        query = f"""
        CREATE (n:{label} $props)
        RETURN id(n) as node_id
        """
        result = self.execute_write(query, {"props": properties})
        return result[0]['node_id'] if result else None
    
    def create_relationship(
        self,
        from_label: str,
        from_property: str,
        from_value: Any,
        to_label: str,
        to_property: str,
        to_value: Any,
        rel_type: str,
        rel_properties: Dict = None
    ):
        """
        Create a relationship between two nodes
        
        Args:
            from_label: Source node label
            from_property: Source node property to match
            from_value: Source node property value
            to_label: Target node label
            to_property: Target node property to match
            to_value: Target node property value
            rel_type: Relationship type
            rel_properties: Relationship properties
        """
        query = f"""
        MATCH (from:{from_label} {{{from_property}: $from_value}})
        MATCH (to:{to_label} {{{to_property}: $to_value}})
        MERGE (from)-[r:{rel_type}]->(to)
        """
        
        if rel_properties:
            query += "\nSET r += $rel_props"
        
        query += "\nRETURN r"
        
        params = {
            "from_value": from_value,
            "to_value": to_value
        }
        if rel_properties:
            params["rel_props"] = rel_properties
        
        self.execute_write(query, params)
    
    def batch_create_nodes(self, label: str, nodes: List[Dict]):
        """
        Create multiple nodes in a batch
        
        Args:
            label: Node label
            nodes: List of node properties
        """
        query = f"""
        UNWIND $nodes AS node_data
        CREATE (n:{label})
        SET n = node_data
        """
        self.execute_write(query, {"nodes": nodes})
        logger.info(f"Created {len(nodes)} {label} nodes")
    
    def get_node_count(self, label: Optional[str] = None) -> int:
        """
        Get count of nodes
        
        Args:
            label: Optional label to filter nodes
        
        Returns:
            Node count
        """
        if label:
            query = f"MATCH (n:{label}) RETURN count(n) as count"
        else:
            query = "MATCH (n) RETURN count(n) as count"
        
        result = self.execute_query(query)
        return result[0]['count'] if result else 0


def create_indexes(conn: Neo4jConnection):
    """
    Create indexes for better query performance
    
    Args:
        conn: Neo4jConnection instance
    """
    indexes = [
        "CREATE INDEX function_name_idx IF NOT EXISTS FOR (f:Function) ON (f.name)",
        "CREATE INDEX class_name_idx IF NOT EXISTS FOR (c:Class) ON (c.name)",
        "CREATE INDEX module_name_idx IF NOT EXISTS FOR (m:Module) ON (m.name)",
        "CREATE INDEX file_path_idx IF NOT EXISTS FOR (f:File) ON (f.path)",
        "CREATE INDEX repository_name_idx IF NOT EXISTS FOR (r:Repository) ON (r.name)",
    ]
    
    for index_query in indexes:
        try:
            conn.execute_write(index_query)
            logger.info(f"Index created: {index_query.split('FOR')[1].split('ON')[0].strip()}")
        except Exception as e:
            logger.warning(f"Index creation skipped or failed: {e}")
