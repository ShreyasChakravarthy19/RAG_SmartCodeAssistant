"""
Cypher query generator using universal LLM client (supports local Ollama and cloud models)
"""
from typing import Dict, Any, List
from loguru import logger
from config import get_config
from utils.ollama_client import get_llm_client
from utils.neo4j_utils import Neo4jConnection


class CypherGenerator:
    """Generates Cypher queries from natural language using LLM"""
    
    def __init__(self, neo4j_conn: Neo4jConnection = None):
        self.config = get_config()
        self.llm = get_llm_client()
        
        # Use provided connection or create new one
        if neo4j_conn:
            self.neo4j_conn = neo4j_conn
        else:
            neo4j_config = self.config.neo4j_config
            self.neo4j_conn = Neo4jConnection(
                uri=neo4j_config['uri'],
                username=neo4j_config['username'],
                password=neo4j_config['password'],
                database=neo4j_config.get('database', 'neo4j')
            )
        
        logger.info(f"CypherGenerator initialized with LLM provider: {self.llm.provider}")
    
    def _get_available_repositories(self) -> List[str]:
        """Get list of repositories in the database"""
        try:
            with self.neo4j_conn.driver.session() as session:
                result = session.run("MATCH (r:Repository) RETURN r.name as name")
                return [record["name"] for record in result]
        except Exception as e:
            logger.warning(f"Failed to get repositories: {e}")
            return []
    
    def _create_cypher_prompt(self, question: str) -> str:
        """Create prompt for Cypher generation"""
        # Get available repositories
        repos = self._get_available_repositories()
        repo_list = ", ".join([f"'{r}'" for r in repos]) if repos else "None"
        
        prompt = """You are an expert in Neo4j graph databases and Cypher query language.

Graph Schema:
- Nodes: Repository, File, Module, Class, Function, Method, Dependency
- Relationships:
  * (Repository)-[:CONTAINS]->(File)
  * (File)-[:DEFINES]->(Module) 
  * (File)-[:IMPORTS]->(Dependency)
  * (Module)-[:CONTAINS]->(Class)
  * (Module)-[:CONTAINS]->(Function)
  * (Class)-[:HAS_METHOD]->(Method)
  * (Class)-[:INHERITS]->(Class)
  * (Function)-[:CALLS]->(Function)
  * (Method)-[:CALLS]->(Function|Method)

Node Properties:
- Repository: name, url
- File: path, language
- Module: name, file_path
- Class: name, description (may be NULL), module, file_path
- Function: name, description (may be NULL), parameters, module, file_path
- Method: name, description (may be NULL), parameters, class_name, file_path
- Dependency: name

Available Repositories: """ + repo_list + """

Common Query Patterns:

1. Find classes that inherit from parent:
   MATCH (child:Class)-[:INHERITS]->(parent:Class {name: 'ParentName'})
   RETURN child.name, child.description

2. Find interface implementations:
   MATCH (c:Class)-[:INHERITS]->(parent:Class)
   WHERE parent.name CONTAINS 'Interface'
   RETURN c.name, parent.name

3. Find function calls:
   MATCH (f1:Function)-[:CALLS]->(f2:Function)
   WHERE toLower(f1.name) CONTAINS 'keyword'
   RETURN f1.name, f2.name

4. Find dependencies of a class:
   MATCH (m:Module)-[:CONTAINS]->(c:Class {name: 'ClassName'})
   MATCH (f:File)-[:DEFINES]->(m)
   MATCH (f)-[:IMPORTS]->(d:Dependency)
   RETURN d.name

5. Find class methods:
   MATCH (c:Class {name: 'ClassName'})-[:HAS_METHOD]->(m:Method)
   RETURN m.name, m.description

6. Find inheritance hierarchy:
   MATCH path = (child:Class)-[:INHERITS*]->(ancestor:Class)
   WHERE child.name = 'ChildClassName'
   RETURN nodes(path)

User Question: """ + question + """

Generate a Cypher query to answer this question.
Rules:
1. Return ONLY the Cypher query, no explanations
2. Use EXACT repository names from the list above
3. Use appropriate relationships (INHERITS, CALLS, HAS_METHOD, IMPORTS)
4. For interface questions, use INHERITS relationship
5. For call questions, use CALLS relationship
6. For dependency questions, use IMPORTS relationship
7. LIMIT results to 20 unless user asks for more

Cypher Query:"""
        
        return prompt
    
    def generate_cypher(self, question: str) -> str:
        """
        Generate Cypher query from natural language question
        
        Args:
            question: User's natural language question
        
        Returns:
            Cypher query string
        """
        try:
            logger.info(f"Generating Cypher for question: {question}")
            
            # Create prompt
            prompt = self._create_cypher_prompt(question)
            
            # Generate query using universal LLM client
            cypher_query = self.llm.generate(prompt)
            
            # Clean up the query
            cypher_query = self._clean_query(cypher_query)
            
            logger.info(f"Generated Cypher: {cypher_query}")
            return cypher_query
        
        except Exception as e:
            logger.error(f"Failed to generate Cypher: {e}")
            # Return a safe default query
            return "MATCH (n) RETURN n LIMIT 10"
    
    def _clean_query(self, query: str) -> str:
        """Clean and validate Cypher query"""
        # Remove markdown code blocks
        query = query.strip()
        if query.startswith('```'):
            lines = query.split('\n')
            query = '\n'.join(lines[1:-1])
        
        # Remove "cypher" or "CYPHER" prefix
        if query.lower().startswith('cypher'):
            query = query[6:].strip()
        
        return query.strip()
    
    def validate_cypher(self, query: str) -> bool:
        """
        Basic validation of Cypher query
        
        Args:
            query: Cypher query string
        
        Returns:
            True if query appears valid
        """
        query_upper = query.upper()
        
        # Check for basic Cypher keywords
        has_match = 'MATCH' in query_upper
        has_return = 'RETURN' in query_upper
        
        # Check for dangerous operations
        has_delete = 'DELETE' in query_upper
        has_remove = 'REMOVE' in query_upper
        has_set = 'SET' in query_upper and 'CREATE' not in query_upper
        
        # Query should have MATCH and RETURN, but not destructive operations
        is_valid = has_match and has_return and not (has_delete or has_remove)
        
        if not is_valid:
            logger.warning(f"Query validation failed: {query}")
        
        return is_valid
