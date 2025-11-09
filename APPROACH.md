# Approach Document

## Design Decisions

### Architecture Overview

The AI-Powered VAPT Agent follows a modular, agent-based architecture with clear separation of concerns:

1. **Goal Manager**: Parses natural language goals and extracts targets/scan types
2. **Planner**: Creates initial execution plans based on goals
3. **Tool Registry**: Centralized tool management with standardized interfaces
4. **Executor**: Orchestrates the reasoning loop and tool execution
5. **Memory Store**: Maintains context and findings across the session
6. **LLM Reasoner**: Uses Claude API for intelligent decision-making
7. **Reporter**: Generates structured JSON and Markdown reports

### Key Design Principles

#### 1. Modularity
- Each component is independently testable
- Tools follow a standardized interface: `{"success": bool, "data": {}, "error": str}`
- Easy to add new tools without modifying core logic

#### 2. Safety First
- All scanning is non-destructive
- No actual exploits attempted
- Safe payloads only (pattern detection, not exploitation)
- Target validation before scanning

#### 3. Reasoning Transparency
- Every LLM decision is logged with justification
- Execution history tracks all steps
- Reports include reasoning traces

#### 4. Error Handling
- All tool calls wrapped in try-except
- Graceful degradation (fallback reasoning if LLM fails)
- Comprehensive error messages

#### 5. Extensibility
- Tool registry allows dynamic tool discovery
- Planner can be extended for adaptive planning (Phase 2)
- Memory store can be extended with persistence (Phase 3)

## Implementation Details

### Reasoning Loop

The core reasoning loop follows this pattern:

```
1. Analyze current state (context + findings)
2. Use LLM to determine next action
3. Execute selected tool
4. Store results in memory
5. Extract findings from results
6. Repeat until goal complete
```

### LLM Integration

- **Model**: Claude 3.5 Sonnet (latest stable)
- **Prompting Strategy**: Structured prompts with context summary
- **Fallback**: Rule-based reasoning if LLM fails
- **Cost Optimization**: Context summarization to reduce token usage

### Tool Design

Each tool:
- Returns standardized format
- Handles errors gracefully
- Uses timeouts to prevent hanging
- Provides detailed results for analysis

### Memory Management

- In-memory storage (Phase 1)
- Structured context for LLM reasoning
- Execution history for transparency
- Findings aggregation

## Trade-offs

### Current Limitations (Phase 1)

1. **Sequential Execution**: Tools run one at a time (Phase 2 will add parallelization)
2. **No Persistence**: Memory is session-only (Phase 3 will add SQLite)
3. **Simple Planning**: Static plan creation (Phase 2 will add adaptive planning)
4. **Limited CVE Intelligence**: No CVE database integration (Phase 2)

### Why These Choices?

- **Sequential**: Simpler to debug and reason about
- **In-Memory**: Faster development, easier testing
- **Static Planning**: Reliable baseline before adding complexity
- **No CVE**: Focus on core reasoning first

## Adaptive Planning Logic

The agent implements intelligent adaptive planning that modifies the scan sequence based on discoveries:

1. **Target Validation Check**: If `validate_target` fails, the agent immediately stops and generates a report. This prevents wasting resources on invalid targets.

2. **Web Port Detection**: After port scanning, the agent checks if ports 80 (HTTP) or 443 (HTTPS) are open. If not:
   - Skips `analyze_headers` (no web server to analyze)
   - Skips `scan_vuln_patterns` (no web application to test)

3. **Transparency**: All skipped steps are logged with clear reasoning:
   ```
   [Reasoner] Adaptive decision: Skipping analyze_headers (no web ports open)
   ```

4. **Context Awareness**: The adaptive logic uses the current scan context to make decisions, ensuring efficient resource usage.

## LLM Summary Integration

Each security finding in the report includes an AI-generated summary:

1. **Generation Process**: After collecting tool results, the reporter uses the selected LLM to generate 1-2 sentence summaries for each finding.

2. **Prompt Design**: 
   ```
   Summarize the following security finding in 1-2 sentences for a non-technical reader:
   {finding_json}
   ```

3. **Integration**: Summaries appear in the Markdown report under each finding, making reports accessible to non-technical stakeholders.

4. **Fallback**: If LLM generation fails, the report still includes the technical description.

## Future Enhancements

### Phase 2
- Parallel tool execution (asyncio)
- Enhanced dynamic plan adaptation with more rules
- CVE database integration
- Self-healing error recovery

### Phase 3
- Multi-agent collaboration
- Enhanced SQLite persistence with trend analysis
- Risk correlation reasoning
- Long-term memory with ML-based insights

## Testing Strategy

1. **Unit Tests**: Each tool independently
2. **Integration Tests**: Full reasoning loop
3. **Mock Tests**: Simulated LLM responses
4. **Safe Targets**: Test domains only

## Security Considerations

- Only non-destructive scanning
- Respects rate limits
- No credential storage
- Input validation on all targets
- Safe payloads only

