"""Quick setup verification script."""
import sys
import os

def test_imports():
    """Test that all required modules can be imported."""
    print("Testing imports...")
    
    try:
        import requests
        print("✅ requests")
    except ImportError as e:
        print(f"❌ requests: {e}")
        return False
    
    try:
        import arxiv
        print("✅ arxiv")
    except ImportError as e:
        print(f"❌ arxiv: {e}")
        return False
    
    try:
        from semanticscholar import SemanticScholar
        print("✅ semanticscholar")
    except ImportError as e:
        print(f"❌ semanticscholar: {e}")
        return False
    
    try:
        import sentence_transformers
        print("✅ sentence-transformers")
    except ImportError as e:
        print(f"❌ sentence-transformers: {e}")
        return False
    
    try:
        import faiss
        print("✅ faiss-cpu")
    except ImportError as e:
        print(f"❌ faiss-cpu: {e}")
        return False
    
    try:
        import numpy
        print("✅ numpy")
    except ImportError as e:
        print(f"❌ numpy: {e}")
        return False
    
    try:
        import pandas
        print("✅ pandas")
    except ImportError as e:
        print(f"❌ pandas: {e}")
        return False
    
    try:
        from dotenv import load_dotenv
        print("✅ python-dotenv")
    except ImportError as e:
        print(f"❌ python-dotenv: {e}")
        return False
    
    # Test SerpAPI (optional)
    try:
        from serpapi import GoogleSearch
        print("✅ google-search-results (SerpAPI)")
    except ImportError:
        print("⚠️  google-search-results (SerpAPI) - optional, Google Scholar will be skipped")
    
    return True

def test_agents():
    """Test that agent modules can be imported."""
    print("\nTesting agent imports...")
    
    try:
        from agents.base_agent import BaseAgent
        print("✅ BaseAgent")
    except ImportError as e:
        print(f"❌ BaseAgent: {e}")
        return False
    
    try:
        from agents.generation_agent import GenerationAgent
        print("✅ GenerationAgent")
    except ImportError as e:
        print(f"❌ GenerationAgent: {e}")
        return False
    
    try:
        from agents.reflection_agent import ReflectionAgent
        print("✅ ReflectionAgent")
    except ImportError as e:
        print(f"❌ ReflectionAgent: {e}")
        return False
    
    try:
        from agents.ranking_agent import RankingAgent
        print("✅ RankingAgent")
    except ImportError as e:
        print(f"❌ RankingAgent: {e}")
        return False
    
    try:
        from agents.proximity_agent import ProximityAgent
        print("✅ ProximityAgent")
    except ImportError as e:
        print(f"❌ ProximityAgent: {e}")
        return False
    
    try:
        from agents.evaluation_agent import EvaluationAgent
        print("✅ EvaluationAgent")
    except ImportError as e:
        print(f"❌ EvaluationAgent: {e}")
        return False
    
    return True

def test_storage():
    """Test storage module."""
    print("\nTesting storage module...")
    
    try:
        from storage import Storage
        print("✅ Storage module")
        
        # Test initialization
        storage = Storage(db_path=":memory:")  # In-memory DB for testing
        print("✅ Storage initialization")
        return True
    except Exception as e:
        print(f"❌ Storage: {e}")
        return False

def test_config():
    """Test configuration file."""
    print("\nTesting configuration...")
    
    import json
    try:
        if os.path.exists("config.json"):
            with open("config.json", 'r') as f:
                config = json.load(f)
            print("✅ config.json exists and is valid")
            return True
        else:
            print("⚠️  config.json not found (will use defaults)")
            return True
    except json.JSONDecodeError as e:
        print(f"❌ config.json invalid: {e}")
        return False

def test_env():
    """Check environment variables."""
    print("\nChecking environment variables...")
    
    from dotenv import load_dotenv
    load_dotenv()
    
    groq_key = os.getenv("GROQ_API_KEY")
    serpapi_key = os.getenv("SERPAPI_API_KEY")
    
    if groq_key:
        print("✅ GROQ_API_KEY found")
    else:
        print("⚠️  GROQ_API_KEY not found (required for LLM)")
    
    if serpapi_key:
        print("✅ SERPAPI_API_KEY found")
    else:
        print("⚠️  SERPAPI_API_KEY not found (Google Scholar will be skipped)")
    
    return True

def main():
    """Run all tests."""
    print("="*60)
    print("NeuroGen AI Research System - Setup Verification")
    print("="*60 + "\n")
    
    all_passed = True
    
    all_passed = test_imports() and all_passed
    all_passed = test_agents() and all_passed
    all_passed = test_storage() and all_passed
    all_passed = test_config() and all_passed
    test_env()  # Just informative, doesn't fail
    
    print("\n" + "="*60)
    if all_passed:
        print("✅ All critical tests passed!")
        print("\nNext steps:")
        print("1. Set up .env file with API keys")
        print("2. Run: python main.py --interactive")
    else:
        print("❌ Some tests failed. Please install missing dependencies:")
        print("   pip install -r requirements.txt")
    print("="*60)

if __name__ == "__main__":
    main()

