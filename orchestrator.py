"""Orchestrator - Central Controller for NeuroGen AI Research System."""
import os
import json
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

from agents.generation_agent import GenerationAgent
from agents.reflection_agent import ReflectionAgent
from agents.ranking_agent import RankingAgent
from agents.proximity_agent import ProximityAgent
from agents.evaluation_agent import EvaluationAgent
from storage import Storage

# Load environment variables
load_dotenv()

class Orchestrator:
    """Central Controller - Coordinates all 6 autonomous agents."""
    
    def __init__(self, serpapi_key: Optional[str] = None, groq_key: Optional[str] = None, 
                 config_path: str = "config.json", db_path: str = "neurogen.db"):
        """Initialize Orchestrator with all agents."""
        # Load config
        self.config = self._load_config(config_path)
        
        # API keys
        self.serpapi_key = serpapi_key or os.getenv("SERPAPI_API_KEY", "")
        self.groq_key = groq_key or os.getenv("GROQ_API_KEY", "")
        
        if not self.groq_key:
            raise ValueError("GROQ_API_KEY is required. Set it in .env file or pass as argument.")
        
        # Initialize storage
        self.storage = Storage(db_path=db_path)
        
        # Initialize agents
        agents_config = self.config.get("agents", {})
        
        self.generation_agent = GenerationAgent(
            serpapi_key=self.serpapi_key,
            groq_key=self.groq_key,
            config={**agents_config.get("generation", {}), "sources": self.config.get("sources", {})}
        )
        
        self.reflection_agent = ReflectionAgent(
            groq_key=self.groq_key,
            config=agents_config.get("reflection", {})
        )
        
        self.ranking_agent = RankingAgent(
            config=agents_config.get("ranking", {})
        )
        
        self.proximity_agent = ProximityAgent(
            config=agents_config.get("proximity", {}),
            db_path=db_path
        )
        
        self.evaluation_agent = EvaluationAgent(
            config=agents_config.get("evaluation", {}),
            db_path=db_path
        )
        
        print("✅ NeuroGen Orchestrator initialized with all 6 agents")
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from JSON file."""
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"⚠️ Config file not found: {config_path}, using defaults")
            return {}
        except json.JSONDecodeError:
            print(f"⚠️ Invalid JSON in config file: {config_path}, using defaults")
            return {}
    
    def run_query(self, query: str, verbose: bool = True) -> Dict[str, Any]:
        """Run the complete research pipeline for a query."""
        if verbose:
            print(f"\n{'='*60}")
            print(f"=== NeuroGen AI Research System ===")
            print(f"Query: \"{query}\"")
            print(f"{'='*60}\n")
        
        try:
            # Step 1: Proximity Agent - Get context from memory
            if verbose:
                print("🧠 Proximity Agent: Retrieving context from memory...")
            
            proximity_result = self.proximity_agent.process(query)
            context = proximity_result.get("context")
            
            if verbose and proximity_result.get("similar_queries"):
                print(f"   Found {len(proximity_result['similar_queries'])} similar past queries")
            
            # Save query to database and add to proximity agent memory
            query_id = self.storage.save_query(query)
            self.proximity_agent.add_query(query, query_id)
            
            # Step 2: Generation Agent - Fetch papers and synthesize
            if verbose:
                print("\n📚 Generation Agent: Fetching papers and synthesizing...")
            
            try:
                generation_result = self.generation_agent.process(query, proximity_context=context)
            except Exception as e:
                print(f"\n❌ Generation Agent Error: {e}")
                import traceback
                traceback.print_exc()
                raise
            
            retrieved_papers = generation_result.get("retrieved_papers", [])
            synthesized_paper = generation_result.get("synthesized_paper", {})
            
            if verbose:
                sources = generation_result.get("sources", {})
                print(f"   ✅ Sources Fetched:")
                print(f"      - Semantic Scholar: {sources.get('semantic_scholar', 0)} papers")
                print(f"      - ArXiv: {sources.get('arxiv', 0)} papers")
                print(f"      - Google Scholar: {sources.get('google_scholar', 0)} papers")
                print(f"   Total: {len(retrieved_papers)} unique papers")
                print(f"   📚 Full list of all {len(retrieved_papers)} papers will be displayed below")
            
            # Save papers to database
            paper_records = []
            for paper_data in retrieved_papers:
                paper_id = self.storage.save_paper(query_id, {
                    "title": paper_data.get("title", ""),
                    "abstract": paper_data.get("abstract", ""),
                    "authors": paper_data.get("authors", []),
                    "year": paper_data.get("year"),
                    "venue": paper_data.get("venue", ""),
                    "doi": paper_data.get("doi", ""),
                    "link": paper_data.get("link", ""),
                    "source": paper_data.get("source", ""),
                    "paper_content": json.dumps(synthesized_paper) if isinstance(synthesized_paper, dict) else str(synthesized_paper)
                })
                paper_records.append({"id": paper_id, "data": paper_data})
            
            # Step 3: Reflection Agent - Review and improve
            if verbose:
                print("\n🔍 Reflection Agent: Reviewing and improving papers...")
            
            reflection_result = self.reflection_agent.process(generation_result)
            
            # Update generation result with reflection
            generation_result["reflection"] = reflection_result
            generation_result["synthesized_paper"] = reflection_result.get("improved_paper", synthesized_paper)
            
            if verbose:
                issues = reflection_result.get("review_summary", [])
                if issues:
                    print(f"   ⚠️  Detected {len(issues)} issues")
                    for issue in issues[:3]:
                        print(f"      - {issue}")
                else:
                    print("   ✅ No structural issues detected")
            
            # Save reflection to database
            if paper_records:
                self.storage.save_reflection(paper_records[0]["id"], reflection_result)
            
            # Step 4: Ranking Agent - Rank papers
            if verbose:
                print("\n📊 Ranking Agent: Computing relevance scores...")
            
            eval_params = self.evaluation_agent.get_optimized_parameters()
            papers_to_rank = [generation_result]
            
            ranking_results = self.ranking_agent.process(
                papers_to_rank,
                query,
                evaluation_params={"current_parameters": eval_params}
            )
            
            if verbose and ranking_results:
                top_paper = ranking_results[0]
                print(f"   Top Score: {top_paper['total_score']:.2f}")
                print(f"      - BM25: {top_paper['bm25_score']:.2f}")
                print(f"      - Source: {top_paper['source_score']:.2f}")
                print(f"      - Reflection Penalty: {top_paper['reflection_penalty']:.2f}")
            
            # Save rankings to database
            if ranking_results and paper_records:
                for rank_result in ranking_results:
                    if rank_result.get("paper_index", 0) < len(paper_records):
                        paper_id = paper_records[rank_result["paper_index"]]["id"]
                        self.storage.save_ranking(
                            paper_id,
                            query_id,
                            {
                                "bm25_score": rank_result.get("bm25_score", 0),
                                "reflection_penalty": rank_result.get("reflection_penalty", 0),
                                "source_score": rank_result.get("source_score", 0),
                                "total_score": rank_result.get("total_score", 0)
                            }
                        )
            
            # Step 5: Evaluation Agent - Track metrics and optimize
            if verbose:
                print("\n📈 Evaluation Agent: Analyzing performance...")
            
            evaluation_result = {}
            try:
                evaluation_result = self.evaluation_agent.process(
                    query_id,
                    query,
                    retrieved_papers,
                    ranking_results,
                    reflection_data=[reflection_result]
                )
                
                metrics = evaluation_result.get("metrics", {})
                metrics_to_save = {
                    "papers_retrieved": metrics.get("papers_retrieved", 0),
                    "avg_total_score": metrics.get("avg_total_score", 0),
                    "top_score": metrics.get("top_score", 0)
                }
                self.storage.save_metrics(query_id, metrics_to_save)
                
                if verbose:
                    suggestions = evaluation_result.get("optimization_suggestions", {})
                    if suggestions:
                        print("   🔧 Optimization suggestions:")
                        for key, value in suggestions.items():
                            print(f"      - {key}: {value}")
                    else:
                        print("   ✅ System performing well, no optimizations needed")
            except Exception as e:
                if verbose:
                    print(f"   ⚠️ Evaluation Agent warning: {str(e)[:100]}")
                # Continue with empty evaluation result - don't break the pipeline
                evaluation_result = {
                    "agent": "EvaluationAgent",
                    "metrics": {},
                    "analysis": {},
                    "optimization_suggestions": {},
                    "error": str(e)
                }
            
            # Update proximity agent with results for learning
            self.proximity_agent.process(query, retrieved_papers, {"scores": ranking_results})
            
            # Compile final result
            result = {
                "query": query,
                "query_id": query_id,
                "proximity": proximity_result,
                "generation": generation_result,
                "reflection": reflection_result,
                "ranking": ranking_results,
                "evaluation": evaluation_result,
                "top_papers": ranking_results[:10] if ranking_results else []
            }
            
            if verbose:
                print("\n" + "="*60)
                print("✅ Pipeline completed successfully!")
                print("="*60 + "\n")
            
            return result
        
        except Exception as e:
            print(f"\n❌ Error in pipeline: {e}")
            raise
    
    def run_interactive_session(self):
        """Run interactive CLI session."""
        print("\n" + "="*60)
        print("=== NeuroGen AI Research System ===")
        print("Enter research queries (type 'exit' to quit)")
        print("="*60 + "\n")
        
        while True:
            try:
                query = input("🔍 Research Query: ").strip()
                
                if not query:
                    continue
                
                if query.lower() in ["exit", "quit", "q"]:
                    print("\n👋 Goodbye!")
                    break
                
                result = self.run_query(query, verbose=True)
                
                # Display top 5 ranked papers
                top_papers = result.get("top_papers", [])
                if top_papers:
                    print("\n" + "="*80)
                    print("🏆 Top 5 Ranked Papers:")
                    print("="*80)
                    for i, paper_result in enumerate(top_papers[:5], 1):
                        paper = paper_result.get("paper", {})
                        synthesized = paper.get("synthesized_paper", {})
                        title = synthesized.get("title", "N/A") if isinstance(synthesized, dict) else "N/A"
                        score = paper_result.get("total_score", 0)
                        bm25 = paper_result.get("bm25_score", 0)
                        source_score = paper_result.get("source_score", 0)
                        print(f"\n{i}️⃣ {title[:100]}")
                        print(f"   Score: {score:.2f} | BM25: {bm25:.2f} | Source: {source_score:.2f}")
                
                # Display ALL retrieved papers grouped by source (SciSpace style)
                retrieved_papers = result.get("generation", {}).get("retrieved_papers", [])
                if retrieved_papers:
                    print("\n" + "="*80)
                    print(f"📚 All Retrieved Papers ({len(retrieved_papers)} total)")
                    print("="*80)
                    
                    # Group by source
                    papers_by_source = {}
                    for paper in retrieved_papers:
                        source = paper.get("source", "Unknown")
                        if source not in papers_by_source:
                            papers_by_source[source] = []
                        papers_by_source[source].append(paper)
                    
                    # Display by source with full details
                    total_displayed = 0
                    for source, papers in papers_by_source.items():
                        print(f"\n{'='*80}")
                        print(f"📖 {source} ({len(papers)} papers)")
                        print("="*80)
                        
                        for idx, paper in enumerate(papers, 1):
                            total_displayed += 1
                            title = paper.get("title", "N/A")
                            authors = paper.get("authors", [])
                            year = paper.get("year", "N/A")
                            venue = paper.get("venue", "N/A")
                            link = paper.get("link", "")
                            doi = paper.get("doi", "")
                            abstract = paper.get("abstract", "")
                            
                            print(f"\n{idx}. {title}")
                            if authors:
                                # Normalize authors - handle strings, dicts, and objects
                                authors_clean = []
                                for author in authors[:5]:
                                    if isinstance(author, str):
                                        authors_clean.append(author)
                                    elif isinstance(author, dict):
                                        authors_clean.append(author.get("name", "") or author.get("author", ""))
                                    elif hasattr(author, "name"):
                                        authors_clean.append(getattr(author, "name", ""))
                                    else:
                                        authors_clean.append(str(author))
                                
                                authors_str = ", ".join([a for a in authors_clean if a])
                                if len(authors) > 5:
                                    authors_str += f" et al. ({len(authors)} authors)"
                                if authors_str:
                                    print(f"   Authors: {authors_str}")
                            
                            metadata = []
                            if year:
                                metadata.append(f"Year: {year}")
                            if venue:
                                metadata.append(f"Venue: {venue}")
                            if metadata:
                                print(f"   {' | '.join(metadata)}")
                            
                            if abstract:
                                abstract_preview = abstract[:200] + "..." if len(abstract) > 200 else abstract
                                print(f"   Abstract: {abstract_preview}")
                            
                            print(f"   Source: {source}")
                            
                            if link:
                                print(f"   🔗 Link: {link}")
                            if doi:
                                print(f"   📄 DOI: {doi}")
                            
                            if idx < len(papers):
                                print("-" * 80)
                    
                    print(f"\n{'='*80}")
                    print(f"✅ Total Papers Displayed: {total_displayed}")
                    print("="*80)
                
                print("\n" + "-"*60 + "\n")
                
            except KeyboardInterrupt:
                print("\n\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"\n❌ Error: {e}\n")
                continue
