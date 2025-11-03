"""
Answer generator using universal LLM client (supports local Ollama and cloud models)
"""
from typing import Dict, List, Any
from loguru import logger
from config import get_config
from utils.ollama_client import get_llm_client
import json


class AnswerGenerator:
    """Generates natural language answers from graph query results"""
    
    def __init__(self):
        self.config = get_config()
        self.llm = get_llm_client()
        
        logger.info(f"AnswerGenerator initialized with LLM provider: {self.llm.provider}")
    
    def _create_answer_prompt(self, question: str, context: str) -> str:
        """Create prompt for answer generation"""
        return f"""You are an expert code documentation assistant. Answer the user's question based on the retrieved information from the code knowledge graph.

User Question: {question}

Retrieved Context from Knowledge Graph:
{context}

Instructions:
1. Provide a clear, concise answer to the user's question
2. Reference specific code entities (classes, functions, files) when relevant
3. Explain relationships and code flow if applicable
4. Include code snippets if helpful (use proper formatting)
5. If the context is insufficient, say so clearly
6. Keep technical jargon appropriate for developers

Answer:"""
    
    def generate_answer(self, question: str, query_results: List[Dict]) -> str:
        """
        Generate natural language answer from query results
        
        Args:
            question: User's original question
            query_results: Results from Neo4j query
        
        Returns:
            Natural language answer
        """
        try:
            logger.info("Generating answer from query results")
            
            # Format context from query results
            context = self._format_context(query_results)
            
            if not context.strip():
                return "I couldn't find any relevant information in the codebase to answer your question. Please try rephrasing or ask about different aspects of the code."
            
            # Create prompt
            prompt = self._create_answer_prompt(question, context)
            
            # Generate answer using universal LLM client
            answer = self.llm.generate(prompt)
            
            logger.success("Answer generated successfully")
            return answer.strip()
        
        except Exception as e:
            logger.error(f"Failed to generate answer: {e}")
            return f"I encountered an error while generating the answer: {str(e)}"
    
    def _format_context(self, query_results: List[Dict]) -> str:
        """
        Format query results into readable context
        
        Args:
            query_results: List of result dictionaries from Neo4j
        
        Returns:
            Formatted context string
        """
        if not query_results:
            return ""
        
        context_parts = []
        
        for i, result in enumerate(query_results, 1):
            # Format each result
            result_text = self._format_result(result, i)
            if result_text:
                context_parts.append(result_text)
        
        return "\n\n".join(context_parts)
    
    def _format_result(self, result: Dict, index: int) -> str:
        """Format a single result"""
        parts = [f"Result {index}:"]
        
        for key, value in result.items():
            # Handle different types of values
            if isinstance(value, dict):
                # Node or relationship
                formatted = self._format_node(value)
                parts.append(f"  {key}: {formatted}")
            elif isinstance(value, list):
                # List of items
                if value:
                    parts.append(f"  {key}: {', '.join(str(v) for v in value)}")
            else:
                # Simple value
                parts.append(f"  {key}: {value}")
        
        return "\n".join(parts)
    
    def _format_node(self, node_data: Dict) -> str:
        """Format a node or relationship"""
        if not node_data:
            return "None"
        
        # Extract relevant properties
        parts = []
        
        # Common properties
        if 'name' in node_data:
            parts.append(f"name='{node_data['name']}'")
        if 'description' in node_data:
            parts.append(f"description='{node_data['description']}'")
        if 'file_path' in node_data:
            parts.append(f"file='{node_data['file_path']}'")
        if 'parameters' in node_data:
            params = node_data['parameters']
            if params:
                parts.append(f"parameters={params}")
        
        return "{" + ", ".join(parts) + "}" if parts else str(node_data)
    
    def format_answer_with_metadata(
        self,
        answer: str,
        question: str,
        cypher_query: str,
        result_count: int
    ) -> Dict[str, Any]:
        """
        Format answer with metadata
        
        Args:
            answer: Generated answer
            question: Original question
            cypher_query: Executed Cypher query
            result_count: Number of results returned
        
        Returns:
            Dictionary with answer and metadata
        """
        return {
            'question': question,
            'answer': answer,
            'metadata': {
                'cypher_query': cypher_query,
                'result_count': result_count,
                'model': self.config.get('ollama.model', 'codellama:13b')
            }
        }
