# test_imports.py
print("Testing imports...")

# Test each import individually
try:
    print("1. Testing langchain...")
    import langchain
    print("✅ langchain imported")
except Exception as e:
    print(f"❌ langchain error: {e}")

try:
    print("2. Testing langchain_community...")
    import langchain_community
    print("✅ langchain_community imported")
except Exception as e:
    print(f"❌ langchain_community error: {e}")

try:
    print("3. Testing sentence_transformers...")
    import sentence_transformers
    print("✅ sentence_transformers imported")
except Exception as e:
    print(f"❌ sentence_transformers error: {e}")

try:
    print("4. Testing faiss...")
    import faiss
    print("✅ faiss imported")
except Exception as e:
    print(f"❌ faiss error: {e}")

try:
    print("5. Testing app.core.config...")
    from app.core.config import settings
    print(f"✅ config imported: LLM={settings.LLM_PROVIDER}")
except Exception as e:
    print(f"❌ config error: {e}")

try:
    print("6. Testing app.services.document_service...")
    from app.services.document_service import DocumentLoaderService
    print("✅ document_service imported")
except Exception as e:
    print(f"❌ document_service error: {e}")
    import traceback
    traceback.print_exc()

try:
    print("7. Testing app.services.text_splitter_service...")
    from app.services.text_splitter_service import TextSplitterService
    print("✅ text_splitter_service imported")
except Exception as e:
    print(f"❌ text_splitter_service error: {e}")
    import traceback
    traceback.print_exc()

try:
    print("8. Testing app.services.embedding_service...")
    from app.services.embedding_service import EmbeddingService
    print("✅ embedding_service imported")
except Exception as e:
    print(f"❌ embedding_service error: {e}")
    import traceback
    traceback.print_exc()

try:
    print("9. Testing app.services.vector_store_service...")
    from app.services.vector_store_service import VectorStoreService
    print("✅ vector_store_service imported")
except Exception as e:
    print(f"❌ vector_store_service error: {e}")
    import traceback
    traceback.print_exc()

try:
    print("10. Testing app.services.llm_service...")
    from app.services.llm_service import LLMService
    print("✅ llm_service imported")
except Exception as e:
    print(f"❌ llm_service error: {e}")
    import traceback
    traceback.print_exc()

print("\n✅ All tests complete!")