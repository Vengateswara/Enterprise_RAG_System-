# app/memory/conversation_memory.py
from typing import Dict, List, Optional, Any
from collections import defaultdict
from datetime import datetime, timedelta
import json
import uuid

class ConversationMemory:
    """
    Manages conversation history and context for the RAG system.
    
    Features:
    - Session-based memory
    - Message history with timestamps
    - Context summarization
    - Memory reset and cleanup
    """
    
    def __init__(self, max_history: int = 10, max_age_hours: int = 24):
        self.sessions: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self.max_history = max_history
        self.max_age_hours = max_age_hours
        self.metadata: Dict[str, Dict[str, Any]] = {}
    
    def create_session(self, session_id: Optional[str] = None) -> str:
        """Create a new conversation session."""
        if not session_id:
            session_id = str(uuid.uuid4())
        
        if session_id not in self.sessions:
            self.sessions[session_id] = []
            self.metadata[session_id] = {
                "created_at": datetime.utcnow().isoformat(),
                "last_activity": datetime.utcnow().isoformat(),
                "message_count": 0
            }
        
        return session_id
    
    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Add a message to the conversation history."""
        if session_id not in self.sessions:
            self.create_session(session_id)
        
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
            "metadata": metadata or {}
        }
        
        self.sessions[session_id].append(message)
        
        # Update metadata
        self.metadata[session_id]["last_activity"] = datetime.utcnow().isoformat()
        self.metadata[session_id]["message_count"] += 1
        
        # Trim history if needed
        if len(self.sessions[session_id]) > self.max_history * 2:
            self.sessions[session_id] = self.sessions[session_id][-self.max_history * 2:]
    
    def get_history(
        self,
        session_id: str,
        limit: Optional[int] = None,
        include_metadata: bool = False
    ) -> List[Dict[str, Any]]:
        """Get conversation history for a session."""
        if session_id not in self.sessions:
            return []
        
        history = self.sessions[session_id]
        
        if limit:
            history = history[-limit:]
        
        if include_metadata:
            return history
        else:
            return [
                {"role": msg["role"], "content": msg["content"]}
                for msg in history
            ]
    
    def get_context(self, session_id: str) -> str:
        """
        Get a formatted context string from the conversation history.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Formatted context string
        """
        history = self.get_history(session_id, limit=self.max_history)
        
        if not history:
            return ""
        
        context_parts = []
        for msg in history:
            role = "User" if msg["role"] == "user" else "Assistant"
            context_parts.append(f"{role}: {msg['content']}")
        
        return "\n".join(context_parts)
    
    def clear_session(self, session_id: str) -> None:
        """Clear all messages in a session."""
        if session_id in self.sessions:
            self.sessions[session_id] = []
            self.metadata[session_id]["message_count"] = 0
            self.metadata[session_id]["last_activity"] = datetime.utcnow().isoformat()
    
    def delete_session(self, session_id: str) -> None:
        """Delete a session entirely."""
        if session_id in self.sessions:
            del self.sessions[session_id]
        if session_id in self.metadata:
            del self.metadata[session_id]
    
    def get_all_sessions(self) -> List[Dict[str, Any]]:
        """Get list of all active sessions with metadata."""
        sessions = []
        for session_id, metadata in self.metadata.items():
            sessions.append({
                "session_id": session_id,
                **metadata,
                "message_count": len(self.sessions.get(session_id, []))
            })
        return sessions
    
    def cleanup_old_sessions(self) -> int:
        """
        Clean up sessions older than max_age_hours.
        
        Returns:
            Number of sessions cleaned
        """
        now = datetime.utcnow()
        cutoff = now - timedelta(hours=self.max_age_hours)
        
        to_delete = []
        for session_id, metadata in self.metadata.items():
            last_activity = datetime.fromisoformat(metadata["last_activity"])
            if last_activity < cutoff:
                to_delete.append(session_id)
        
        for session_id in to_delete:
            self.delete_session(session_id)
        
        return len(to_delete)
    
    def export_session(self, session_id: str) -> Dict[str, Any]:
        """Export a session as a dictionary."""
        if session_id not in self.sessions:
            return {}
        
        return {
            "session_id": session_id,
            "metadata": self.metadata.get(session_id, {}),
            "messages": self.sessions[session_id]
        }
    
    def import_session(self, session_data: Dict[str, Any]) -> str:
        """Import a session from a dictionary."""
        session_id = session_data.get("session_id", str(uuid.uuid4()))
        
        self.sessions[session_id] = session_data.get("messages", [])
        self.metadata[session_id] = session_data.get("metadata", {})
        
        return session_id