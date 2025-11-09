# Multi-Provider LLM Support

## Overview

The VAPT Agent now supports multiple LLM providers for reasoning and decision-making:
- **Anthropic Claude** (Claude 3.5 Sonnet)
- **OpenAI GPT** (GPT-4 Turbo)
- **Google Gemini** (Gemini Pro)

## Auto-Detection

The agent automatically detects which provider to use based on available API keys in your `.env` file. Priority order:
1. **Anthropic** (if `ANTHROPIC_API_KEY` is set)
2. **OpenAI** (if `OPENAI_API_KEY` is set)
3. **Google** (if `GOOGLE_API_KEY` is set)

## Configuration

### Option 1: Auto-Detection (Recommended)
Simply add at least one API key to your `.env` file:

```env
# Use Claude (priority 1)
ANTHROPIC_API_KEY=your_anthropic_key_here

# OR use OpenAI (priority 2)
OPENAI_API_KEY=your_openai_key_here

# OR use Google (priority 3)
GOOGLE_API_KEY=your_google_key_here
```

The agent will automatically use the first available provider.

### Option 2: Manual Selection
You can also specify the provider programmatically:

```python
from agent.reasoner import LLMReasoner

# Use Anthropic
reasoner = LLMReasoner(provider="anthropic")

# Use OpenAI
reasoner = LLMReasoner(provider="openai")

# Use Google
reasoner = LLMReasoner(provider="google")
```

## Models Used

- **Anthropic**: `claude-3-5-sonnet-20241022`
- **OpenAI**: `gpt-4-turbo-preview`
- **Google**: `gemini-pro`

## Installation

All required packages are included in `requirements.txt`:
- `anthropic>=0.18.0`
- `openai>=1.0.0`
- `google-generativeai>=0.3.0`

Install with:
```bash
pip install -r requirements.txt
```

## Features

All providers support the same functionality:
- ✅ Goal reasoning and next action determination
- ✅ Severity assessment
- ✅ Remediation suggestion generation

The agent abstracts away provider differences, so you can switch providers without changing your code.

## Error Handling

If a provider fails:
1. The agent will fall back to rule-based reasoning
2. Error messages will indicate which provider failed
3. You can switch to a different provider by updating your `.env` file

## Benefits

1. **Flexibility**: Use whichever provider you have access to
2. **Cost Optimization**: Choose the most cost-effective provider
3. **Reliability**: Fallback options if one provider is unavailable
4. **Future-Proof**: Easy to add more providers

## Example Usage

```bash
# With Anthropic API key
ANTHROPIC_API_KEY=sk-ant-... python src/main.py --goal "Scan example.com"

# With OpenAI API key
OPENAI_API_KEY=sk-... python src/main.py --goal "Scan example.com"

# With Google API key
GOOGLE_API_KEY=AIza... python src/main.py --goal "Scan example.com"
```

## Troubleshooting

### "No LLM provider API key found"
- Ensure at least one API key is set in `.env`
- Check that the key is valid and not expired
- Verify the package for your provider is installed

### "Provider package not installed"
- Run `pip install -r requirements.txt`
- Or install specific package: `pip install anthropic` or `pip install openai` or `pip install google-generativeai`

### Provider-specific errors
- Check API key validity
- Verify API quotas/limits
- Review provider-specific error messages

