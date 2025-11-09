"""
Tool 4: scan_vuln_patterns - Check for common web vulnerability patterns.
"""
import requests
import re
from typing import Dict, Any, List
from urllib.parse import urlparse, urljoin
import urllib3

# Disable SSL warnings for testing
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


# Common sensitive file patterns
SENSITIVE_FILES = [
    ".git/config",
    ".env",
    ".env.local",
    ".env.production",
    "backup.sql",
    "backup.tar.gz",
    "config.php.bak",
    "wp-config.php.bak",
    "database.sql",
    ".htaccess",
    "phpinfo.php",
    "info.php",
    "test.php",
    "admin/config.php",
    "config/database.yml",
    ".DS_Store",
    "web.config",
    "robots.txt"  # Not sensitive but useful
]


# SQL Injection patterns (safe, non-destructive)
SQLI_PATTERNS = [
    r"'.*?(or|and).*?=.*?",
    r"'.*?union.*?select",
    r"'.*?exec.*?\(",
    r"'.*?drop.*?table",
    r"'.*?insert.*?into",
    r"'.*?delete.*?from"
]


# XSS patterns
XSS_PATTERNS = [
    r"<script.*?>.*?</script>",
    r"javascript:",
    r"onerror\s*=",
    r"onload\s*=",
    r"onclick\s*="
]


def check_sensitive_files(target: str, timeout: int = 5) -> List[Dict[str, Any]]:
    """Check for exposed sensitive files."""
    findings = []
    
    # Ensure target has protocol
    if not target.startswith(("http://", "https://")):
        base_urls = [f"https://{target}", f"http://{target}"]
    else:
        base_urls = [target]
    
    for base_url in base_urls:
        for file_path in SENSITIVE_FILES:
            try:
                url = urljoin(base_url.rstrip('/') + '/', file_path)
                response = requests.get(url, timeout=timeout, allow_redirects=False, verify=False)
                
                # Check if file exists (status 200) or is accessible
                if response.status_code == 200:
                    content_length = len(response.content)
                    content_preview = response.text[:200] if response.text else ""
                    
                    # Determine if it's actually sensitive content
                    is_sensitive = False
                    if file_path in [".env", ".env.local", ".env.production"]:
                        is_sensitive = "=" in content_preview or "API" in content_preview.upper()
                    elif file_path.endswith((".sql", ".bak")):
                        is_sensitive = content_length > 0
                    elif file_path == ".git/config":
                        is_sensitive = "[core]" in content_preview or "[remote" in content_preview
                    else:
                        is_sensitive = content_length > 0
                    
                    if is_sensitive:
                        findings.append({
                            "type": "Exposed Sensitive File",
                            "file": file_path,
                            "url": url,
                            "status_code": response.status_code,
                            "content_length": content_length,
                            "severity": "High" if file_path in [".env", ".git/config", ".sql"] else "Medium"
                        })
                        break  # Found one, try next base URL
            except:
                continue
        if findings:
            break
    
    return findings


def check_url_patterns(target: str, timeout: int = 5) -> List[Dict[str, Any]]:
    """Check URL parameters for vulnerability patterns."""
    findings = []
    
    # Ensure target has protocol
    if not target.startswith(("http://", "https://")):
        base_urls = [f"https://{target}", f"http://{target}"]
    else:
        base_urls = [target]
    
    # Common URL patterns to test
    test_params = [
        "id=1",
        "user=admin",
        "page=index",
        "search=test"
    ]
    
    for base_url in base_urls:
        parsed = urlparse(base_url)
        base_path = f"{parsed.scheme}://{parsed.netloc}"
        
        for param in test_params:
            test_url = f"{base_path}?{param}"
            try:
                response = requests.get(test_url, timeout=timeout, verify=False)
                
                # Check response for SQL injection patterns
                if response.text:
                    for pattern in SQLI_PATTERNS:
                        if re.search(pattern, response.text, re.IGNORECASE):
                            findings.append({
                                "type": "Potential SQL Injection",
                                "url": test_url,
                                "pattern": pattern,
                                "severity": "High",
                                "note": "Pattern detected in response - manual verification required"
                            })
                            break
                
                # Check for XSS reflection
                if param in response.text:
                    for pattern in XSS_PATTERNS:
                        if re.search(pattern, response.text, re.IGNORECASE):
                            findings.append({
                                "type": "Potential XSS",
                                "url": test_url,
                                "pattern": pattern,
                                "severity": "High",
                                "note": "User input reflected in response - manual verification required"
                            })
                            break
            except:
                continue
        if findings:
            break
    
    return findings


def scan_vuln_patterns(target: str, timeout: int = 5) -> Dict[str, Any]:
    """
    Scan for common web vulnerability patterns.
    
    Args:
        target: Domain or URL
        timeout: Request timeout in seconds
    
    Returns:
        Standardized format: {"success": bool, "data": {}, "error": str}
    """
    try:
        result_data = {
            "target": target,
            "findings": [],
            "sensitive_files": [],
            "url_patterns": [],
            "summary": {
                "total_findings": 0,
                "high_severity": 0,
                "medium_severity": 0,
                "low_severity": 0
            }
        }
        
        # Check for sensitive files
        file_findings = check_sensitive_files(target, timeout)
        result_data["sensitive_files"] = file_findings
        result_data["findings"].extend(file_findings)
        
        # Check URL patterns
        url_findings = check_url_patterns(target, timeout)
        result_data["url_patterns"] = url_findings
        result_data["findings"].extend(url_findings)
        
        # Calculate summary
        result_data["summary"]["total_findings"] = len(result_data["findings"])
        for finding in result_data["findings"]:
            severity = finding.get("severity", "Low")
            if severity == "High":
                result_data["summary"]["high_severity"] += 1
            elif severity == "Medium":
                result_data["summary"]["medium_severity"] += 1
            else:
                result_data["summary"]["low_severity"] += 1
        
        return {
            "success": True,
            "data": result_data,
            "error": None
        }
        
    except Exception as e:
        return {
            "success": False,
            "data": {"target": target},
            "error": f"Vulnerability pattern scan error: {str(e)}"
        }

