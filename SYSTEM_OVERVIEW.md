# NeuroGen AI Research System - Technical Overview

## Architecture

The system consists of 6 autonomous AI agents working in a coordinated pipeline:

### 1. Generation Agent (Active Researcher Agent)

**Purpose:** Fetch real academic papers and synthesize structured mini-papers.

**Capabilities:**
- Retrieves papers from Semantic Scholar, ArXiv, and Google Scholar (via SerpAPI)
- Extracts full metadata: title, abstract, authors, year, venue, DOI, link
- Synthesizes structured JSON papers with Title, Abstract, Introduction, Key Findings, Applications, References
- Only uses information from retrieved papers (no hallucinations)

**Learning:**
- Tracks successful query patterns
- Learns which venues and authors are most relevant
- Adapts synthesis style based on feedback

**Technologies:**
- `semanticscholar` Python library
- `arxiv` Python library  
- `serpapi` (google-search-results) for Google Scholar
- Groq Llama 3.3-70B for synthesis

### 2. Reflection Agent (Academic Reviewer Agent)

**Purpose:** Critically review and improve generated papers.

**Capabilities:**
- Checks structural completeness (all required sections)
- Validates factual consistency with source papers
- Verifies reference validity (all links must match sources)
- Generates improved versions when issues are detected

**Learning:**
- Tracks which improvements increase user satisfaction
- Learns common structural issues to detect faster
- Adjusts review strictness based on historical patterns

**Technologies:**
- Groq Llama 3.3-70B (temperature=0.3 for deterministic reviews)
- JSON structured outputs

### 3. Ranking Agent (Evaluator Agent)

**Purpose:** Rank papers by multi-factor relevance scoring.

**Scoring Factors:**
1. **BM25 Relevance** (weight: 0.5, learnable)
   - Query-document term frequency
   - Inverse document frequency
   - Document length normalization

2. **Source Credibility** (weight: 0.3, learnable)
   - Source type (Semantic Scholar > ArXiv > Google Scholar)
   - Link validity
   - DOI presence
   - Source diversity bonus

3. **Reflection Penalty** (scale: 0.5, learnable)
   - Penalty for each structural/quality issue detected
   - Encourages high-quality synthesis

**Learning:**
- Dynamically adjusts weights based on Evaluation Agent feedback
- Learns optimal balance between factors over time

**Technologies:**
- Python BM25 implementation
- Dynamic weight optimization

### 4. Proximity Agent (Memory & Context Agent)

**Purpose:** Personalize system by remembering user queries and preferences.

**Capabilities:**
- Vectorizes queries using sentence-transformers embeddings
- Stores in FAISS for fast similarity search
- Retrieves top-K similar past queries to enrich context
- Builds user profile (domains, preferred venues, paper types)

**Learning:**
- Continuously refines user profile
- Enhances generation and reflection based on historical success
- Adapts similarity thresholds based on relevance feedback

**Technologies:**
- `sentence-transformers` (all-MiniLM-L6-v2)
- `faiss-cpu` for vector similarity search
- SQLite for persistence

### 5. Evaluation Agent (Self-Learning Optimizer)

**Purpose:** Track performance and adapt agent behavior over time.

**Capabilities:**
- Logs metrics per query (scores, penalties, source validity)
- Analyzes trends and detects weaknesses
- Auto-tunes hyperparameters:
  - BM25 weight
  - Reflection penalty scale
  - Source weight
  - Retrieval counts
- Generates periodic evaluation reports

**Learning:**
- Enables entire system to evolve autonomously
- Uses rolling metrics windows for trend analysis
- Suggests parameter adjustments based on performance

**Technologies:**
- pandas + NumPy for metrics analysis
- SQLite for metrics storage
- Automated hyperparameter tuning

### 6. Orchestrator (Central Controller)

**Purpose:** Coordinate all agents and ensure smooth end-to-end execution.

**Pipeline:**
1. Accept user query
2. Proximity Agent → get context from similar queries
3. Generation Agent → fetch papers and synthesize
4. Reflection Agent → review and improve
5. Ranking Agent → compute relevance scores
6. Evaluation Agent → track metrics and optimize
7. Save to database
8. Return ranked results

**Features:**
- Error handling and graceful degradation
- Verbose/logging modes
- Interactive CLI and single-query modes
- JSON output export

## Data Flow

```
User Query
    ↓
Proximity Agent (retrieve similar queries, build context)
    ↓
Generation Agent (fetch papers from 3 sources, synthesize)
    ↓
Storage (save papers to DB)
    ↓
Reflection Agent (review structure, validate references)
    ↓
Ranking Agent (BM25 + source + reflection scoring)
    ↓
Evaluation Agent (track metrics, optimize parameters)
    ↓
Storage (save rankings, metrics, reflections)
    ↓
Return Ranked Papers
```

## Learning & Evolution

The system learns at multiple levels:

1. **Generation Agent**: Learns which sources/venues work best for different query types
2. **Reflection Agent**: Learns which improvements matter most for user satisfaction
3. **Ranking Agent**: Adjusts weights based on what produces high-scoring results
4. **Proximity Agent**: Builds personalized user profile over time
5. **Evaluation Agent**: Continuously optimizes all agent parameters

## Storage Schema

**SQLite Database (`neurogen.db`):**

- `queries`: Query history with timestamps
- `papers`: Retrieved papers with full metadata
- `rankings`: Scoring results per paper
- `metrics`: Performance metrics per query
- `reflections`: Review feedback and issues

## Configuration

All agent parameters are configurable via `config.json`:

- Model selection and temperatures
- Source limits (max papers per source)
- Ranking weights (learnable but with defaults)
- Memory settings (embedding model, similarity threshold)
- Evaluation settings (metrics window, auto-tuning)

## Key Principles

1. **No Hallucinations**: Only uses real references from retrieved papers
2. **Factual Accuracy**: All links, DOIs, and metadata must be verifiable
3. **Self-Learning**: System improves autonomously from feedback
4. **Modular Design**: Each agent is independently testable and upgradable
5. **Structured Outputs**: JSON format with clear reasoning and scoring

## Performance Characteristics

- **Query Time**: ~30-60 seconds per query (depends on API rates)
- **Database Size**: Grows with usage (queries, papers stored)
- **Memory Usage**: Moderate (embeddings loaded in memory, FAISS index)
- **Scalability**: Handles hundreds of queries efficiently

## Future Enhancements

- Multi-agent collaboration (agents can query each other)
- User feedback integration (explicit ratings improve learning)
- Advanced retrieval (semantic search, query expansion)
- Real-time streaming of paper results
- Web dashboard for visualization

