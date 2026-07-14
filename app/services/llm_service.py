# app/services/llm_service.py
from typing import Optional, Dict, Any
import time
from app.core.config import settings
from app.core.logging import logger

class LLMService:
    """
    Service for interacting with LLM providers.
    Supports OpenAI, Google Gemini, Ollama, and mock fallback.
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
        self.client = None
        self.use_mock = False
        self.use_direct_google = False
        
        logger.info(f"Initializing LLM service with provider: {provider}, model: {model_name}")
        
        try:
            if provider == "openai":
                try:
                    from langchain_openai import ChatOpenAI
                    if settings.OPENAI_API_KEY:
                        self.llm = ChatOpenAI(
                            model=model_name,
                            temperature=temperature,
                            max_tokens=max_tokens,
                            api_key=settings.OPENAI_API_KEY
                        )
                        logger.info("✅ OpenAI LLM initialized")
                        return
                except Exception as e:
                    logger.warning(f"⚠️ OpenAI failed: {e}")
            
            elif provider == "google":
                try:
                    import google.generativeai as genai
                    genai.configure(api_key=settings.GOOGLE_API_KEY)
                    
                    # Try to find working model
                    model_names_to_try = [
                        "gemini-2.0-flash-exp",
                        "gemini-1.5-flash",
                        "gemini-1.5-pro",
                        "gemini-pro",
                    ]
                    
                    model_name_corrected = None
                    for try_name in model_names_to_try:
                        try:
                            test_model = genai.GenerativeModel(try_name)
                            test_model.generate_content("Hello")
                            model_name_corrected = try_name
                            self.client = test_model
                            break
                        except Exception:
                            continue
                    
                    if model_name_corrected is None:
                        available_models = [m.name for m in genai.list_models()]
                        for name in available_models:
                            if "gemini" in name.lower():
                                try:
                                    self.client = genai.GenerativeModel(name)
                                    self.client.generate_content("Hello")
                                    model_name_corrected = name
                                    break
                                except:
                                    continue
                    
                    if self.client is not None:
                        self.use_direct_google = True
                        self.model_name = model_name_corrected
                        logger.info(f"✅ Google Gemini initialized ({model_name_corrected})")
                        return
                    else:
                        raise Exception("No Google Gemini models available")
                        
                except Exception as e:
                    logger.warning(f"⚠️ Direct Google failed: {e}")
                
                try:
                    from langchain_google_genai import ChatGoogleGenerativeAI
                    if settings.GOOGLE_API_KEY:
                        self.llm = ChatGoogleGenerativeAI(
                            model="gemini-1.5-flash",
                            temperature=temperature,
                            max_tokens=max_tokens,
                            google_api_key=settings.GOOGLE_API_KEY
                        )
                        self.llm.invoke("Hello")
                        logger.info(f"✅ Google Gemini initialized (LangChain)")
                        return
                except Exception as e:
                    logger.warning(f"⚠️ LangChain Google failed: {e}")
            
            elif provider == "ollama":
                try:
                    from langchain_community.llms import Ollama
                    self.llm = Ollama(
                        model=model_name,
                        temperature=temperature,
                        base_url="http://localhost:11434"
                    )
                    self.llm.invoke("Hello")
                    logger.info(f"✅ Ollama LLM initialized ({model_name})")
                    return
                except Exception as e:
                    logger.warning(f"⚠️ Ollama failed: {e}")
            
            raise Exception(f"No LLM provider available for: {provider}")
            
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
        
        # ============================================================
        # FIX: Check if query is a greeting or irrelevant
        # ============================================================
        greeting_words = ["hi", "hello", "hey", "how are you", "good morning", "good evening", "good afternoon", "greetings"]
        is_greeting = any(word in query.lower() for word in greeting_words)
        
        # Also check if context is very short or empty
        is_context_empty = not context or len(context.strip()) < 10
        
        if is_greeting or is_context_empty:
            return {
                "answer": "I couldn't find this information in the documents.",
                "tokens_used": 0,
                "model": self.model_name,
                "processing_time": 0
            }
        
        if self.use_mock:
            return self._generate_mock_response(query, context)
        
        # Try Direct Google API
        if self.use_direct_google:
            return self._generate_google_response(query, context)
        
        # Try LangChain LLM
        if self.llm is not None:
            try:
                from langchain.schema import SystemMessage, HumanMessage
                
                # ============================================================
                # FIXED: Strict system prompt to force document-only responses
                # ============================================================
                system_prompt = f"""You are a document retrieval assistant. Your ONLY purpose is to answer questions based on the provided document context.

STRICT RULES:
1. You MUST ONLY use information from the context provided below
2. If the context doesn't contain the answer, respond with: "I couldn't find this information in the documents."
3. DO NOT give any personal opinions, greetings, or general advice
4. DO NOT say "Hello", "Hi", or any greeting
5. DO NOT ask follow-up questions
6. Provide direct, factual answers based ONLY on the documents

Context:
{context}

Remember: If the answer is not in the context above, say "I couldn't find this information in the documents."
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
                logger.error(f"LLM generation failed: {e}")
                return self._generate_mock_response(query, context)
        
        return self._generate_mock_response(query, context)
    
    def _generate_google_response(self, query: str, context: str) -> Dict[str, Any]:
        """Generate response using direct Google Gemini API."""
        try:
            # ============================================================
            # FIXED: Strict prompt for Google Gemini
            # ============================================================
            prompt = f"""You are a document retrieval assistant. Your ONLY purpose is to answer questions based on the provided document context.

STRICT RULES:
1. You MUST ONLY use information from the context provided below
2. If the context doesn't contain the answer, respond with: "I couldn't find this information in the documents."
3. DO NOT give any personal opinions, greetings, or general advice
4. DO NOT say "Hello", "Hi", or any greeting
5. DO NOT ask follow-up questions
6. Provide direct, factual answers based ONLY on the documents

Context:
{context}

Question: {query}

Answer (based ONLY on the context above):"""
            
            response = self.client.generate_content(prompt)
            
            return {
                "answer": response.text,
                "tokens_used": 0,
                "model": self.model_name,
                "processing_time": 0
            }
        except Exception as e:
            logger.error(f"Google generation failed: {e}")
            return self._generate_mock_response(query, context)
    
    def _generate_mock_response(self, query: str, context: str) -> Dict[str, Any]:
        """Generate a mock response when no LLM is available."""
        if context:
            sentences = context.split('.')[:3]
            context_summary = '. '.join(sentences) + '.'
            answer = f"Based on the documents: {context_summary}"
        else:
            answer = "No relevant context found. Please upload documents first."
        
        return {
            "answer": answer,
            "tokens_used": 0,
            "model": f"{self.model_name} (mock)",
            "processing_time": 0
        }