"""Main entry point for NeuroGen AI Research System."""
import os
import sys
import argparse
import json
from dotenv import load_dotenv
from orchestrator import Orchestrator

# Load environment variables
load_dotenv()

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="NeuroGen AI Research System - Self-Learning Evolving AI Research Engine"
    )
    
    parser.add_argument(
        "query",
        nargs="?",
        help="Research query (optional, if not provided, starts interactive mode)"
    )
    
    parser.add_argument(
        "--serpapi-key",
        type=str,
        help="SerpAPI key (or set SERPAPI_API_KEY env var)"
    )
    
    parser.add_argument(
        "--groq-key",
        type=str,
        help="Groq API key (or set GROQ_API_KEY env var)"
    )
    
    parser.add_argument(
        "--config",
        type=str,
        default="config.json",
        help="Path to config.json (default: config.json)"
    )
    
    parser.add_argument(
        "--db",
        type=str,
        default="neurogen.db",
        help="Path to database file (default: neurogen.db)"
    )
    
    parser.add_argument(
        "--output",
        type=str,
        help="Output file path for JSON results"
    )
    
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Start interactive mode"
    )
    
    args = parser.parse_args()
    
    # Get API keys
    serpapi_key = args.serpapi_key or os.getenv("SERPAPI_API_KEY", "")
    groq_key = args.groq_key or os.getenv("GROQ_API_KEY", "")
    
    if not groq_key:
        print("❌ Error: GROQ_API_KEY is required")
        print("   Set it in .env file or use --groq-key argument")
        sys.exit(1)
    
    try:
        # Initialize orchestrator
        orchestrator = Orchestrator(
            serpapi_key=serpapi_key,
            groq_key=groq_key,
            config_path=args.config,
            db_path=args.db
        )
        
        # Run query or interactive mode
        if args.interactive or not args.query:
            orchestrator.run_interactive_session()
        else:
            # Single query mode
            result = orchestrator.run_query(args.query, verbose=True)
            
            # Display results
            print("\n📊 Results Summary:")
            print(f"Query: {args.query}")
            print(f"Papers Retrieved: {result['generation'].get('paper_count', 0)}")
            print(f"Top Score: {result['ranking'][0]['total_score']:.2f}" if result.get('ranking') else "N/A")
            
            # Display top 5 ranked papers
            top_papers = result.get("top_papers", [])
            if top_papers:
                print("\n" + "="*60)
                print("🏆 Top 5 Ranked Papers:")
                print("="*60)
                for i, paper_result in enumerate(top_papers[:5], 1):
                    paper = paper_result.get("paper", {})
                    synthesized = paper.get("synthesized_paper", {})
                    
                    if isinstance(synthesized, dict):
                        title = synthesized.get("title", "N/A")
                    else:
                        title = str(synthesized)[:100]
                    
                    score = paper_result.get("total_score", 0)
                    bm25 = paper_result.get("bm25_score", 0)
                    source_score = paper_result.get("source_score", 0)
                    
                    print(f"\n{i}️⃣ {title}")
                    print(f"   Score: {score:.2f} | BM25: {bm25:.2f} | Source: {source_score:.2f}")
            
            # Display ALL retrieved papers
            retrieved_papers = result.get("generation", {}).get("retrieved_papers", [])
            if retrieved_papers:
                print("\n" + "="*60)
                print(f"📚 All Retrieved Papers ({len(retrieved_papers)} total)")
                print("="*60)
                
                # Group by source
                papers_by_source = {}
                for paper in retrieved_papers:
                    source = paper.get("source", "Unknown")
                    if source not in papers_by_source:
                        papers_by_source[source] = []
                    papers_by_source[source].append(paper)
                
                # Display by source with full details (SciSpace style)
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
            
            # Save to file if requested
            if args.output:
                with open(args.output, 'w', encoding='utf-8') as f:
                    # Remove non-serializable objects
                    json_result = {
                        "query": result["query"],
                        "query_id": result["query_id"],
                        "generation": {
                            "paper_count": result["generation"].get("paper_count", 0),
                            "sources": result["generation"].get("sources", {}),
                            "synthesized_paper": result["generation"].get("synthesized_paper", {})
                        },
                        "reflection": {
                            "issues_count": result["reflection"].get("issues_count", 0),
                            "review_summary": result["reflection"].get("review_summary", [])
                        },
                        "ranking": [
                            {
                                "total_score": r.get("total_score", 0),
                                "bm25_score": r.get("bm25_score", 0),
                                "source_score": r.get("source_score", 0),
                                "reflection_penalty": r.get("reflection_penalty", 0)
                            }
                            for r in result.get("ranking", [])
                        ],
                        "evaluation": {
                            "metrics": result["evaluation"].get("metrics", {}),
                            "optimization_suggestions": result["evaluation"].get("optimization_suggestions", {})
                        }
                    }
                    json.dump(json_result, f, indent=2, ensure_ascii=False)
                print(f"\n💾 Results saved to {args.output}")
    
    except KeyboardInterrupt:
        print("\n\n👋 Interrupted by user. Goodbye!")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()

