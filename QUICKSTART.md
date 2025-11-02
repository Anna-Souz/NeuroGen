# Quick Start Guide

## Installation

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up API keys:**
   
   Create a `.env` file in the project root:
   ```bash
   GROQ_API_KEY=your_groq_api_key_here
   SERPAPI_API_KEY=your_serpapi_key_here
   ```
   
   You can get API keys from:
   - **Groq**: https://console.groq.com/ (for Llama 3.3-70B)
   - **SerpAPI**: https://serpapi.com/ (for Google Scholar)

## Usage

### Single Query Mode

```bash
python main.py "AI Personalized Learning Agents"
```

### Interactive Mode

```bash
python main.py --interactive
```

Or simply:
```bash
python main.py
```

### Save Results to File

```bash
python main.py "your query" --output results.json
```

## Example Output

```
=== NeuroGen AI Research System ===
Query: "AI Personalized Learning Agents"
============================================================

🧠 Proximity Agent: Retrieving context from memory...

📚 Generation Agent: Fetching papers and synthesizing...
   ✅ Sources Fetched:
      - Semantic Scholar: 18 papers
      - ArXiv: 12 papers
      - Google Scholar: 8 papers
   Total: 35 unique papers

🔍 Reflection Agent: Reviewing and improving papers...
   ✅ No structural issues detected

📊 Ranking Agent: Computing relevance scores...
   Top Score: 8.45
      - BM25: 6.20
      - Source: 2.00
      - Reflection Penalty: 0.25

📈 Evaluation Agent: Analyzing performance...
   ✅ System performing well, no optimizations needed

============================================================
✅ Pipeline completed successfully!
============================================================

📑 Top Ranked Papers:

1️⃣ Agent4Edu: Generating Learner Response Data (Score: 8.45)
2️⃣ AI Agents for Personalized Adaptive Learning (Score: 8.10)
3️⃣ Reinforcement-based Personalization for AI Tutors (Score: 7.95)
```

## Configuration

Edit `config.json` to customize:
- Agent models and temperatures
- Source limits (max papers per source)
- Ranking weights (BM25, reflection penalty, source score)
- Memory settings (embedding model, similarity threshold)

## Database

The system automatically creates `neurogen.db` to store:
- Query history
- Retrieved papers
- Rankings and metrics
- Reflection feedback

This enables learning and personalization over time.

## Troubleshooting

**"GROQ_API_KEY is required"**
- Make sure you have a `.env` file with your Groq API key

**"No papers retrieved from any source"**
- Check your internet connection
- Verify API keys are correct
- Some sources may be rate-limited (try again later)

**Import errors**
- Make sure all dependencies are installed: `pip install -r requirements.txt`
- Check Python version (3.10+ recommended)

## Next Steps

- Try different queries to see the system learn and adapt
- Check the database to see stored queries and metrics
- Adjust `config.json` to fine-tune agent behavior
- Monitor evaluation reports for system performance insights

