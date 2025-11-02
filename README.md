# NeuroGen AI Research System

A self-learning, evolving AI research engine that autonomously searches, synthesizes, and ranks academic papers with continuous improvement capabilities.

## 🎯 Features

- **6 Autonomous AI Agents**: Generation, Reflection, Ranking, Proximity, Evaluation, and Orchestrator
- **Real Paper Retrieval**: Semantic Scholar, ArXiv, Google Scholar via SerpAPI
- **Self-Learning**: Agents evolve over time based on feedback and metrics
- **Memory-Aware**: Personalizes results based on user query history
- **No Hallucinations**: Only uses real references with verifiable links
- **Structured Outputs**: JSON-formatted research summaries with scoring

## 🏗️ System Architecture

### Agents Overview

1. **Generation Agent** - Fetches real papers and synthesizes structured mini-papers
2. **Reflection Agent** - Reviews and improves paper quality
3. **Ranking Agent** - Multi-factor relevance scoring (BM25 + source credibility + reflection)
4. **Proximity Agent** - Memory & context using embeddings and vector search
5. **Evaluation Agent** - Tracks metrics and optimizes agent behavior
6. **Orchestrator** - Coordinates all agents in the pipeline

## 🚀 Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API Keys

Copy `.env.example` to `.env` and add your API keys:

```bash
cp .env.example .env
# Edit .env with your API keys
```

Required keys:
- `GROQ_API_KEY` - For LLM inference (Llama 3.3-70B)
- `SERPAPI_API_KEY` - For Google Scholar searches

Optional keys:
- `OPENAI_API_KEY` - Alternative LLM provider
- `ANTHROPIC_API_KEY` - Claude API
- `GOOGLE_API_KEY` - Gemini API

### 3. Run the System

**CLI Mode:**
```bash
python main.py
```

**Python API:**
```python
from orchestrator import Orchestrator
import os

orchestrator = Orchestrator(
    serpapi_key=os.getenv("SERPAPI_API_KEY"),
    groq_key=os.getenv("GROQ_API_KEY")
)

results = orchestrator.run_query("AI Personalized Learning Agents")
```

## 📊 Output Format

The system returns ranked papers with:

- **Structured mini-papers** with Title, Abstract, Introduction, Key Findings, Applications, References
- **Multi-factor scores**: BM25 relevance, source credibility, reflection quality
- **Real references** with valid DOIs and links
- **Learning metrics** showing system evolution

## 🧠 Learning & Evolution

- **Proximity Agent** remembers user preferences and query patterns
- **Evaluation Agent** tracks performance metrics and auto-tunes hyperparameters
- **Ranking Agent** adjusts weights based on historical success patterns
- **Reflection Agent** learns which improvements increase user satisfaction

## 📁 Project Structure

```
neurogen/
├── agents/
│   ├── generation_agent.py
│   ├── reflection_agent.py
│   ├── ranking_agent.py
│   ├── proximity_agent.py
│   ├── evaluation_agent.py
│   └── base_agent.py
├── orchestrator.py
├── storage.py
├── main.py
├── config.json
├── requirements.txt
└── README.md
```

## 🔧 Configuration

Edit `config.json` to customize:
- Agent parameters (models, temperatures, weights)
- Source limits (max papers per source)
- Memory settings (embedding model, similarity threshold)
- Evaluation settings (metrics window, auto-tuning)

## ⚠️ Important Notes

- All agents are **real AI agents** with learning capabilities
- **No hallucinations** - only real references with valid links
- System **evolves autonomously** through feedback loops
- Requires API keys for full functionality

## 📝 License

MIT License - See LICENSE file for details

