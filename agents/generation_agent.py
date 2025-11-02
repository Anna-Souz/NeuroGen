import os
import requests
import json
import arxiv
from semanticscholar import SemanticScholar
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
from agents.base_agent import BaseAgent

# SerpAPI import - package name is google-search-results but imports as serpapi
try:
    from serpapi import GoogleSearch
except ImportError:
    try:
        from googlesearch import search as GoogleSearch
        GoogleSearch = None  # Will use alternative method
    except ImportError:
        GoogleSearch = None

class GenerationAgent(BaseAgent):
    """Active Researcher Agent - Fetches real papers and synthesizes structured mini-papers."""
    
    def __init__(self, serpapi_key: str, groq_key: str, config: Dict[str, Any] = None):
        super().__init__(config)
        self.serpapi_key = serpapi_key
        self.groq_key = groq_key
        self.model = config.get("model", "llama-3.3-70b-versatile") if config else "llama-3.3-70b-versatile"
        self.groq_url = "https://api.groq.com/openai/v1/chat/completions"
        self.temperature = config.get("temperature", 0.6) if config else 0.6
        self.max_papers = config.get("max_papers_per_source", 10) if config else 10
        self.synthesis_limit = config.get("synthesis_papers_limit", 10) if config else 10
        self.parallel_fetch = config.get("parallel_fetch", True) if config else True
        self.timeout = config.get("timeout_seconds", 15) if config else 15
        self.min_papers = config.get("min_papers_before_synthesis", 5) if config else 5
        self.skip_slow_google = config.get("skip_google_scholar_if_slow", True) if config else True
        
        self.ss = SemanticScholar()
        
        # Learning parameters
        self.preferred_venues = []
        self.preferred_authors = []
        self.successful_query_patterns = []
        
        self.role = (
            "You are the Generation Agent in NeuroGen AI Research System. "
            "Your task is to synthesize structured research papers from REAL academic sources. "
            "CRITICAL: Only use information from the provided source papers. "
            "DO NOT fabricate titles, authors, DOIs, or links. "
            "All references must be valid and verifiable."
        )
    
    def _fetch_semantic_scholar(self, query: str, max_results: int = 20) -> List[Dict[str, Any]]:
        """Fetch papers from Semantic Scholar with full metadata - with timeout."""
        papers = []
        try:
            import time
            start_time = time.time()
            
            results = self.ss.search_paper(query, limit=max_results)
            count = 0
            for p in results:
                if time.time() - start_time > self.timeout:
                    break
                count += 1
                if count > max_results:
                    break
                
                # Handle both dict and Paper object formats
                def safe_get(obj, key, default=""):
                    """Safely get attribute or dict key."""
                    if hasattr(obj, key):
                        return getattr(obj, key, default)
                    elif isinstance(obj, dict):
                        return obj.get(key, default)
                    return default
                
                # Extract authors - handle both formats
                authors_list = []
                authors_raw = safe_get(p, "authors") or []
                for author in authors_raw:
                    if isinstance(author, dict):
                        name = author.get("name", "") or author.get("name", "")
                    elif hasattr(author, "name"):
                        name = getattr(author, "name", "")
                    elif isinstance(author, str):
                        name = author
                    else:
                        continue
                    if name:
                        authors_list.append(name)
                
                # Extract data safely
                title = safe_get(p, "title") or ""
                abstract = safe_get(p, "abstract") or ""
                year = safe_get(p, "year")
                venue = safe_get(p, "venue") or ""
                
                # Extract DOI
                external_ids = safe_get(p, "externalIds")
                doi = ""
                if external_ids:
                    if isinstance(external_ids, dict):
                        doi = external_ids.get("DOI", "")
                    elif hasattr(external_ids, "DOI"):
                        doi = getattr(external_ids, "DOI", "")
                
                # Extract URL
                url = safe_get(p, "url") or ""
                paper_id = safe_get(p, "paperId") or ""
                if not url and paper_id:
                    url = f"https://www.semanticscholar.org/paper/{paper_id}"
                
                citation_count = safe_get(p, "citationCount") or 0
                
                paper_data = {
                    "title": title,
                    "abstract": abstract,
                    "authors": authors_list,
                    "year": year if year else None,
                    "venue": venue,
                    "doi": doi,
                    "link": url,
                    "source": "Semantic Scholar",
                    "citation_count": citation_count if isinstance(citation_count, (int, float)) else 0
                }
                
                if paper_data["title"]:  # Only add if we have at least a title
                    papers.append(paper_data)
        except Exception as e:
            print(f"⚠️ Semantic Scholar error: {e}")
        return papers
    
    def _fetch_arxiv(self, query: str, max_results: int = 15) -> List[Dict[str, Any]]:
        """Fetch papers from ArXiv with full metadata - optimized for speed."""
        papers = []
        try:
            import time
            start_time = time.time()
            
            # Limit max_results to avoid empty page errors
            safe_max = min(max_results, 50)  # ArXiv has limits
            
            try:
                search = arxiv.Search(query=query, max_results=safe_max, sort_by=arxiv.SortCriterion.Relevance)
            except Exception as e:
                # Handle query syntax errors
                if "empty" in str(e).lower() or "no results" in str(e).lower():
                    return papers  # Return empty list, not an error
                raise
            
            # Use generator with timeout - arxiv can be slow
            try:
                for i, result in enumerate(search.results()):
                    if i >= safe_max:
                        break
                    if time.time() - start_time > self.timeout:
                        break  # Timeout protection
                    
                    paper_data = {
                        "title": result.title,
                        "abstract": result.summary[:500] if len(result.summary) > 500 else result.summary,  # Limit abstract size
                        "authors": [author.name for author in result.authors[:5]],  # Limit authors
                        "year": result.published.year if result.published else None,
                        "venue": "arXiv",
                        "doi": result.doi if hasattr(result, 'doi') and result.doi else "",
                        "link": result.pdf_url or result.entry_id,
                        "source": "arXiv",
                        "arxiv_id": result.entry_id.split('/')[-1] if '/' in result.entry_id else ""
                    }
                    papers.append(paper_data)
            except Exception as e:
                # Handle errors during result iteration (like empty pages)
                error_str = str(e).lower()
                if "empty" in error_str or "unexpectedly empty" in error_str:
                    # This is fine - just means no more results
                    pass
                else:
                    # Re-raise other errors
                    raise
        except Exception as e:
            error_str = str(e).lower()
            # Only print if it's not an "empty page" type error (which is expected sometimes)
            if "empty" not in error_str and "no results" not in error_str:
                print(f"⚠️ ArXiv error: {e}")
        return papers
    
    def _fetch_google_scholar(self, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """Fetch papers from Google Scholar via SerpAPI - with aggressive timeout."""
        papers = []
        if not self.serpapi_key:
            return papers
        
        if GoogleSearch is None:
            return papers
        
        try:
            import time
            start_time = time.time()
            
            # Set shorter timeout for SerpAPI
            search = GoogleSearch({
                "q": query,
                "api_key": self.serpapi_key,
                "engine": "google_scholar",
                "num": max_results,
                "timeout": self.timeout * 1000  # Convert to milliseconds
            })
            
            # Don't wait too long for SerpAPI response
            if time.time() - start_time > self.timeout:
                return papers
            
            results = search.get_dict()
            
            # Check timeout again
            if time.time() - start_time > self.timeout:
                return papers
            
            organic_results = results.get("organic_results", [])
            for item in organic_results:
                # Extract year from snippet or title
                year = None
                title_text = item.get("title", "")
                
                # Try to extract year from publication info
                publication_info = item.get("publication_info", {})
                if isinstance(publication_info, dict):
                    summary = publication_info.get("summary", "")
                    # Look for 4-digit year
                    import re
                    year_match = re.search(r'\b(19|20)\d{2}\b', summary)
                    if year_match:
                        year = int(year_match.group())
                
                # Normalize authors from Google Scholar
                authors_raw = item.get("publication_info", {}).get("authors", []) if isinstance(item.get("publication_info"), dict) else []
                authors_list = []
                for author in authors_raw:
                    if isinstance(author, str):
                        authors_list.append(author)
                    elif isinstance(author, dict):
                        authors_list.append(author.get("name", "") or author.get("author", ""))
                    elif hasattr(author, "name"):
                        authors_list.append(getattr(author, "name", ""))
                    else:
                        authors_list.append(str(author))
                authors_list = [a for a in authors_list if a]  # Remove empty strings
                
                paper_data = {
                    "title": title_text,
                    "abstract": item.get("snippet", ""),
                    "authors": authors_list,
                    "year": year,
                    "venue": item.get("publication_info", {}).get("summary", "").split("-")[0].strip() if isinstance(item.get("publication_info"), dict) and item.get("publication_info", {}).get("summary") else "",
                    "doi": "",
                    "link": item.get("link", ""),
                    "source": "Google Scholar",
                    "cited_by": item.get("inline_links", {}).get("cited_by", {}).get("total", 0) if item.get("inline_links") else 0
                }
                
                if paper_data["title"]:
                    papers.append(paper_data)
        except Exception as e:
            print(f"⚠️ Google Scholar (SerpAPI) error: {e}")
        return papers
    
    def _call_llm(self, prompt: str, temperature: Optional[float] = None) -> str:
        """Call Groq LLM API with optimized timeout and faster settings."""
        headers = {
            "Authorization": f"Bearer {self.groq_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self.role},
                {"role": "user", "content": prompt}
            ],
            "temperature": temperature if temperature is not None else self.temperature,
            "max_tokens": 1200,  # Reduced tokens for faster response
            "stream": False,
            "response_format": {"type": "json_object"} if "JSON" in prompt.upper() else None
        }
        
        # Remove None values
        if payload["response_format"] is None:
            del payload["response_format"]
        
        try:
            res = requests.post(self.groq_url, headers=headers, json=payload, timeout=20)  # Reduced timeout to 20s
            if res.status_code != 200:
                raise Exception(f"Groq API Error: {res.status_code} - {res.text}")
            return res.json()["choices"][0]["message"]["content"]
        except requests.exceptions.Timeout:
            raise Exception(f"LLM API timeout - request took longer than 20 seconds")
        except Exception as e:
            raise Exception(f"LLM API call failed: {e}")
    
    def _synthesize_paper(self, query: str, papers: List[Dict[str, Any]], context: Optional[str] = None) -> Dict[str, Any]:
        """Synthesize structured mini-paper from retrieved papers."""
        # Format papers for context - ultra-compact format for fastest processing
        papers_context = []
        for i, paper in enumerate(papers[:self.synthesis_limit], 1):  # Use limited papers for synthesis
            # Truncate fields for faster LLM processing
            title = paper.get('title', 'N/A')[:80]
            
            # Handle authors - can be list of strings or list of dicts
            authors_raw = paper.get('authors', [])[:2]
            authors_clean = []
            for author in authors_raw:
                if isinstance(author, str):
                    authors_clean.append(author)
                elif isinstance(author, dict):
                    authors_clean.append(author.get('name', '') or author.get('author', ''))
                elif hasattr(author, 'name'):
                    authors_clean.append(getattr(author, 'name', ''))
                else:
                    authors_clean.append(str(author))
            
            authors = ', '.join([a for a in authors_clean if a]) or 'N/A'
            abstract = paper.get('abstract', '')[:150]  # Reduced abstract size
            year = paper.get('year', 'N/A')
            paper_str = f"{i}. {title} ({authors}, {year})\n{abstract}\n"
            papers_context.append(paper_str)
        
        context_section = ""
        if context:
            context_section = f"\nUser Context from Previous Queries:\n{context}\n"
        
        prompt = f"""Research Query: {query}

{context_section}

Retrieved Academic Papers (REAL sources only):
{''.join(papers_context)}

Generate JSON:
{{
  "title": "Concise title",
  "abstract": "2-3 sentence summary",
  "introduction": "Brief intro",
  "key_findings": "Key findings",
  "applications": "Applications",
  "references": [{{"title": "...", "authors": [...], "year": YYYY, "venue": "...", "doi": "...", "link": "..."}}]
}}

Use ONLY provided papers. Return valid JSON."""
        
        try:
            response = self._call_llm(prompt, temperature=0.5)
            # Try to extract JSON if wrapped in markdown
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                response = response.split("```")[1].split("```")[0].strip()
            
            paper_json = json.loads(response)
            
            # Validate references match source papers
            valid_refs = []
            for ref in paper_json.get("references", []):
                # Match by title similarity
                for source_paper in papers:
                    if ref.get("title", "").lower() in source_paper.get("title", "").lower() or \
                       source_paper.get("title", "").lower() in ref.get("title", "").lower():
                        # Normalize authors format
                        authors_raw = source_paper.get("authors", [])
                        authors_clean = []
                        for author in authors_raw:
                            if isinstance(author, str):
                                authors_clean.append(author)
                            elif isinstance(author, dict):
                                authors_clean.append(author.get("name", "") or author.get("author", ""))
                            elif hasattr(author, "name"):
                                authors_clean.append(getattr(author, "name", ""))
                            else:
                                authors_clean.append(str(author))
                        
                        valid_refs.append({
                            "title": source_paper.get("title", ""),
                            "authors": [a for a in authors_clean if a],
                            "year": source_paper.get("year"),
                            "venue": source_paper.get("venue", ""),
                            "doi": source_paper.get("doi", ""),
                            "link": source_paper.get("link", "")
                        })
                        break
            
            paper_json["references"] = valid_refs if valid_refs else []
            
            return paper_json
        except json.JSONDecodeError as e:
            print(f"⚠️ JSON parsing error, generating fallback paper structure")
            # Fallback: create structured paper from retrieved papers
            # Normalize authors for fallback references
            fallback_refs = []
            for p in papers[:5]:
                authors_raw = p.get("authors", [])
                authors_clean = []
                for author in authors_raw:
                    if isinstance(author, str):
                        authors_clean.append(author)
                    elif isinstance(author, dict):
                        authors_clean.append(author.get("name", "") or author.get("author", ""))
                    elif hasattr(author, "name"):
                        authors_clean.append(getattr(author, "name", ""))
                    else:
                        authors_clean.append(str(author))
                
                fallback_refs.append({
                    "title": p.get("title", ""),
                    "authors": [a for a in authors_clean if a],
                    "year": p.get("year"),
                    "venue": p.get("venue", ""),
                    "doi": p.get("doi", ""),
                    "link": p.get("link", "")
                })
            
            return {
                "title": f"Research on {query}",
                "abstract": papers[0].get("abstract", "")[:200] if papers else "No abstract available",
                "introduction": f"This research examines {query} based on analysis of {len(papers)} academic papers.",
                "key_findings": "See referenced papers for detailed findings.",
                "applications": "Various applications in the field.",
                "references": fallback_refs
            }
        except Exception as e:
            raise Exception(f"Paper synthesis failed: {e}")
    
    def process(self, query: str, proximity_context: Optional[str] = None) -> Dict[str, Any]:
        """Main processing method: fetch papers and synthesize."""
        import sys
        
        config = self.config or {}
        sources_config = config.get("sources", {})
        
        # Fetch from all sources in parallel for faster execution
        all_papers = []
        
        if self.parallel_fetch:
            # Parallel fetching for speed with better error handling
            print("   Fetching from sources in parallel...", end="", flush=True)
            
            with ThreadPoolExecutor(max_workers=3) as executor:
                futures = {}
                source_names = {}
                
                if sources_config.get("semantic_scholar", {}).get("enabled", True):
                    max_ss = sources_config.get("semantic_scholar", {}).get("max_results", 10)
                    future = executor.submit(self._fetch_semantic_scholar, query, max_ss)
                    futures[future] = "semantic_scholar"
                    source_names["semantic_scholar"] = "Semantic Scholar"
                
                if sources_config.get("arxiv", {}).get("enabled", True):
                    max_arxiv = sources_config.get("arxiv", {}).get("max_results", 5)
                    future = executor.submit(self._fetch_arxiv, query, max_arxiv)
                    futures[future] = "arxiv"
                    source_names["arxiv"] = "arXiv"
                
                if sources_config.get("google_scholar", {}).get("enabled", True):
                    max_gs = sources_config.get("google_scholar", {}).get("max_results", 5)
                    future = executor.submit(self._fetch_google_scholar, query, max_gs)
                    futures[future] = "google_scholar"
                    source_names["google_scholar"] = "Google Scholar"
                
                # Collect results with progress indicators
                completed = 0
                total = len(futures)
                
                import time
                start_time = time.time()
                max_total_time = self.timeout * 3  # Allow more time for all sources (45s for 15s timeout)
                
                # Process completed futures with timeout
                try:
                    for future in as_completed(futures.keys(), timeout=max_total_time):
                        source_key = futures[future]
                        source_name = source_names.get(source_key, source_key)
                        
                        # Check timeout
                        if time.time() - start_time > max_total_time:
                            break
                        
                        try:
                            # Use shorter timeout for individual result to avoid hanging
                            papers = future.result(timeout=3)
                            all_papers.extend(papers)
                            completed += 1
                            print(f"\r   [{completed}/{total}] {source_name}: {len(papers)} papers", end="", flush=True)
                            
                            # Early exit if we have enough papers (reduce threshold)
                            if len(all_papers) >= 30:  # Lowered from 80
                                print(f"\r   ✅ Enough papers ({len(all_papers)}), stopping...", flush=True)
                                # Cancel remaining
                                for f in futures.keys():
                                    if f != future and not f.done():
                                        f.cancel()
                                break
                        except Exception as e:
                            completed += 1
                            error_msg = str(e)[:50]
                            print(f"\r   ⚠️ {source_name}: {error_msg}", end="", flush=True)
                            
                except Exception as e:
                    # Timeout from as_completed or other errors
                    elapsed = time.time() - start_time
                    if elapsed >= max_total_time:
                        print(f"\r   ⏱️ Timeout after {elapsed:.1f}s, using available papers", flush=True)
                    else:
                        print(f"\r   ⚠️ Error collecting results: {str(e)[:50]}", flush=True)
                
                # Cancel any remaining futures and collect any available results
                for future in futures.keys():
                    if not future.done():
                        try:
                            future.cancel()
                        except:
                            pass
                    else:
                        # Try to get result even if it wasn't in as_completed
                        try:
                            papers = future.result(timeout=0.1)
                            all_papers.extend(papers)
                        except:
                            pass  # Ignore errors for already-processed futures
                
                print()  # New line after progress
        else:
            # Sequential fetching (fallback)
            print("   Fetching sequentially...", flush=True)
            
            if sources_config.get("semantic_scholar", {}).get("enabled", True):
                print("   - Fetching from Semantic Scholar...", end="", flush=True)
                try:
                    max_ss = sources_config.get("semantic_scholar", {}).get("max_results", 10)
                    ss_papers = self._fetch_semantic_scholar(query, max_ss)
                    all_papers.extend(ss_papers)
                    print(f" {len(ss_papers)} papers")
                except Exception as e:
                    print(f" Failed: {str(e)[:50]}")
            
            if sources_config.get("arxiv", {}).get("enabled", True):
                print("   - Fetching from arXiv...", end="", flush=True)
                try:
                    max_arxiv = sources_config.get("arxiv", {}).get("max_results", 5)
                    arxiv_papers = self._fetch_arxiv(query, max_arxiv)
                    all_papers.extend(arxiv_papers)
                    print(f" {len(arxiv_papers)} papers")
                except Exception as e:
                    print(f" Failed: {str(e)[:50]}")
            
            if sources_config.get("google_scholar", {}).get("enabled", True):
                print("   - Fetching from Google Scholar...", end="", flush=True)
                try:
                    max_gs = sources_config.get("google_scholar", {}).get("max_results", 5)
                    gs_papers = self._fetch_google_scholar(query, max_gs)
                    all_papers.extend(gs_papers)
                    print(f" {len(gs_papers)} papers")
                except Exception as e:
                    print(f" Failed: {str(e)[:50]}")
        
        if not all_papers:
            raise Exception("No papers retrieved from any source. Check API keys and network connectivity.")
        
        # Report paper count
        print(f"   ✅ Retrieved {len(all_papers)} total papers", flush=True)
        if len(all_papers) < self.min_papers:
            print(f"   ⚠️ Less than recommended minimum ({self.min_papers})", flush=True)
        
        # Remove duplicates by title similarity
        unique_papers = []
        seen_titles = set()
        for paper in all_papers:
            title_lower = paper.get("title", "").lower()
            if title_lower and title_lower not in seen_titles:
                seen_titles.add(title_lower)
                unique_papers.append(paper)
        
        # Learn from successful patterns
        if len(unique_papers) > 0:
            self.successful_query_patterns.append({
                "query": query,
                "paper_count": len(unique_papers),
                "sources": [p.get("source") for p in unique_papers]
            })
        
        # Synthesize paper with timeout protection
        print("   📝 Synthesizing paper...", end="", flush=True)
        try:
            import threading
            
            # Create a timeout wrapper
            synthesis_result = [None]
            synthesis_error = [None]
            
            def synthesis_worker():
                try:
                    synthesis_result[0] = self._synthesize_paper(query, unique_papers, proximity_context)
                except Exception as e:
                    synthesis_error[0] = e
            
            thread = threading.Thread(target=synthesis_worker)
            thread.daemon = True
            thread.start()
            thread.join(timeout=25)  # 25 second timeout for synthesis
            
            if thread.is_alive():
                print(" ⏱️ Timeout")
                raise Exception("Paper synthesis timed out after 25 seconds")
            
            if synthesis_error[0]:
                raise synthesis_error[0]
            
            if synthesis_result[0] is None:
                raise Exception("Synthesis returned no result")
            
            synthesized_paper = synthesis_result[0]
            print(" ✅ Complete")
        except Exception as e:
            print(f" ⚠️ Error: {str(e)[:100]}")
            raise
        
        return {
            "agent": "GenerationAgent",
            "query": query,
            "retrieved_papers": unique_papers,
            "paper_count": len(unique_papers),
            "synthesized_paper": synthesized_paper,
            "sources": {
                "semantic_scholar": len([p for p in unique_papers if p.get("source") == "Semantic Scholar"]),
                "arxiv": len([p for p in unique_papers if p.get("source") == "arXiv"]),
                "google_scholar": len([p for p in unique_papers if p.get("source") == "Google Scholar"])
            }
        }

