# Quick Start Guide

## Prerequisites

- Python 3.8 or higher
- At least one LLM API key:
  - Anthropic API key (get one at https://console.anthropic.com/)
  - OpenAI API key (get one at https://platform.openai.com/)
  - Google API key (get one at https://makersuite.google.com/app/apikey)

## Installation

1. **Clone or navigate to the project:**
   ```bash
   cd vapt-agent
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env and add your ANTHROPIC_API_KEY
   ```

4. **Verify installation:**
   ```bash
   python -c "import anthropic; print('Anthropic SDK installed')"
   ```

## First Run

Run a simple test scan:

```bash
python src/main.py --goal "Scan example.com for web vulnerabilities"
```

This will:
1. Validate the target
2. Scan common ports
3. Analyze HTTP headers
4. Check for vulnerability patterns
5. Generate reports in `outputs/` directory

## Understanding the Output

After the scan completes, you'll see:
- **Console output**: Real-time progress and summary
- **JSON report**: Structured data in `outputs/{target}_{timestamp}.json`
- **Markdown report**: Human-readable report in `outputs/{target}_{timestamp}.md`

## Next Steps

1. Read `README.md` for detailed documentation
2. Check `USAGE_EXAMPLES.md` for more examples
3. Review `APPROACH.md` to understand the architecture
4. See `IMPROVEMENTS.md` for future enhancements

## Troubleshooting

### "No LLM provider API key found"
- Ensure `.env` file exists in project root
- Check that at least one of the following is set in `.env`:
  - `ANTHROPIC_API_KEY=your_key_here` (for Claude)
  - `OPENAI_API_KEY=your_key_here` (for GPT)
  - `GOOGLE_API_KEY=your_key_here` (for Gemini)
- The agent will auto-detect which provider to use based on available keys
- Priority: Anthropic > OpenAI > Google
- Restart your terminal after creating `.env`

### "Module not found" errors
- Ensure you're in the project root directory
- Run `pip install -r requirements.txt` again
- Check Python version: `python --version` (should be 3.8+)

### Target unreachable
- Check internet connection
- Verify target domain is correct
- Try a different target (e.g., `httpbin.org`)

## Getting Help

- Check the logs for detailed error messages
- Use `--verbose` flag for more detailed output
- Review the code comments for implementation details

