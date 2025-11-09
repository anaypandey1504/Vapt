"""
Tool 1: validate_target - Validate domain/IP address and perform DNS resolution.
"""
import socket
import ipaddress
import re
from typing import Dict, Any
import requests
from urllib.parse import urlparse


def validate_target(target: str, timeout: int = 10) -> Dict[str, Any]:
    """
    Validate target domain/IP address format and check reachability.
    
    Args:
        target: Domain name or IP address
        timeout: Connection timeout in seconds
    
    Returns:
        Standardized format: {"success": bool, "data": {}, "error": str}
    """
    try:
        # Clean target (remove http://, https://, trailing slashes)
        cleaned_target = target.strip()
        if cleaned_target.startswith(("http://", "https://")):
            parsed = urlparse(cleaned_target)
            cleaned_target = parsed.netloc or parsed.path.split('/')[0]
        cleaned_target = cleaned_target.rstrip('/')
        
        result_data = {
            "target": cleaned_target,
            "is_valid": False,
            "target_type": None,
            "ip_addresses": [],
            "is_reachable": False,
            "reachability_details": {}
        }
        
        # Check if it's an IP address
        try:
            ip = ipaddress.ip_address(cleaned_target)
            result_data["target_type"] = "ip"
            result_data["ip_addresses"] = [str(ip)]
            result_data["is_valid"] = True
        except ValueError:
            # Not an IP, check if it's a valid domain
            domain_pattern = re.compile(
                r'^([a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$'
            )
            if domain_pattern.match(cleaned_target):
                result_data["target_type"] = "domain"
                result_data["is_valid"] = True
                
                # Perform DNS resolution
                try:
                    ip_addresses = socket.gethostbyname_ex(cleaned_target)[2]
                    result_data["ip_addresses"] = ip_addresses
                except socket.gaierror as e:
                    return {
                        "success": False,
                        "data": result_data,
                        "error": f"DNS resolution failed: {str(e)}"
                    }
            else:
                return {
                    "success": False,
                    "data": result_data,
                    "error": "Invalid target format. Must be a valid domain or IP address."
                }
        
        # Check reachability (try HTTP/HTTPS)
        if result_data["is_valid"]:
            for protocol in ["https", "http"]:
                try:
                    url = f"{protocol}://{cleaned_target}"
                    response = requests.get(url, timeout=timeout, allow_redirects=True)
                    result_data["is_reachable"] = True
                    result_data["reachability_details"][protocol] = {
                        "status_code": response.status_code,
                        "accessible": True
                    }
                    break  # If one works, we're good
                except requests.exceptions.RequestException:
                    result_data["reachability_details"][protocol] = {
                        "accessible": False
                    }
        
        return {
            "success": True,
            "data": result_data,
            "error": None
        }
        
    except Exception as e:
        return {
            "success": False,
            "data": {"target": target},
            "error": f"Validation error: {str(e)}"
        }

