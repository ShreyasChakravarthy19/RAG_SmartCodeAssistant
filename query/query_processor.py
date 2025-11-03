"""
Query processor - orchestrates the query pipeline
"""
from typing import Dict, List, Any
from loguru import logger
from utils.neo4j_utils import Neo4jConnection
from query.cypher_generator import CypherGenerator
from query.answer_generator import AnswerGenerator
from config import get_config


class QueryProcessor:
    """Orchestrates the query processing pipeline"""
    
    def __init__(self):
        """Initialize query processor"""
        config = get_config()
        neo4j_config = config.neo4j_config
        
        # Initialize Neo4j connection
        self.neo4j_conn = Neo4jConnection(
            uri=neo4j_config['uri'],
            username=neo4j_config['username'],
            password=neo4j_config['password'],
            database=neo4j_config.get('database', 'neo4j')
        )
        
        # Initialize components (pass neo4j connection to share it)
        self.cypher_generator = CypherGenerator(neo4j_conn=self.neo4j_conn)
        self.answer_generator = AnswerGenerator()
        
        logger.info("QueryProcessor initialized")
    
    def process_query(self, question: str) -> Dict[str, Any]:
        """
        Process user query through the full pipeline
        
        Args:
            question: User's natural language question
        
        Returns:
            Dictionary containing answer and metadata
        """
        logger.info("=" * 80)
        logger.info(f"Processing query: {question}")
        logger.info("=" * 80)
        
        try:
            # Step 1: Generate Cypher query
            logger.info("\n[STEP 1] Translating question to Cypher query...")
            cypher_query = self.cypher_generator.generate_cypher(question)
            
            # Validate query
            if not self.cypher_generator.validate_cypher(cypher_query):
                logger.warning("Generated query failed validation, using safe fallback")
                return self._fallback_response(question)
            
            # Step 2: Execute Cypher query
            logger.info("\n[STEP 2] Executing Cypher query against Neo4j...")
            logger.info(f"Cypher: {cypher_query}")
            query_results = self.neo4j_conn.execute_query(cypher_query)
            logger.info(f"Retrieved {len(query_results)} results")
            
            # Step 3: Generate natural language answer
            logger.info("\n[STEP 3] Generating natural language answer...")
            answer = self.answer_generator.generate_answer(question, query_results)
            
            # Format response with metadata
            response = self.answer_generator.format_answer_with_metadata(
                answer=answer,
                question=question,
                cypher_query=cypher_query,
                result_count=len(query_results)
            )
            
            logger.info("\n" + "=" * 80)
            logger.success("Query processing complete!")
            logger.info("=" * 80)
            
            return response
        
        except Exception as e:
            logger.error(f"Query processing failed: {e}")
            return {
                'question': question,
                'answer': f"I encountered an error while processing your question: {str(e)}",
                'metadata': {
                    'error': str(e)
                }
            }
    
    def _fallback_response(self, question: str) -> Dict[str, Any]:
        """Generate fallback response when query generation fails"""
        return {
            'question': question,
            'answer': "I had trouble understanding your question. Could you please rephrase it or ask about specific code entities like classes, functions, or files?",
            'metadata': {
                'fallback': True
            }
        }
    
    def get_graph_statistics(self) -> Dict[str, int]:
        """
        Get statistics about the knowledge graph
        
        Returns:
            Dictionary of node counts by type
        """
        node_types = ['Repository', 'File', 'Module', 'Class', 'Function', 
                     'Interface', 'Method', 'Dependency']
        
        stats = {}
        for node_type in node_types:
            stats[node_type] = self.neo4j_conn.get_node_count(node_type)
        
        return stats
    
    def list_repositories(self) -> List[str]:
        """
        List all repositories in the graph
        
        Returns:
            List of repository names
        """
        query = "MATCH (r:Repository) RETURN r.name as name ORDER BY r.name"
        results = self.neo4j_conn.execute_query(query)
        return [r['name'] for r in results]
    
    def search_entities(self, entity_name: str, entity_type: str = None) -> List[Dict]:
        """
        Search for entities by name
        
        Args:
            entity_name: Name to search for
            entity_type: Optional entity type (Class, Function, etc.)
        
        Returns:
            List of matching entities
        """
        if entity_type:
            query = f"""
            MATCH (n:{entity_type})
            WHERE toLower(n.name) CONTAINS toLower($name)
            RETURN n.name as name, n.description as description, 
                   n.file_path as file_path, labels(n) as type
            LIMIT 20
            """
        else:
            query = """
            MATCH (n)
            WHERE toLower(n.name) CONTAINS toLower($name)
            RETURN n.name as name, n.description as description, 
                   n.file_path as file_path, labels(n) as type
            LIMIT 20
            """
        
        results = self.neo4j_conn.execute_query(query, {'name': entity_name})
        return results
    
    def close(self):
        """Close connections"""
        self.neo4j_conn.close()
