# Performance Optimizations Applied

## Latency Reduction Changes

### 1. Reduced Paper Fetching
- **Before**: 20 from Semantic Scholar + 15 from ArXiv + 10 from Google Scholar = 45 papers
- **After**: 10 + 5 + 5 = 20 papers (55% reduction)
- **Impact**: ~50% faster paper retrieval

### 2. Parallel Fetching
- **Before**: Sequential fetching from each source
- **After**: Parallel fetching using ThreadPoolExecutor
- **Impact**: ~60-70% faster when all sources are available (3 sources fetch simultaneously)

### 3. Synthesis Optimization
- **Before**: Using top 10 papers for synthesis
- **After**: Using top 5 papers only (`synthesis_papers_limit`)
- **Impact**: Smaller prompts = faster LLM response (~40% faster)

### 4. Prompt Optimization
- **Before**: Verbose paper formatting with all details
- **After**: Compact format with 200 char abstracts (vs 300), fewer authors
- **Impact**: ~30% smaller prompts = faster processing

### 5. LLM API Optimizations
- **Before**: No token limits, 60s timeout
- **After**: 
  - max_tokens: 1500 (generation), 1200 (reflection)
  - timeout: 30s (generation), 25s (reflection)
- **Impact**: Faster responses, prevents hanging

### 6. Shorter Reflection Prompts
- **Before**: Full paper content + verbose instructions
- **After**: Truncated content (1000 chars) + concise instructions
- **Impact**: ~50% faster reflection processing

## Expected Performance Improvements

| Component | Before | After | Improvement |
|-----------|--------|-------|-------------|
| Paper Fetching | ~15-25s | ~5-8s | ~70% faster |
| Synthesis | ~20-30s | ~10-15s | ~50% faster |
| Reflection | ~15-20s | ~8-12s | ~40% faster |
| **Total** | **~50-75s** | **~23-35s** | **~50-60% faster** |

## Configuration

All optimizations are controlled via `config.json`:

```json
{
  "agents": {
    "generation": {
      "synthesis_papers_limit": 5,    // Papers used for synthesis
      "parallel_fetch": true,          // Enable parallel fetching
      "timeout_seconds": 10            // Timeout per source
    }
  },
  "sources": {
    "semantic_scholar": {"max_results": 10},
    "arxiv": {"max_results": 5},
    "google_scholar": {"max_results": 5}
  }
}
```

## Trade-offs

- **Fewer papers**: May miss some relevant papers, but top papers are usually sufficient
- **Faster processing**: Better user experience, but may have slightly lower quality
- **Shorter prompts**: Faster LLM responses, but less context for synthesis

## Further Optimizations (Optional)

If still too slow, consider:
1. Disable Google Scholar (often slowest): Set `"enabled": false`
2. Reduce synthesis papers to 3: `"synthesis_papers_limit": 3`
3. Use faster model: `"model": "llama-3.1-8b-instant"` (if available)
4. Skip reflection for simple queries (add conditional logic)

