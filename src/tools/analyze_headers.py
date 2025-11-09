"""
Tool 3: analyze_headers - Analyze HTTP/HTTPS headers for security issues.
"""
import requests
from typing import Dict, Any, List
from urllib.parse import urlparse


# Security headers to check
SECURITY_HEADERS = {
    "Strict-Transport-Security": {
        "name": "HSTS",
        "description": "HTTP Strict Transport Security",
        "severity": "High"
    },
    "X-Frame-Options": {
        "name": "X-Frame-Options",
        "description": "Clickjacking protection",
        "severity": "Medium"
    },
    "X-Content-Type-Options": {
        "name": "X-Content-Type-Options",
        "description": "MIME type sniffing protection",
        "severity": "Medium"
    },
    "Content-Security-Policy": {
        "name": "CSP",
        "description": "Content Security Policy",
        "severity": "High"
    },
    "X-XSS-Protection": {
        "name": "X-XSS-Protection",
        "description": "XSS filter (legacy)",
        "severity": "Low"
    },
    "Referrer-Policy": {
        "name": "Referrer-Policy",
        "description": "Referrer information control",
        "severity": "Low"
    },
    "Permissions-Policy": {
        "name": "Permissions-Policy",
        "description": "Feature policy control",
        "severity": "Medium"
    }
}


def analyze_headers(target: str, timeout: int = 10) -> Dict[str, Any]:
    """
    Analyze HTTP/HTTPS headers for security issues.
    
    Args:
        target: Domain or URL
        timeout: Request timeout in seconds
    
    Returns:
        Standardized format: {"success": bool, "data": {}, "error": str}
    """
    try:
        # Ensure target has protocol
        if not target.startswith(("http://", "https://")):
            # Try HTTPS first, fallback to HTTP
            urls_to_try = [f"https://{target}", f"http://{target}"]
        else:
            urls_to_try = [target]
        
        result_data = {
            "target": target,
            "url_analyzed": None,
            "status_code": None,
            "headers": {},
            "security_headers": {
                "present": [],
                "missing": [],
                "issues": []
            },
            "server_info": {},
            "information_disclosure": []
        }
        
        response = None
        for url in urls_to_try:
            try:
                response = requests.get(url, timeout=timeout, allow_redirects=True, verify=False)
                result_data["url_analyzed"] = response.url
                result_data["status_code"] = response.status_code
                result_data["headers"] = dict(response.headers)
                break
            except requests.exceptions.SSLError:
                # Try HTTP if HTTPS fails
                if url.startswith("https://"):
                    continue
            except requests.exceptions.RequestException:
                continue
        
        if response is None:
            return {
                "success": False,
                "data": result_data,
                "error": "Could not connect to target"
            }
        
        # Analyze security headers
        headers_lower = {k.lower(): v for k, v in response.headers.items()}
        
        for header_name, header_info in SECURITY_HEADERS.items():
            header_lower = header_name.lower()
            if header_lower in headers_lower:
                result_data["security_headers"]["present"].append({
                    "header": header_name,
                    "value": headers_lower[header_lower],
                    "severity": header_info["severity"],
                    "description": header_info["description"]
                })
            else:
                result_data["security_headers"]["missing"].append({
                    "header": header_name,
                    "severity": header_info["severity"],
                    "description": header_info["description"]
                })
        
        # Check for information disclosure
        server_header = headers_lower.get("server", "")
        if server_header:
            result_data["server_info"]["server_header"] = server_header
            result_data["information_disclosure"].append({
                "type": "Server Information",
                "details": server_header,
                "severity": "Low"
            })
        
        x_powered_by = headers_lower.get("x-powered-by", "")
        if x_powered_by:
            result_data["server_info"]["x_powered_by"] = x_powered_by
            result_data["information_disclosure"].append({
                "type": "Framework/Technology",
                "details": x_powered_by,
                "severity": "Low"
            })
        
        # Check HSTS configuration
        hsts = headers_lower.get("strict-transport-security", "")
        if hsts:
            if "max-age" not in hsts.lower():
                result_data["security_headers"]["issues"].append({
                    "header": "Strict-Transport-Security",
                    "issue": "Missing max-age directive",
                    "severity": "Medium"
                })
        
        # Check X-Frame-Options value
        xfo = headers_lower.get("x-frame-options", "")
        if xfo:
            valid_values = ["deny", "sameorigin"]
            if xfo.lower() not in valid_values:
                result_data["security_headers"]["issues"].append({
                    "header": "X-Frame-Options",
                    "issue": f"Non-standard value: {xfo}",
                    "severity": "Low"
                })
        
        return {
            "success": True,
            "data": result_data,
            "error": None
        }
        
    except Exception as e:
        return {
            "success": False,
            "data": {"target": target},
            "error": f"Header analysis error: {str(e)}"
        }

