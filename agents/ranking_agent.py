"""Ranking Agent - Evaluator Agent for multi-factor relevance scoring."""
import re
import math
from typing import List, Dict, Any, Optional
from agents.base_agent import BaseAgent

class RankingAgent(BaseAgent):
    """Evaluator Agent - Ranks papers based on multi-factor relevance scoring."""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        
        # BM25 parameters
        self.k = config.get("bm25_k", 1.5) if config else 1.5
        self.b = config.get("bm25_b", 0.75) if config else 0.75
        
        # Dynamic weights (learned)
        self.bm25_weight = config.get("bm25_weight", 0.5) if config else 0.5
        self.reflection_penalty_scale = config.get("reflection_penalty_scale", 0.5) if config else 0.5
        self.source_weight = config.get("source_weight", 0.3) if config else 0.3
        
        # Learning: track scoring patterns
        self.scoring_history = []
        self.successful_rankings = []
        
        # Dynamic weighting enabled
        self.dynamic_weighting = config.get("dynamic_weighting", True) if config else True
    
    def _tokenize(self, text: str) -> List[str]:
        """Tokenize text into words."""
        if not text:
            return []
        return re.findall(r'\w+', text.lower())
    
    def _compute_idf(self, query_tokens: List[str], docs_tokens: List[List[str]], N: int) -> Dict[str, float]:
        """Compute IDF scores for query terms."""
        idf = {}
        all_terms = set(query_tokens)
        
        for term in all_terms:
            df = sum(1 for doc_tokens in docs_tokens if term in doc_tokens)
            # Smooth IDF
            idf[term] = math.log((N - df + 0.5) / (df + 0.5) + 1)
        
        return idf
    
    def _bm25_score(self, query_tokens: List[str], doc_tokens: List[str], 
                   avgdl: float, idf: Dict[str, float]) -> float:
        """Compute BM25 score for a document."""
        score = 0.0
        doc_len = len(doc_tokens)
        
        for term in query_tokens:
            tf = doc_tokens.count(term)
            if tf == 0:
                continue
            
            numerator = tf * (self.k + 1)
            denominator = tf + self.k * (1 - self.b + self.b * (doc_len / avgdl))
            score += idf.get(term, 0) * numerator / (denominator + 1e-6)
        
        return score
    
    def _compute_source_score(self, papers: List[Dict[str, Any]]) -> Dict[int, float]:
        """Compute source credibility and diversity scores."""
        source_scores = {}
        
        for idx, paper in enumerate(papers):
            score = 0.0
            
            # Source diversity (number of unique sources)
            source = paper.get("source", "")
            sources_in_batch = [p.get("source", "") for p in papers]
            unique_sources = len(set(sources_in_batch))
            diversity_bonus = min(unique_sources * 0.2, 1.0)
            
            # Source credibility
            if source == "Semantic Scholar":
                score += 0.5
            elif source == "arXiv":
                score += 0.4
            elif source == "Google Scholar":
                score += 0.3
            
            # Link validity
            link = paper.get("link", "")
            if link and ("http" in link or "doi.org" in link):
                score += 0.3
            
            # DOI presence
            doi = paper.get("doi", "")
            if doi:
                score += 0.2
            
            # Diversity bonus
            score += diversity_bonus * 0.2
            
            source_scores[idx] = min(score, 2.0)  # Cap at 2.0
        
        return source_scores
    
    def _compute_reflection_penalty(self, paper: Dict[str, Any]) -> float:
        """Compute reflection penalty based on detected issues."""
        reflection_data = paper.get("reflection", {})
        
        if not reflection_data:
            return 0.0
        
        issues = reflection_data.get("review_summary", [])
        issues_count = len(issues)
        
        # Penalty scales with number of issues
        penalty = -issues_count * self.reflection_penalty_scale
        
        return penalty
    
    def _update_weights(self, evaluation_feedback: Optional[Dict[str, Any]] = None):
        """Dynamically update weights based on performance."""
        if not self.dynamic_weighting:
            return
        
        # Get weights from evaluation agent if provided
        if evaluation_feedback:
            optimized = evaluation_feedback.get("current_parameters", {})
            self.bm25_weight = optimized.get("bm25_weight", self.bm25_weight)
            self.reflection_penalty_scale = optimized.get("reflection_penalty_scale", self.reflection_penalty_scale)
            self.source_weight = optimized.get("source_weight", self.source_weight)
    
    def process(self, papers: List[Dict[str, Any]], query: str, 
                evaluation_params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Main processing: rank papers by multi-factor scoring."""
        if not papers:
            return []
        
        # Update weights from evaluation agent
        if evaluation_params:
            self._update_weights(evaluation_params)
        
        # Prepare documents for BM25
        query_tokens = self._tokenize(query)
        
        # Extract paper text for BM25
        paper_texts = []
        for paper in papers:
            text_parts = []
            
            # Get synthesized paper content
            synthesized = paper.get("synthesized_paper", {})
            if isinstance(synthesized, dict):
                text_parts.append(synthesized.get("title", ""))
                text_parts.append(synthesized.get("abstract", ""))
                text_parts.append(synthesized.get("introduction", ""))
                text_parts.append(synthesized.get("key_findings", ""))
            elif isinstance(synthesized, str):
                text_parts.append(synthesized)
            
            # Add original paper title and abstract
            for source_paper in paper.get("retrieved_papers", [])[:3]:
                text_parts.append(source_paper.get("title", ""))
                text_parts.append(source_paper.get("abstract", ""))
            
            paper_text = " ".join(text_parts)
            paper_texts.append(self._tokenize(paper_text))
        
        # Compute BM25 scores
        N = len(paper_texts)
        if N == 0:
            return []
        
        avgdl = sum(len(dt) for dt in paper_texts) / N
        idf = self._compute_idf(query_tokens, paper_texts, N)
        
        bm25_scores = {}
        for idx, doc_tokens in enumerate(paper_texts):
            bm25_scores[idx] = self._bm25_score(query_tokens, doc_tokens, avgdl, idf)
        
        # Normalize BM25 scores (0-10 scale)
        if bm25_scores:
            max_bm25 = max(bm25_scores.values())
            if max_bm25 > 0:
                bm25_scores = {k: (v / max_bm25) * 10 for k, v in bm25_scores.items()}
        
        # Compute source scores
        source_scores = self._compute_source_score(papers)
        
        # Rank papers
        ranked = []
        for idx, paper in enumerate(papers):
            bm25 = bm25_scores.get(idx, 0)
            source_score = source_scores.get(idx, 0)
            reflection_penalty = self._compute_reflection_penalty(paper)
            
            # Weighted total score
            total_score = (
                bm25 * self.bm25_weight +
                source_score * self.source_weight +
                reflection_penalty
            )
            
            # Ensure non-negative
            total_score = max(0, total_score)
            
            ranked.append({
                "paper_index": idx,
                "total_score": round(total_score, 2),
                "bm25_score": round(bm25, 2),
                "reflection_penalty": round(reflection_penalty, 2),
                "source_score": round(source_score, 2),
                "paper": paper,
                "scores_breakdown": {
                    "bm25_weight": self.bm25_weight,
                    "source_weight": self.source_weight,
                    "reflection_penalty_scale": self.reflection_penalty_scale
                }
            })
        
        # Sort by total score
        ranked.sort(key=lambda x: x["total_score"], reverse=True)
        
        # Track successful rankings
        if ranked:
            top_score = ranked[0]["total_score"]
            self.scoring_history.append({
                "top_score": top_score,
                "avg_score": sum(r["total_score"] for r in ranked) / len(ranked),
                "papers_count": len(ranked)
            })
            
            if top_score > 7.0:  # High score threshold
                self.successful_rankings.append({
                    "query": query,
                    "top_score": top_score
                })
        
        return ranked
    
    def get_learned_weights(self) -> Dict[str, float]:
        """Get current learned weights."""
        return {
            "bm25_weight": self.bm25_weight,
            "reflection_penalty_scale": self.reflection_penalty_scale,
            "source_weight": self.source_weight
        }

