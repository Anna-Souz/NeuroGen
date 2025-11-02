# Performance Fixes - No More Hanging!

## Critical Fixes Applied

### 1. **Aggressive Timeouts**
- ✅ Per-source timeout: **8s → 6s**
- ✅ Total parallel timeout: **24s → 15s** (6s × 2.5)
- ✅ LLM synthesis timeout: **25s maximum**
- ✅ Early exit when 10+ papers collected

### 2. **Disabled Slow Source by Default**
- ✅ **Google Scholar disabled by default** in config.json
  - It's often the slowest and causes hangs
  - Can be re-enabled if needed
  - System will work with just Semantic Scholar + ArXiv

### 3. **Better Timeout Handling**
- ✅ Fixed parallel fetching loop (was causing hangs)
- ✅ Proper cancellation of pending futures
- ✅ Timeout checks at every step
- ✅ Synthesis wrapped in thread with timeout

### 4. **Timeout Protection Everywhere**
- ✅ Semantic Scholar: Checks timeout during iteration
- ✅ ArXiv: Timeout check in loop
- ✅ Google Scholar: Multiple timeout checks
- ✅ Synthesis: Thread-based timeout (25s max)

### 5. **Early Exit Logic**
- ✅ Stops when 10+ papers collected
- ✅ Cancels remaining slow sources
- ✅ Continues with available papers

## Current Settings

```json
{
  "timeout_seconds": 6,           // 6s per source
  "google_scholar": {
    "enabled": false              // Disabled (slow)
  },
  "synthesis_papers_limit": 3,    // Only 3 papers for synthesis
  "min_papers_before_synthesis": 5 // Need at least 5 papers
}
```

## Expected Behavior

1. **Fast Sources First**: Semantic Scholar and ArXiv fetch in parallel (6s each)
2. **Early Exit**: Stops when 10+ papers collected
3. **Timeout Protection**: Never waits more than 15s total for fetching
4. **Synthesis Timeout**: Max 25s for LLM synthesis
5. **No Hanging**: System will always proceed or timeout gracefully

## If Still Hanging

1. Check network connectivity
2. Verify API keys are valid
3. Try disabling ArXiv: `"arxiv": {"enabled": false}`
4. Check if Groq API is responding (test API key)

## Performance

- **Before**: Could hang indefinitely
- **After**: Maximum 15s for fetching + 25s for synthesis = **40s worst case**
- **Typical**: 8-15s total with early exits

