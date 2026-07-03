# app/services/llm_service.py
from typing import Optional, Dict, Any
from app.core.config import settings
from app.core.logging import logger

class LLMService:
    """
    Service for interacting with various LLM providers.
    Uses real LLM if available, otherwise uses mock responses.
    """
    
    def __init__(
        self,
        provider: str = settings.LLM_PROVIDER,
        model_name: str = settings.LLM_MODEL,
        temperature: float = 0.1,
        max_tokens: int = 1000
    ):
        self.provider = provider
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.llm = None
        self.use_mock = False
        
        logger.info(f"Initializing LLM service with provider: {provider}, model: {model_name}")
        
        try:
            if provider == "openai" and settings.OPENAI_API_KEY:
                from langchain_openai import ChatOpenAI
                self.llm = ChatOpenAI(
                    model=model_name,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    api_key=settings.OPENAI_API_KEY
                )
                logger.info("✅ OpenAI LLM initialized")
            elif provider == "ollama":
                try:
                    from langchain_community.llms import Ollama
                    self.llm = Ollama(
                        model=model_name,
                        temperature=temperature
                    )
                    logger.info("✅ Ollama LLM initialized")
                except:
                    raise Exception("Ollama not available")
            else:
                raise Exception(f"Provider {provider} not configured")
        except Exception as e:
            logger.warning(f"⚠️ Could not initialize real LLM: {e}")
            logger.info("Using mock LLM service")
            self.use_mock = True
    
    def generate_response(
        self,
        query: str,
        context: str,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate a response using the LLM with context."""
        logger.info(f"Generating response for query: {query[:50]}...")
        
        if self.use_mock or self.llm is None:
            return self._generate_mock_response(query, context)
        
        try:
            from langchain.schema import SystemMessage, HumanMessage
            
            system_prompt = f"""You are a helpful assistant that answers questions based on provided context.

            IMPORTANT RULES:
            1. ONLY use the information from the context provided below
            2. If the context doesn't contain the answer, say "I cannot find this information in the available documents."
            3. Be concise and accurate
            4. If you reference specific information, mention which document it came from

            Context:
            {context}
            """
            
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"Question: {query}")
            ]
            
            response = self.llm.invoke(messages)
            
            return {
                "answer": response.content,
                "tokens_used": getattr(response, "usage_metadata", {}).get("total_tokens", 0),
                "model": self.model_name,
                "processing_time": 0
            }
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return self._generate_mock_response(query, context)
    
    def _generate_mock_response(self, query: str, context: str) -> Dict[str, Any]:
        """Generate a mock response when LLM is not available."""
        if context:
            # Extract key information from context
            sentences = context.split('.')[:3]
            context_summary = '. '.join(sentences) + '.'
            
            # Find relevant info
            response_parts = []
            for sentence in sentences:
                if query.lower() in sentence.lower():
                    response_parts.append(sentence.strip())
            
            if response_parts:
                answer = "📝 Based on the documents, here's what I found:\n\n" + "\n".join(response_parts)
            else:
                answer = f"📝 Based on the documents, here's the context related to your question:\n\n{context_summary}"
        else:
            answer = "📭 No relevant context found. Please upload documents first."
        
        return {
            "answer": answer,
            "tokens_used": 0,
            "model": f"{self.provider}/{self.model_name} (mock)",
            "processing_time": 0
        }