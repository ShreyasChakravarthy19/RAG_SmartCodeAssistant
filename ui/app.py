"""
Streamlit Web UI for Smart Code Assistant
"""
import streamlit as st
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from query.query_processor import QueryProcessor
from config import get_config
from loguru import logger


# Page configuration
st.set_page_config(
    page_title="Smart Code Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        color: #1f77b4;
        margin-bottom: 2rem;
    }
    .stTextInput > div > div > input {
        font-size: 1.1rem;
    }
    .answer-box {
        background-color: #f0f2f6;
        padding: 1.5rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .metadata-box {
        background-color: #e8f4f8;
        padding: 1rem;
        border-radius: 0.5rem;
        font-size: 0.9rem;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def initialize_query_processor():
    """Initialize query processor (cached)"""
    try:
        config = get_config()
        processor = QueryProcessor()
        return processor
    except Exception as e:
        st.error(f"Failed to initialize query processor: {e}")
        return None


def main():
    """Main application"""
    
    # Header
    st.markdown('<h1 class="main-header">🤖 Smart Code Assistant</h1>', unsafe_allow_html=True)
    st.markdown(
        "**A scalable RAG system using Spark, Neo4j, and Code Llama** to deliver "
        "accurate, context-rich answers from your codebase in real time."
    )
    
    # Initialize processor
    processor = initialize_query_processor()
    
    if processor is None:
        st.error("⚠️ Failed to connect to the system. Please check if Neo4j is running and Ollama is available.")
        st.info("**Troubleshooting:**\n- Start Neo4j: `docker-compose up -d`\n- Check Ollama: `ollama serve`")
        return
    
    # Sidebar
    with st.sidebar:
        st.header("📊 Graph Statistics")
        
        # Add refresh button
        if st.button("🔄 Refresh Stats", use_container_width=True):
            st.cache_data.clear()
            st.rerun()
        
        try:
            stats = processor.get_graph_statistics()
            
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Repositories", stats.get('Repository', 0))
                st.metric("Files", stats.get('File', 0))
                st.metric("Modules", stats.get('Module', 0))
                st.metric("Classes", stats.get('Class', 0))
            
            with col2:
                st.metric("Functions", stats.get('Function', 0))
                st.metric("Interfaces", stats.get('Interface', 0))
                st.metric("Methods", stats.get('Method', 0))
                st.metric("Dependencies", stats.get('Dependency', 0))
            
            # List repositories
            st.divider()
            st.subheader("📚 Repositories")
            repos = processor.list_repositories()
            if repos:
                for repo in repos:
                    st.write(f"• {repo}")
            else:
                st.info("No repositories ingested yet")
                st.code("python -m ingestion.main --repo-url <URL>")
        
        except Exception as e:
            st.error(f"Error loading statistics: {e}")
        
        st.divider()
        st.subheader("ℹ️ About")
        st.markdown("""
        This system uses:
        - **Neo4j** for graph storage
        - **Ollama/Code Llama** for LLM
        - **LangChain** for orchestration
        - **Apache Spark** for processing
        """)
    
    # Main content
    st.header("💬 Ask Questions About Your Codebase")
    
    # Example queries
    with st.expander("📝 Example Questions"):
        st.markdown("""
        - How does the authentication flow work?
        - Which classes implement the UserRepository interface?
        - Show me all functions that call the database connection method
        - What are the dependencies of the PaymentService class?
        - List all classes in the user module
        - What functions are defined in the utils package?
        - Show the inheritance hierarchy of the BaseModel class
        """)
    
    # Check for quick question
    if 'quick_question' in st.session_state and st.session_state.quick_question:
        default_question = st.session_state.quick_question
        st.session_state.quick_question = None  # Clear it
    else:
        default_question = ""
    
    # Query input
    question = st.text_input(
        "Enter your question:",
        value=default_question,
        placeholder="e.g., How does the authentication system work?",
        key="question_input"
    )
    
    # Search button
    col1, col2, col3 = st.columns([1, 1, 4])
    with col1:
        search_clicked = st.button("🔍 Search", type="primary", use_container_width=True)
    with col2:
        clear_clicked = st.button("🗑️ Clear", use_container_width=True)
    
    if clear_clicked:
        st.rerun()
    
    # Process query
    if search_clicked and question:
        with st.spinner("🤔 Analyzing your question and searching the knowledge graph..."):
            try:
                # Process query
                response = processor.process_query(question)
                
                # Display answer
                st.markdown("### 💡 Answer")
                st.markdown(f'<div class="answer-box">{response["answer"]}</div>', 
                          unsafe_allow_html=True)
                
                # Display metadata
                with st.expander("🔍 Query Details"):
                    metadata = response.get('metadata', {})
                    
                    if 'cypher_query' in metadata:
                        st.markdown("**Generated Cypher Query:**")
                        st.code(metadata['cypher_query'], language='cypher')
                    
                    if 'result_count' in metadata:
                        st.info(f"📊 Retrieved {metadata['result_count']} results from the graph")
                    
                    if 'model' in metadata:
                        st.caption(f"🤖 Model: {metadata['model']}")
            
            except Exception as e:
                st.error(f"❌ Error processing query: {e}")
                logger.error(f"Query error: {e}")
    
    elif search_clicked and not question:
        st.warning("⚠️ Please enter a question")
    
    # Quick actions
    st.divider()
    st.subheader("⚡ Quick Actions")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📋 List All Classes", use_container_width=True):
            st.session_state.quick_question = "List all classes in the codebase"
            st.rerun()
    
    with col2:
        if st.button("🔗 Show Dependencies", use_container_width=True):
            st.session_state.quick_question = "What are the main dependencies in the codebase?"
            st.rerun()
    
    with col3:
        if st.button("📁 List Files", use_container_width=True):
            st.session_state.quick_question = "List all files in the repository"
            st.rerun()
    
    # Entity search
    st.divider()
    st.subheader("🔎 Entity Search")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        search_term = st.text_input("Search for entities:", placeholder="e.g., UserService")
    with col2:
        entity_type = st.selectbox("Type:", ["All", "Class", "Function", "Module", "File"])
    
    if st.button("Search Entities", use_container_width=True) and search_term:
        with st.spinner("Searching..."):
            try:
                search_type = None if entity_type == "All" else entity_type
                results = processor.search_entities(search_term, search_type)
                
                if results:
                    st.success(f"Found {len(results)} matching entities")
                    for result in results:
                        with st.container():
                            st.markdown(f"**{result.get('name', 'Unknown')}** "
                                      f"*({', '.join(result.get('type', []))})*")
                            if result.get('description'):
                                st.caption(result['description'])
                            if result.get('file_path'):
                                st.caption(f"📄 {result['file_path']}")
                            st.divider()
                else:
                    st.info("No matching entities found")
            except Exception as e:
                st.error(f"Search failed: {e}")


if __name__ == "__main__":
    main()
