# Usage Examples

## Basic Usage

### 1. Simple Web Vulnerability Scan

```bash
python src/main.py --goal "Scan example.com for web vulnerabilities"
```

**Expected Output:**
```
[Agent] Received goal: Scan example.com for web vulnerabilities
[Goal Manager] Target: example.com
[Goal Manager] Scan types: web, ports, headers, vulnerabilities
[Tool Registry] Registered 5 tools
[Reasoner] LLM Reasoner initialized
[Planner] Created initial plan with 5 steps
[Executor] Starting reasoning loop...
[Executor] Iteration 1
[Reasoner] Determining next action...
[Reasoner] Decision: validate_target - First step: validate the target
[Executor] Executing: validate_target with params: {'target': 'example.com'}
...
[Reporter] Generating reports...
Scan Complete!
JSON Report: outputs/example_com_20250108_143022.json
Markdown Report: outputs/example_com_20250108_143022.md
```

### 2. Port Scan Only

```bash
python src/main.py --goal "Scan 192.168.1.1 for open ports"
```

### 3. Security Headers Analysis

```bash
python src/main.py --goal "Analyze security headers for https://example.com"
```

### 4. Comprehensive Assessment

```bash
python src/main.py --goal "Perform full security assessment of example.com including port scan and vulnerability patterns"
```

## Advanced Usage

### Verbose Logging

```bash
python src/main.py --goal "Scan example.com" --verbose
```

### Custom Output Directory

```bash
python src/main.py --goal "Scan example.com" --output-dir ./reports
```

## Example Report Output

### JSON Report Structure

```json
{
  "metadata": {
    "generated_at": "2025-01-08T14:30:22",
    "target": "example.com",
    "goal": "Scan example.com for web vulnerabilities",
    "scan_duration": "0:05:23"
  },
  "summary": {
    "total_findings": 8,
    "by_severity": {
      "Critical": 0,
      "High": 2,
      "Medium": 4,
      "Low": 2
    },
    "tools_executed": [
      "validate_target",
      "scan_ports",
      "analyze_headers",
      "scan_vuln_patterns"
    ]
  },
  "findings": [
    {
      "tool": "analyze_headers",
      "type": "Missing Security Header",
      "severity": "High",
      "description": "Missing security header: Strict-Transport-Security",
      "details": {
        "header": "Strict-Transport-Security",
        "severity": "High",
        "description": "HTTP Strict Transport Security"
      }
    }
  ]
}
```

### Markdown Report Sections

1. **Executive Summary**: High-level overview with severity breakdown
2. **Detailed Findings**: Grouped by severity with remediation suggestions
3. **Execution Summary**: Step-by-step execution log
4. **Tool Results Summary**: Summary of each tool's results

## Testing

### Run Unit Tests

```bash
python tests/test_validate_target.py
```

### Test with Safe Target

Always test with targets you own or have permission to scan:

```bash
python src/main.py --goal "Scan httpbin.org for web vulnerabilities"
```

## Troubleshooting

### API Key Not Found

If you see:
```
[Reasoner] Failed to initialize: ANTHROPIC_API_KEY not found
```

**Solution**: Create a `.env` file with:
```
ANTHROPIC_API_KEY=your_api_key_here
```

### Target Unreachable

If target validation fails:
- Check internet connection
- Verify target domain/IP is correct
- Ensure target is publicly accessible
- Check firewall settings

### Timeout Errors

If scans timeout:
- Increase timeout in `.env`: `DEFAULT_TIMEOUT=20`
- Check target responsiveness
- Verify network connectivity

## Best Practices

1. **Always get permission** before scanning targets
2. **Use safe targets** for testing (httpbin.org, example.com)
3. **Review findings** carefully - some may be false positives
4. **Respect rate limits** - don't overwhelm targets
5. **Keep API keys secure** - never commit `.env` files

