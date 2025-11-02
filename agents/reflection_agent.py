"""Reflection Agent - Academic Reviewer Agent."""
import os
import requests
import json
from typing import Dict, Any, List, Optional
from agents.base_agent import BaseAgent

class ReflectionAgent(BaseAgent):
    """Academic Reviewer Agent - Critically reviews and improves generated papers."""
    
    def __init__(self, groq_key: str, config: Dict[str, Any] = None):
        super().__init__(config)
        self.groq_key = groq_key
        self.model = config.get("model", "llama-3.3-70b-versatile") if config else "llama-3.3-70b-versatile"
        self.groq_url = "https://api.groq.com/openai/v1/chat/completions"
        self.temperature = config.get("temperature", 0.3) if config else 0.3
        self.strict_mode = config.get("strict_mode", True) if config else True
        
        # Learning: track which improvements increase satisfaction
        self.improvement_history = []
        self.successful_improvements = []
        
        self.role = (
            "You are the Reflection Agent (Academic Reviewer) in NeuroGen AI Research System. "
            "Your task is to critically review research papers for: "
            "1. Structural completeness (Title, Abstract, Introduction, Key Findings, Applications, References) "
            "2. Factual consistency with source papers "
            "3. Clarity and coherence "
            "4. Reference validity (all links must be real and verifiable) "
            "Provide constructive feedback and an improved version if needed."
        )
    
    def _call_llm(self, prompt: str) -> str:
        """Call Groq LLM API with optimized settings."""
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
            "temperature": self.temperature,
            "max_tokens": 1200  # Limit tokens for faster response
        }
        
        try:
            res = requests.post(self.groq_url, headers=headers, json=payload, timeout=25)  # Reduced timeout
            if res.status_code != 200:
                raise Exception(f"Groq API Error: {res.status_code} - {res.text}")
            return res.json()["choices"][0]["message"]["content"]
        except Exception as e:
            raise Exception(f"LLM API call failed: {e}")
    
    def _check_structure(self, paper_data: Dict[str, Any]) -> List[str]:
        """Check paper structure for missing sections."""
        issues = []
        paper_text = ""
        
        # Handle both JSON and text formats
        if isinstance(paper_data, dict):
            synthesized = paper_data.get("synthesized_paper", {})
            if isinstance(synthesized, dict):
                paper_text = json.dumps(synthesized, indent=2)
            else:
                paper_text = str(synthesized)
        else:
            paper_text = str(paper_data)
        
        paper_text_lower = paper_text.lower()
        
        required_sections = [
            ("title", ["title"]),
            ("abstract", ["abstract"]),
            ("introduction", ["introduction"]),
            ("key findings", ["key findings", "findings", "key findings or hypothesis"]),
            ("applications", ["applications", "potential applications"]),
            ("references", ["references", "reference"])
        ]
        
        for section_name, keywords in required_sections:
            if not any(keyword in paper_text_lower for keyword in keywords):
                issues.append(f"Missing section: {section_name}")
        
        return issues
    
    def _validate_references(self, paper_data: Dict[str, Any], source_papers: List[Dict[str, Any]]) -> List[str]:
        """Validate that references match source papers."""
        issues = []
        
        if isinstance(paper_data, dict):
            synthesized = paper_data.get("synthesized_paper", {})
            references = synthesized.get("references", []) if isinstance(synthesized, dict) else []
        else:
            references = []
        
        if not references:
            issues.append("No references provided in synthesized paper")
            return issues
        
        # Check if references match source papers
        source_titles = {p.get("title", "").lower().strip() for p in source_papers}
        
        for ref in references:
            ref_title = ""
            if isinstance(ref, dict):
                ref_title = ref.get("title", "").lower().strip()
            elif isinstance(ref, str):
                ref_title = ref.lower().strip()
            
            if ref_title and ref_title not in source_titles:
                # Check for partial match
                matched = any(ref_title in st or st in ref_title for st in source_titles if len(ref_title) > 10 and len(st) > 10)
                if not matched:
                    issues.append(f"Reference may not match source: {ref_title[:50]}")
        
        return issues
    
    def process(self, paper_data: Dict[str, Any]) -> Dict[str, Any]:
        """Main processing: review and improve paper."""
        # Extract source papers
        source_papers = paper_data.get("retrieved_papers", [])
        
        # Check structure
        structural_issues = self._check_structure(paper_data)
        
        # Validate references
        reference_issues = self._validate_references(paper_data, source_papers)
        
        all_issues = structural_issues + reference_issues
        
        # Prepare paper content for review
        paper_content = ""
        if isinstance(paper_data, dict):
            synthesized = paper_data.get("synthesized_paper", {})
            if isinstance(synthesized, dict):
                paper_content = json.dumps(synthesized, indent=2)
            else:
                paper_content = str(synthesized)
        else:
            paper_content = str(paper_data)
        
        # Get source context
        source_context = "\n".join([
            f"- {p.get('title', 'N/A')} ({p.get('source', 'N/A')}) - {p.get('link', 'N/A')}"
            for p in source_papers[:5]
        ])
        
        # Optimized shorter prompt for faster processing
        prompt = f"""Review this research paper:

{paper_content[:1000]}...

Source Papers:
{source_context[:500]}...

Issues detected: {', '.join(all_issues[:3]) if all_issues else 'None'}

Return JSON:
{{
  "review_summary": ["issue1", ...] or [],
  "improved_paper": {{"title":"...", "abstract":"...", "introduction":"...", "key_findings":"...", "applications":"...", "references":[...]}}
}}

If no issues, return original with empty review_summary."""
        
        try:
            response = self._call_llm(prompt)
            
            # Extract JSON
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                response = response.split("```")[1].split("```")[0].strip()
            
            reflection_data = json.loads(response)
            
            # Ensure improved_paper has proper structure
            if "improved_paper" not in reflection_data:
                reflection_data["improved_paper"] = paper_data.get("synthesized_paper", {})
            
            # Track improvements
            improvement_count = len(reflection_data.get("review_summary", []))
            self.improvement_history.append({
                "issues_count": improvement_count,
                "has_improvements": improvement_count > 0
            })
            
            if improvement_count == 0:
                self.successful_improvements.append("clean_paper")
            
            return {
                "agent": "ReflectionAgent",
                "review_summary": reflection_data.get("review_summary", []),
                "issues_count": improvement_count,
                "improved_paper": reflection_data.get("improved_paper", {}),
                "original_paper": paper_data.get("synthesized_paper", {})
            }
            
        except json.JSONDecodeError as e:
            print(f"⚠️ JSON parsing error in reflection, returning structured response")
            # Fallback: return structured response
            return {
                "agent": "ReflectionAgent",
                "review_summary": all_issues,
                "issues_count": len(all_issues),
                "improved_paper": paper_data.get("synthesized_paper", {}),
                "original_paper": paper_data.get("synthesized_paper", {})
            }
        except Exception as e:
            raise Exception(f"Reflection failed: {e}")
    
    def get_learned_preferences(self) -> Dict[str, Any]:
        """Get learned improvement preferences."""
        if not self.improvement_history:
            return {}
        
        avg_issues = sum(h["issues_count"] for h in self.improvement_history) / len(self.improvement_history)
        clean_rate = sum(1 for h in self.improvement_history if h["issues_count"] == 0) / len(self.improvement_history)
        
        return {
            "avg_issues_per_paper": avg_issues,
            "clean_paper_rate": clean_rate,
            "total_reviews": len(self.improvement_history)
        }

