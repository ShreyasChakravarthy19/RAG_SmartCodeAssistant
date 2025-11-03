"""
Graph builder for populating Neo4j
"""
from typing import Dict, List, Any
from loguru import logger
from utils.neo4j_utils import Neo4jConnection, create_indexes
from config import get_config


class GraphBuilder:
    """Builds knowledge graph in Neo4j from extracted entities"""
    
    def __init__(self, neo4j_conn: Neo4jConnection = None):
        """
        Initialize GraphBuilder
        
        Args:
            neo4j_conn: Optional Neo4jConnection instance
        """
        if neo4j_conn is None:
            config = get_config()
            neo4j_config = config.neo4j_config
            self.conn = Neo4jConnection(
                uri=neo4j_config['uri'],
                username=neo4j_config['username'],
                password=neo4j_config['password'],
                database=neo4j_config.get('database', 'neo4j')
            )
        else:
            self.conn = neo4j_conn
        
        # Create indexes
        create_indexes(self.conn)
        
        logger.info("GraphBuilder initialized")
    
    def create_repository_node(self, repo_name: str, repo_url: str = None) -> int:
        """
        Create repository node
        
        Args:
            repo_name: Repository name
            repo_url: Optional repository URL
        
        Returns:
            Repository node ID
        """
        properties = {
            'name': repo_name,
            'url': repo_url or 'unknown'
        }
        
        query = """
        MERGE (r:Repository {name: $name})
        ON CREATE SET r.url = $url, r.created_at = datetime()
        ON MATCH SET r.updated_at = datetime()
        RETURN id(r) as node_id
        """
        
        result = self.conn.execute_write(query, properties)
        repo_id = result[0]['node_id'] if result else None
        logger.info(f"Repository node created: {repo_name}")
        return repo_id
    
    def build_graph(self, entities_list: List[Dict[str, Any]], repo_name: str):
        """
        Build knowledge graph from extracted entities
        
        Args:
            entities_list: List of extracted entities from files
            repo_name: Repository name
        """
        logger.info(f"Building graph for repository: {repo_name}")
        
        # Create repository node
        repo_id = self.create_repository_node(repo_name)
        
        total_files = len(entities_list)
        for i, entities in enumerate(entities_list, 1):
            logger.info(f"Processing file {i}/{total_files}: {entities.get('file_path')}")
            self._process_file_entities(entities, repo_name)
        
        logger.success(f"Graph built successfully for {repo_name}")
        self._log_statistics()
    
    def _process_file_entities(self, entities: Dict[str, Any], repo_name: str):
        """Process entities from a single file"""
        file_path = entities.get('file_path')
        language = entities.get('language', 'unknown')
        
        # Create File node
        self._create_file_node(file_path, language, repo_name)
        
        # Create Module node (from file)
        module_name = self._get_module_name(file_path)
        self._create_module_node(module_name, file_path, repo_name)
        
        # Process imports
        for import_name in entities.get('imports', []):
            self._create_dependency_node(import_name, file_path)
        
        # Process classes
        for class_info in entities.get('classes', []):
            self._create_class_node(class_info, file_path, module_name)
        
        # Process functions
        for func_info in entities.get('functions', []):
            self._create_function_node(func_info, file_path, module_name)
        
        # Process interfaces
        for interface_info in entities.get('interfaces', []):
            self._create_interface_node(interface_info, file_path, module_name)
    
    def _create_file_node(self, file_path: str, language: str, repo_name: str):
        """Create File node"""
        query = """
        MATCH (r:Repository {name: $repo_name})
        MERGE (f:File {path: $file_path})
        ON CREATE SET f.language = $language, f.created_at = datetime()
        MERGE (r)-[:CONTAINS]->(f)
        """
        self.conn.execute_write(query, {
            'file_path': file_path,
            'language': language,
            'repo_name': repo_name
        })
    
    def _create_module_node(self, module_name: str, file_path: str, repo_name: str):
        """Create Module node"""
        query = """
        MATCH (f:File {path: $file_path})
        MERGE (m:Module {name: $module_name})
        ON CREATE SET m.file_path = $file_path
        MERGE (f)-[:DEFINES]->(m)
        """
        self.conn.execute_write(query, {
            'module_name': module_name,
            'file_path': file_path
        })
    
    def _create_class_node(self, class_info: Dict, file_path: str, module_name: str):
        """Create Class node and relationships"""
        class_name = class_info.get('name')
        if not class_name:
            return
        
        # Create Class node
        query = """
        MATCH (m:Module {name: $module_name})
        MERGE (c:Class {name: $class_name, module: $module_name})
        ON CREATE SET 
            c.description = $description,
            c.file_path = $file_path,
            c.created_at = datetime()
        MERGE (m)-[:CONTAINS]->(c)
        """
        self.conn.execute_write(query, {
            'class_name': class_name,
            'module_name': module_name,
            'description': class_info.get('description', ''),
            'file_path': file_path
        })
        
        # Create inheritance relationships
        for parent in class_info.get('inherits', []):
            self._create_inheritance(class_name, parent, module_name)
        
        # Create method relationships
        for method in class_info.get('methods', []):
            self._create_method_relationship(class_name, method, module_name)
    
    def _create_function_node(self, func_info: Dict, file_path: str, module_name: str):
        """Create Function node and relationships"""
        func_name = func_info.get('name')
        if not func_name:
            return
        
        # Create Function node
        query = """
        MATCH (m:Module {name: $module_name})
        MERGE (f:Function {name: $func_name, module: $module_name})
        ON CREATE SET 
            f.description = $description,
            f.parameters = $parameters,
            f.file_path = $file_path,
            f.created_at = datetime()
        MERGE (m)-[:CONTAINS]->(f)
        """
        self.conn.execute_write(query, {
            'func_name': func_name,
            'module_name': module_name,
            'description': func_info.get('description', ''),
            'parameters': func_info.get('parameters', []),
            'file_path': file_path
        })
        
        # Create function call relationships
        for called_func in func_info.get('calls', []):
            self._create_function_call(func_name, called_func, module_name)
    
    def _create_interface_node(self, interface_info: Dict, file_path: str, module_name: str):
        """Create Interface node"""
        interface_name = interface_info.get('name')
        if not interface_name:
            return
        
        query = """
        MATCH (m:Module {name: $module_name})
        MERGE (i:Interface {name: $interface_name, module: $module_name})
        ON CREATE SET 
            i.description = $description,
            i.file_path = $file_path,
            i.created_at = datetime()
        MERGE (m)-[:DEFINES]->(i)
        """
        self.conn.execute_write(query, {
            'interface_name': interface_name,
            'module_name': module_name,
            'description': interface_info.get('description', ''),
            'file_path': file_path
        })
    
    def _create_dependency_node(self, import_name: str, file_path: str):
        """Create Dependency node"""
        query = """
        MATCH (f:File {path: $file_path})
        MERGE (d:Dependency {name: $import_name})
        MERGE (f)-[:IMPORTS]->(d)
        """
        self.conn.execute_write(query, {
            'import_name': import_name,
            'file_path': file_path
        })
    
    def _create_inheritance(self, child_class: str, parent_class: str, module_name: str):
        """Create inheritance relationship"""
        query = """
        MATCH (child:Class {name: $child_class, module: $module_name})
        MERGE (parent:Class {name: $parent_class})
        MERGE (child)-[:INHERITS]->(parent)
        """
        self.conn.execute_write(query, {
            'child_class': child_class,
            'parent_class': parent_class,
            'module_name': module_name
        })
    
    def _create_method_relationship(self, class_name: str, method_name: str, module_name: str):
        """Create method relationship"""
        query = """
        MATCH (c:Class {name: $class_name, module: $module_name})
        MERGE (m:Method {name: $method_name, class: $class_name})
        MERGE (c)-[:HAS_METHOD]->(m)
        """
        self.conn.execute_write(query, {
            'class_name': class_name,
            'method_name': method_name,
            'module_name': module_name
        })
    
    def _create_function_call(self, caller: str, callee: str, module_name: str):
        """Create function call relationship"""
        query = """
        MATCH (caller:Function {name: $caller, module: $module_name})
        MERGE (callee:Function {name: $callee})
        MERGE (caller)-[:CALLS]->(callee)
        """
        self.conn.execute_write(query, {
            'caller': caller,
            'callee': callee,
            'module_name': module_name
        })
    
    def _get_module_name(self, file_path: str) -> str:
        """Extract module name from file path"""
        from pathlib import Path
        path = Path(file_path)
        # Use file name without extension as module name
        return path.stem
    
    def _log_statistics(self):
        """Log graph statistics"""
        stats = {
            'Repository': self.conn.get_node_count('Repository'),
            'File': self.conn.get_node_count('File'),
            'Module': self.conn.get_node_count('Module'),
            'Class': self.conn.get_node_count('Class'),
            'Function': self.conn.get_node_count('Function'),
            'Interface': self.conn.get_node_count('Interface'),
            'Dependency': self.conn.get_node_count('Dependency'),
        }
        
        logger.info("Graph Statistics:")
        for node_type, count in stats.items():
            logger.info(f"  {node_type}: {count}")
    
    def close(self):
        """Close Neo4j connection"""
        self.conn.close()
