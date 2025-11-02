"""Proximity Agent - Memory & Context Agent for personalization."""
import os
import json
import sqlite3
from typing import List, Dict, Any, Optional
import numpy as np
from sentence_transformers import SentenceTransformer
import faiss
from agents.base_agent import BaseAgent

class ProximityAgent(BaseAgent):
    """Memory & Context Agent - Personalizes system by remembering user queries and preferences."""
    
    def __init__(self, config: Dict[str, Any] = None, db_path: str = "neurogen.db"):
        super().__init__(config)
        self.db_path = db_path
        
        # Embedding model
        model_name = config.get("embedding_model", "all-MiniLM-L6-v2") if config else "all-MiniLM-L6-v2"
        self.embedding_model = SentenceTransformer(model_name)
        self.embedding_dim = self.embedding_model.get_sentence_embedding_dimension()
        
        # FAISS index for vector search
        self.index = faiss.IndexFlatL2(self.embedding_dim)
        self.query_embeddings = []
        self.query_metadata = []
        
        # User profile
        self.user_profile = {
            "domains": {},
            "preferred_paper_types": {},
            "preferred_venues": {},
            "query_history": []
        }
        
        self.top_k = config.get("top_k_similar", 5) if config else 5
        self.similarity_threshold = config.get("similarity_threshold", 0.7) if config else 0.7
        
        # Load existing memory
        self._load_memory()
    
    def _load_memory(self):
        """Load query history from database."""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("SELECT id, query_text FROM queries ORDER BY timestamp DESC LIMIT 100")
            queries = cursor.fetchall()
            
            if queries:
                query_texts = [row["query_text"] for row in queries]
                embeddings = self.embedding_model.encode(query_texts, show_progress_bar=False)
                
                # Add to FAISS index
                self.index.add(embeddings.astype('float32'))
                
                for i, row in enumerate(queries):
                    self.query_metadata.append({
                        "id": row["id"],
                        "query_text": row["query_text"]
                    })
                    self.query_embeddings.append(embeddings[i])
                
            conn.close()
        except Exception as e:
            print(f"⚠️ Could not load memory: {e}")
    
    def _get_similar_queries(self, query_text: str, top_k: int = None) -> List[Dict[str, Any]]:
        """Find semantically similar past queries."""
        if self.index.ntotal == 0 or len(self.query_metadata) == 0:
            return []
        
        k = top_k if top_k else self.top_k
        k = min(k, self.index.ntotal)
        
        # Encode current query
        query_embedding = self.embedding_model.encode([query_text], show_progress_bar=False)[0]
        query_embedding = query_embedding.reshape(1, -1).astype('float32')
        
        # Search FAISS index
        distances, indices = self.index.search(query_embedding, k)
        
        similar_queries = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.query_metadata) and idx >= 0:
                distance = float(distances[0][i])
                similarity = 1.0 / (1.0 + distance)  # Convert distance to similarity
                
                if similarity >= self.similarity_threshold:
                    similar_queries.append({
                        **self.query_metadata[idx],
                        "similarity": similarity
                    })
        
        return similar_queries
    
    def _update_user_profile(self, query: str, papers: List[Dict[str, Any]], scores: Optional[Dict] = None):
        """Update user profile based on query and results."""
        # Extract domains (simple keyword extraction)
        query_lower = query.lower()
        domain_keywords = {
            "machine learning": ["machine learning", "ml", "deep learning", "neural network"],
            "ai": ["artificial intelligence", "ai", "intelligent systems"],
            "nlp": ["natural language", "nlp", "text processing", "language model"],
            "computer vision": ["computer vision", "image", "visual", "cv"],
            "robotics": ["robot", "robotics", "autonomous"],
            "healthcare": ["health", "medical", "clinical", "diagnosis"],
            "education": ["education", "learning", "pedagogy", "teaching"]
        }
        
        for domain, keywords in domain_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                self.user_profile["domains"][domain] = self.user_profile["domains"].get(domain, 0) + 1
        
        # Track preferred venues
        for paper in papers:
            venue = paper.get("venue", "")
            if venue:
                self.user_profile["preferred_venues"][venue] = self.user_profile["preferred_venues"].get(venue, 0) + 1
        
        # Add to query history
        self.user_profile["query_history"].append(query)
        if len(self.user_profile["query_history"]) > 50:
            self.user_profile["query_history"] = self.user_profile["query_history"][-50:]
    
    def process(self, query: str, papers: Optional[List[Dict[str, Any]]] = None, 
                scores: Optional[Dict] = None) -> Dict[str, Any]:
        """Main processing: retrieve similar queries and update profile."""
        # Find similar queries
        similar_queries = self._get_similar_queries(query)
        
        # Build context from similar queries
        context = None
        if similar_queries:
            context_parts = []
            for sq in similar_queries[:3]:  # Top 3 similar queries
                context_parts.append(f"Related previous query: '{sq['query_text']}' (similarity: {sq['similarity']:.2f})")
            context = "\n".join(context_parts)
        
        # Update user profile
        if papers:
            self._update_user_profile(query, papers, scores)
        
        return {
            "agent": "ProximityAgent",
            "similar_queries": similar_queries,
            "context": context,
            "user_profile": {
                "top_domains": sorted(
                    self.user_profile["domains"].items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:5],
                "top_venues": sorted(
                    self.user_profile["preferred_venues"].items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:5]
            }
        }
    
    def add_query(self, query_text: str, query_id: Optional[int] = None):
        """Add a new query to memory."""
        # Encode and add to index
        embedding = self.embedding_model.encode([query_text], show_progress_bar=False)[0]
        self.index.add(embedding.reshape(1, -1).astype('float32'))
        
        # Store metadata
        self.query_metadata.append({
            "id": query_id,
            "query_text": query_text
        })
        self.query_embeddings.append(embedding)
    
    def get_user_preferences(self) -> Dict[str, Any]:
        """Get learned user preferences."""
        return {
            "domains": self.user_profile["domains"],
            "preferred_venues": self.user_profile["preferred_venues"],
            "recent_queries": self.user_profile["query_history"][-10:]
        }

