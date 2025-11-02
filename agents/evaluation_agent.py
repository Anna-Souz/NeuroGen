"""Evaluation Agent - Self-Learning Optimizer."""
import json
import sqlite3
from typing import List, Dict, Any, Optional
import numpy as np
import pandas as pd
from datetime import datetime
from agents.base_agent import BaseAgent

# Suppress pandas warnings about ambiguous truth values
import warnings
warnings.filterwarnings('ignore', category=FutureWarning)

class EvaluationAgent(BaseAgent):
    """Self-Learning Optimizer - Tracks performance and adapts agent behavior."""
    
    def __init__(self, config: Dict[str, Any] = None, db_path: str = "neurogen.db"):
        super().__init__(config)
        self.db_path = db_path
        
        self.metrics_window = config.get("metrics_window", 10) if config else 10
        self.auto_tune = config.get("auto_tune", True) if config else True
        self.report_frequency = config.get("report_frequency", 5) if config else 5
        
        # Metrics history
        self.metrics_history = []
        
        # Optimization suggestions
        self.optimization_history = []
        
        # Current hyperparameters
        self.current_params = {
            "bm25_weight": 0.5,
            "reflection_penalty_scale": 0.5,
            "source_weight": 0.3,
            "retrieval_count": 20
        }
    
    def _load_metrics_from_db(self, limit: int = 100) -> pd.DataFrame:
        """Load metrics from database."""
        try:
            conn = sqlite3.connect(self.db_path)
            
            query = """
                SELECT 
                    q.id as query_id,
                    q.query_text,
                    q.timestamp,
                    COALESCE(AVG(r.bm25_score), 0) as avg_bm25,
                    COALESCE(AVG(r.reflection_penalty), 0) as avg_reflection_penalty,
                    COALESCE(AVG(r.source_score), 0) as avg_source_score,
                    COALESCE(AVG(r.total_score), 0) as avg_total_score,
                    COUNT(r.id) as paper_count
                FROM queries q
                LEFT JOIN rankings r ON q.id = r.query_id
                GROUP BY q.id
                ORDER BY q.timestamp DESC
                LIMIT ?
            """
            
            df = pd.read_sql_query(query, conn, params=(limit,))
            conn.close()
            
            # Ensure all numeric columns are float, not Series
            numeric_cols = ['avg_bm25', 'avg_reflection_penalty', 'avg_source_score', 'avg_total_score']
            for col in numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0.0)
            
            return df
        except Exception as e:
            print(f"⚠️ Error loading metrics: {e}")
            return pd.DataFrame()
    
    def _analyze_trends(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze trends in metrics."""
        if df.empty or len(df) < 2:
            return {}
        
        analysis = {}
        
        # Trend analysis - fix pandas Series comparison
        if "avg_total_score" in df.columns and len(df) > 0:
            try:
                recent_scores = df["avg_total_score"].head(self.metrics_window)
                older_scores = df["avg_total_score"].tail(len(df) - self.metrics_window) if len(df) > self.metrics_window else pd.Series(dtype=float)
                
                if len(recent_scores) > 0:
                    recent_avg = float(recent_scores.mean())
                    older_avg = float(older_scores.mean()) if len(older_scores) > 0 else recent_avg
                    analysis["score_trend"] = "improving" if recent_avg > older_avg else "declining"
                    analysis["score_change"] = float(recent_avg - older_avg)
            except Exception as e:
                # Skip trend analysis if there's an error
                pass
        
        # Reflection penalty analysis - fix pandas Series
        if "avg_reflection_penalty" in df.columns and len(df) > 0:
            try:
                avg_penalty = float(df["avg_reflection_penalty"].abs().mean())
                analysis["avg_reflection_penalty"] = avg_penalty
                if avg_penalty > 1.0:
                    analysis["issues"] = analysis.get("issues", [])
                    analysis["issues"].append("High reflection penalties detected - papers may need better synthesis")
            except Exception:
                pass
        
        # Source diversity - fix pandas Series
        if "avg_source_score" in df.columns and len(df) > 0:
            try:
                avg_source = float(df["avg_source_score"].mean())
                analysis["source_diversity"] = avg_source
                if avg_source < 1.0:
                    analysis["issues"] = analysis.get("issues", [])
                    analysis["issues"].append("Low source diversity - may need more sources")
            except Exception:
                pass
        
        return analysis
    
    def _generate_optimization_suggestions(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate suggestions for optimizing agent parameters."""
        suggestions = {}
        
        if not self.auto_tune:
            return suggestions
        
        # Adjust BM25 weight based on relevance scores
        if analysis.get("score_trend") == "declining":
            # Try increasing BM25 weight for better relevance
            current_bm25 = self.current_params["bm25_weight"]
            if current_bm25 < 0.7:
                suggestions["bm25_weight"] = min(current_bm25 + 0.1, 0.7)
        
        # Adjust reflection penalty scale
        if analysis.get("avg_reflection_penalty", 0) > 1.0:
            # Papers have many issues, maybe synthesis needs improvement
            # Increase penalty to encourage better quality
            current_penalty = self.current_params["reflection_penalty_scale"]
            suggestions["reflection_penalty_scale"] = min(current_penalty + 0.1, 1.0)
        
        # Adjust source weight for diversity
        if analysis.get("source_diversity", 0) < 1.0:
            # Increase source weight to encourage diverse sources
            current_source = self.current_params["source_weight"]
            suggestions["source_weight"] = min(current_source + 0.1, 0.5)
        
        return suggestions
    
    def process(self, query_id: int, query_text: str, 
                papers: List[Dict[str, Any]], 
                rankings: List[Dict[str, Any]],
                reflection_data: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Main processing: evaluate performance and suggest optimizations."""
        # Calculate metrics
        metrics = {
            "query_id": query_id,
            "query_text": query_text,
            "timestamp": datetime.now().isoformat(),
            "papers_retrieved": len(papers),
            "papers_ranked": len(rankings),
            "avg_total_score": np.mean([r.get("total_score", 0) for r in rankings]) if rankings else 0,
            "avg_bm25_score": np.mean([r.get("bm25_score", 0) for r in rankings]) if rankings else 0,
            "avg_reflection_penalty": np.mean([abs(r.get("reflection_penalty", 0)) for r in rankings]) if rankings else 0,
            "avg_source_score": np.mean([r.get("source_score", 0) for r in rankings]) if rankings else 0,
            "top_score": max([r.get("total_score", 0) for r in rankings]) if rankings else 0
        }
        
        # Count reflection issues
        if reflection_data:
            total_issues = sum(len(r.get("review_summary", [])) for r in reflection_data)
            metrics["total_reflection_issues"] = total_issues
            metrics["avg_issues_per_paper"] = total_issues / len(reflection_data) if reflection_data else 0
        
        # Store metrics
        self.metrics_history.append(metrics)
        if len(self.metrics_history) > 100:
            self.metrics_history = self.metrics_history[-100:]
        
        # Analyze trends (load from DB for comprehensive analysis)
        df = self._load_metrics_from_db(limit=50)
        analysis = self._analyze_trends(df)
        
        # Generate optimization suggestions
        suggestions = self._generate_optimization_suggestions(analysis)
        
        # Update current parameters if suggestions exist
        if suggestions:
            self.current_params.update(suggestions)
            self.optimization_history.append({
                "timestamp": datetime.now().isoformat(),
                "suggestions": suggestions,
                "reason": analysis.get("issues", [])
            })
        
        # Generate report if needed
        report = None
        if len(self.metrics_history) % self.report_frequency == 0:
            report = self._generate_report()
        
        return {
            "agent": "EvaluationAgent",
            "metrics": metrics,
            "analysis": analysis,
            "optimization_suggestions": suggestions,
            "current_parameters": self.current_params,
            "report": report
        }
    
    def _generate_report(self) -> Dict[str, Any]:
        """Generate periodic evaluation report."""
        if len(self.metrics_history) < 2:
            return None
        
        recent_metrics = self.metrics_history[-self.metrics_window:]
        
        report = {
            "period": f"Last {len(recent_metrics)} queries",
            "avg_papers_per_query": np.mean([m["papers_retrieved"] for m in recent_metrics]),
            "avg_total_score": np.mean([m["avg_total_score"] for m in recent_metrics]),
            "avg_top_score": np.mean([m["top_score"] for m in recent_metrics]),
            "avg_reflection_issues": np.mean([m.get("avg_issues_per_paper", 0) for m in recent_metrics]),
            "optimization_count": len(self.optimization_history),
            "current_parameters": self.current_params
        }
        
        return report
    
    def get_optimized_parameters(self) -> Dict[str, Any]:
        """Get current optimized parameters for other agents."""
        return self.current_params.copy()
    
    def learn(self, feedback: Dict[str, Any]):
        """Learn from external feedback (e.g., user ratings)."""
        super().learn(feedback)
        
        # If feedback includes parameter adjustments, apply them
        if "parameter_adjustments" in feedback:
            self.current_params.update(feedback["parameter_adjustments"])

