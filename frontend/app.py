import streamlit as st
import requests
import json
import time
from datetime import datetime
import uuid

# Page configuration
st.set_page_config(
    page_title="Enterprise RAG System",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS - No Icons
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    
    .user-message {
        background-color: #1f77b4 !important;
        color: #ffffff !important;
        padding: 0.75rem 1rem !important;
        border-radius: 1rem 0.2rem 1rem 1rem !important;
        margin: 0.5rem 0 0.5rem auto !important;
        max-width: 70% !important;
        text-align: left !important;
        float: right !important;
        clear: both !important;
    }
    .user-message .stMarkdown { color: #ffffff !important; }
    .user-message .stMarkdown p { color: #ffffff !important; }
    
    .bot-message {
        background-color: #f0f0f0 !important;
        color: #1a1a1a !important;
        padding: 0.75rem 1rem !important;
        border-radius: 0.2rem 1rem 1rem 1rem !important;
        margin: 0.5rem auto 0.5rem 0 !important;
        max-width: 70% !important;
        text-align: left !important;
        float: left !important;
        clear: both !important;
        border-left: 4px solid #1f77b4 !important;
    }
    .bot-message .stMarkdown { color: #1a1a1a !important; }
    .bot-message .stMarkdown p { color: #1a1a1a !important; }
    
    .source-card {
        background-color: #ffffff !important;
        padding: 0.75rem !important;
        border-radius: 0.5rem !important;
        margin: 0.5rem 0 !important;
        border-left: 4px solid #ff7f0e !important;
        border: 1px solid #e0e0e0 !important;
        color: #1a1a1a !important;
    }
    .source-card strong {
        color: #1f77b4 !important;
        font-size: 1rem !important;
    }
    .source-card .source-preview {
        color: #333333 !important;
        font-size: 0.9rem !important;
        margin-top: 0.25rem !important;
        display: block !important;
    }
    .source-card .source-relevance {
        color: #666666 !important;
        font-size: 0.8rem !important;
    }
    
    /* Hide chat avatars - removes bot icon */
    .stChatMessage .stAvatar { display: none !important; }
    .stChatMessage .stMarkdown img { display: none !important; }
    .stChatMessage .stMarkdown svg { display: none !important; }
    .stChatMessage [data-testid="stChatMessageAvatar"] { display: none !important; }
    .stChatMessage .stChatMessageAvatar { display: none !important; }
    .stChatMessage .stChatMessageAvatarContainer { display: none !important; }
    .stChatMessage [data-testid="stChatMessageAvatarContainer"] { display: none !important; }
    .stChatMessage .stChatMessageAvatar { display: none !important; }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Thinking text */
    @keyframes dots {
        0% { content: ''; }
        25% { content: '.'; }
        50% { content: '..'; }
        75% { content: '...'; }
    }
    .thinking-text {
        color: #666666;
        font-size: 0.9rem;
        font-style: italic;
    }
    .thinking-dots::after {
        content: '...';
        animation: dots 1.5s steps(4, end) infinite;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'session_id' not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if 'documents' not in st.session_state:
    st.session_state.documents = []
if 'uploaded_files' not in st.session_state:
    st.session_state.uploaded_files = []

# API Configuration
API_BASE_URL = "http://localhost:8000"
API_URL = f"{API_BASE_URL}/api/v1"

def get_api_url(endpoint: str) -> str:
    return f"{API_URL}{endpoint}"

def check_backend():
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=2)
        if response.status_code == 200:
            return True, response.json()
        return False, None
    except:
        return False, None

# Sidebar
with st.sidebar:
    st.title("RAG System")
    
    st.markdown("---")
    page = st.radio(
        "Navigation",
        ["Chat", "Upload", "Knowledge Base", "Analytics", "Settings"],
        index=0
    )
    
    st.markdown("---")
    
    st.subheader("System Status")
    is_healthy, health_data = check_backend()
    if is_healthy:
        st.success("Online")
        if health_data and "config" in health_data:
            st.caption(f"LLM: {health_data['config'].get('llm_provider', 'N/A')}")
            st.caption(f"Embedding: {health_data['config'].get('embedding_model', 'N/A')[:20]}...")
    else:
        st.error("Offline")
        st.caption("Make sure backend is running: python run.py")
    
    st.markdown("---")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("New Chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.session_id = str(uuid.uuid4())
            st.success("New conversation started!")
            st.rerun()
    with col2:
        if st.button("Clear", use_container_width=True):
            st.session_state.messages = []
            st.success("History cleared!")
            st.rerun()
    
    if st.session_state.documents:
        st.markdown("---")
        st.caption(f"Documents: {len(st.session_state.documents)}")

# Main content
if page == "Chat":
    st.markdown('<h1 class="main-header">Document Q&A Chat</h1>', unsafe_allow_html=True)
    
    if not st.session_state.messages:
        st.info("Welcome! Upload documents and start asking questions about them.")
    
    # Display chat messages - NO ICONS
    for message in st.session_state.messages:
        if message["role"] == "user":
            st.markdown(f'<div class="user-message">{message["content"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="bot-message">{message["content"]}</div>', unsafe_allow_html=True)
            
            if "sources" in message and message["sources"]:
                with st.expander("View Sources", expanded=False):
                    for i, source in enumerate(message["sources"], 1):
                        st.markdown(f"""
                        <div class="source-card">
                            <strong>{i}. {source.get('document_name', 'Unknown')}</strong><br>
                            <span class="source-relevance">Relevance: {source.get('relevance_score', 0):.2f} | 
                            Confidence: {source.get('confidence_score', 0):.2f}</span><br>
                            <span class="source-preview">{source.get('content_preview', '')[:300]}...</span>
                        </div>
                        """, unsafe_allow_html=True)
    
    # Chat input
    if prompt := st.chat_input("Ask a question about your documents..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.markdown(f'<div class="user-message">{prompt}</div>', unsafe_allow_html=True)
        
        # NO ICON in response container
        with st.container():
            thinking_placeholder = st.empty()
            
            thinking_placeholder.markdown("""
            <div style="padding: 0.5rem 0;">
                <span class="thinking-text">Thinking<span class="thinking-dots"></span></span>
            </div>
            """, unsafe_allow_html=True)
            
            try:
                request_data = {
                    "question": prompt,
                    "session_id": st.session_state.session_id,
                    "include_sources": True
                }
                
                response = requests.post(
                    get_api_url("/query"),
                    json=request_data,
                    timeout=30
                )
                
                thinking_placeholder.empty()
                
                if response.status_code == 200:
                    data = response.json()
                    
                    answer = data.get("answer", "No answer received")
                    st.markdown(f'<div class="bot-message">{answer}</div>', unsafe_allow_html=True)
                    
                    if "confidence_score" in data:
                        st.caption(f"Confidence: {data['confidence_score']:.2%}")
                    
                    if data.get("sources"):
                        with st.expander("Source References", expanded=True):
                            for i, source in enumerate(data["sources"], 1):
                                st.markdown(f"""
                                <div class="source-card">
                                    <strong>{i}. {source.get('document_name', 'Unknown')}</strong><br>
                                    <span class="source-relevance">Relevance: {source.get('relevance_score', 0):.2f} | 
                                    Confidence: {source.get('confidence_score', 0):.2f}</span><br>
                                    <span class="source-preview">{source.get('content_preview', '')[:400]}...</span>
                                </div>
                                """, unsafe_allow_html=True)
                    
                    assistant_message = {
                        "role": "assistant",
                        "content": answer,
                        "sources": data.get("sources", [])
                    }
                    st.session_state.messages.append(assistant_message)
                else:
                    st.error(f"Error: {response.text}")
                    
            except requests.exceptions.ConnectionError:
                thinking_placeholder.empty()
                st.error("Cannot connect to backend. Please make sure it's running.")
                st.info("Run: python run.py")
            except Exception as e:
                thinking_placeholder.empty()
                st.error(f"Error: {str(e)}")

# ============================================================
# OTHER PAGES
# ============================================================

elif page == "Upload":
    st.markdown('<h1 class="main-header">Upload Documents</h1>', unsafe_allow_html=True)
    
    st.info("Upload business documents for processing. Supported formats: PDF, DOCX, TXT, CSV, MD, PPTX, XLSX")
    
    uploaded_files = st.file_uploader(
        "Choose documents to upload",
        type=['pdf', 'docx', 'txt', 'csv', 'md', 'pptx', 'xlsx'],
        accept_multiple_files=True
    )
    
    if uploaded_files:
        st.subheader(f"{len(uploaded_files)} files selected")
        
        for file in uploaded_files:
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                st.write(f"**{file.name}**")
            with col2:
                st.write(f"Size: {file.size/1024:.1f} KB")
            with col3:
                if st.button(f"Upload", key=f"upload_{file.name}"):
                    with st.spinner(f"Processing {file.name}..."):
                        try:
                            files = {'file': (file.name, file.getvalue(), file.type)}
                            response = requests.post(
                                get_api_url("/upload"),
                                files=files,
                                timeout=30
                            )
                            
                            if response.status_code == 200:
                                result = response.json()
                                st.success(f"{file.name} uploaded successfully!")
                                st.info(f"Document ID: {result.get('document_id', 'N/A')[:8]}")
                                
                                if result not in st.session_state.uploaded_files:
                                    st.session_state.uploaded_files.append(file.name)
                            else:
                                st.error(f"Error: {response.text}")
                        except Exception as e:
                            st.error(f"Error: {str(e)}")
        
        if st.button("Upload All", type="primary", use_container_width=True):
            for file in uploaded_files:
                with st.spinner(f"Processing {file.name}..."):
                    try:
                        files = {'file': (file.name, file.getvalue(), file.type)}
                        response = requests.post(
                            get_api_url("/upload"),
                            files=files,
                            timeout=30
                        )
                        if response.status_code == 200:
                            st.success(f"{file.name} uploaded")
                            st.session_state.uploaded_files.append(file.name)
                        else:
                            st.error(f"Error uploading {file.name}")
                    except Exception as e:
                        st.error(f"Error: {str(e)}")
    
    if st.session_state.uploaded_files:
        st.markdown("---")
        st.subheader("Recently Uploaded")
        for file_name in st.session_state.uploaded_files[-5:]:
            st.markdown(f"<div class='uploaded-file'>{file_name}</div>", unsafe_allow_html=True)

elif page == "Knowledge Base":
    st.markdown('<h1 class="main-header">Knowledge Base</h1>', unsafe_allow_html=True)
    
    col1, col2 = st.columns([4, 1])
    with col2:
        if st.button("Refresh", use_container_width=True):
            try:
                response = requests.get(get_api_url("/documents"), timeout=5)
                if response.status_code == 200:
                    st.session_state.documents = response.json()
                    st.success(f"Found {len(st.session_state.documents)} documents")
                    st.rerun()
                else:
                    st.error("Failed to fetch documents")
            except Exception as e:
                st.error(f"Error: {str(e)}")
    
    if st.session_state.documents:
        for doc in st.session_state.documents:
            with st.container():
                col1, col2, col3, col4 = st.columns([3, 2, 1, 1])
                with col1:
                    st.write(f"**{doc.get('filename', 'Unknown')}**")
                with col2:
                    st.write(f"Size: {doc.get('size', 0):,} bytes")
                with col3:
                    status = doc.get('status', 'unknown')
                    if status == 'uploaded':
                        st.success("Uploaded")
                    elif status == 'processed':
                        st.info("Processed")
                    else:
                        st.warning("Pending")
                with col4:
                    if st.button("Delete", key=f"delete_{doc.get('id', '')}"):
                        try:
                            response = requests.delete(get_api_url(f"/documents/{doc['id']}"))
                            if response.status_code == 200:
                                st.success(f"Deleted {doc.get('filename')}")
                                response = requests.get(get_api_url("/documents"))
                                if response.status_code == 200:
                                    st.session_state.documents = response.json()
                                st.rerun()
                            else:
                                st.error("Failed to delete document")
                        except Exception as e:
                            st.error(f"Error: {str(e)}")
                st.markdown("---")
    else:
        st.info("No documents found. Upload some documents to get started!")
        
        with st.expander("How to upload documents"):
            st.markdown("""
            1. Go to the Upload page
            2. Click 'Browse files' and select your documents
            3. Click 'Upload' to process each document
            4. Return here to see your uploaded documents
            """)

elif page == "Analytics":
    st.markdown('<h1 class="main-header">Analytics Dashboard</h1>', unsafe_allow_html=True)
    
    is_healthy, health_data = check_backend()
    if is_healthy:
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Documents", len(st.session_state.documents))
        with col2:
            st.metric("Messages", len(st.session_state.messages))
        with col3:
            st.metric("Status", "Online")
        with col4:
            st.metric("Session", st.session_state.session_id[:8])
        
        st.subheader("System Configuration")
        if health_data and "config" in health_data:
            config = health_data["config"]
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**LLM Provider:** {config.get('llm_provider', 'N/A')}")
                st.markdown(f"**LLM Model:** {config.get('llm_model', 'N/A')}")
            with col2:
                st.markdown(f"**Embedding Model:** {config.get('embedding_model', 'N/A')[:30]}...")
        
        st.subheader("Session Information")
        st.json({
            "session_id": st.session_state.session_id,
            "message_count": len(st.session_state.messages),
            "document_count": len(st.session_state.documents),
            "timestamp": datetime.now().isoformat()
        })
    else:
        st.warning("Analytics data unavailable - backend not running")

elif page == "Settings":
    st.markdown('<h1 class="main-header">Settings</h1>', unsafe_allow_html=True)
    
    st.subheader("API Configuration")
    st.info(f"Current API URL: `{API_BASE_URL}`")
    
    st.subheader("Chat Settings")
    col1, col2 = st.columns(2)
    with col1:
        top_k = st.number_input("Top-K Retrieval", min_value=1, max_value=20, value=4)
    with col2:
        confidence_threshold = st.slider("Confidence Threshold", 0.0, 1.0, 0.7, 0.05)
    
    st.subheader("Document Settings")
    col1, col2 = st.columns(2)
    with col1:
        chunk_size = st.number_input("Chunk Size", min_value=100, max_value=2000, value=500)
    with col2:
        chunk_overlap = st.number_input("Chunk Overlap", min_value=0, max_value=500, value=50)
    
    st.subheader("Session Information")
    st.write(f"**Session ID:** `{st.session_state.session_id}`")
    st.write(f"**Messages:** {len(st.session_state.messages)}")
    st.write(f"**Documents:** {len(st.session_state.documents)}")
    
    if st.button("Clear All Data", type="secondary"):
        st.session_state.messages = []
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.documents = []
        st.session_state.uploaded_files = []
        st.success("All data cleared!")
        st.rerun()
    
    st.markdown("---")
    st.caption("Enterprise RAG System v1.0.0")
    st.caption("Built with FastAPI, Streamlit, and LangChain")