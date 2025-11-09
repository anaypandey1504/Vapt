"""
Tool 2: scan_ports - Scan common ports and detect services.
"""
import socket
from typing import Dict, Any, List
import concurrent.futures
import time


# Common ports to scan
COMMON_PORTS = {
    21: "FTP",
    22: "SSH",
    23: "Telnet",
    25: "SMTP",
    53: "DNS",
    80: "HTTP",
    110: "POP3",
    143: "IMAP",
    443: "HTTPS",
    3306: "MySQL",
    3389: "RDP",
    5432: "PostgreSQL",
    8080: "HTTP-Proxy",
    8443: "HTTPS-Alt"
}


def scan_port(host: str, port: int, timeout: float = 1.0) -> Dict[str, Any]:
    """Scan a single port."""
    result = {
        "port": port,
        "is_open": False,
        "service": COMMON_PORTS.get(port, "Unknown"),
        "banner": None
    }
    
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result_code = sock.connect_ex((host, port))
        sock.close()
        
        if result_code == 0:
            result["is_open"] = True
            # Try to grab banner
            try:
                banner_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                banner_sock.settimeout(timeout)
                banner_sock.connect((host, port))
                banner_sock.settimeout(0.5)
                try:
                    banner = banner_sock.recv(1024).decode('utf-8', errors='ignore').strip()
                    if banner:
                        result["banner"] = banner[:100]  # Limit banner length
                except:
                    pass
                banner_sock.close()
            except:
                pass
        
    except Exception as e:
        result["error"] = str(e)
    
    return result


def scan_ports(target: str, ports: List[int] = None, timeout: float = 1.0, max_workers: int = 10) -> Dict[str, Any]:
    """
    Scan common ports on target.
    
    Args:
        target: Domain or IP address
        ports: List of ports to scan (defaults to common ports)
        timeout: Timeout per port in seconds
        max_workers: Maximum concurrent port scans
    
    Returns:
        Standardized format: {"success": bool, "data": {}, "error": str}
    """
    try:
        # Resolve target to IP if needed
        try:
            ip = socket.gethostbyname(target)
        except socket.gaierror:
            return {
                "success": False,
                "data": {},
                "error": f"Could not resolve {target} to IP address"
            }
        
        if ports is None:
            ports = list(COMMON_PORTS.keys())
        
        result_data = {
            "target": target,
            "ip": ip,
            "ports_scanned": len(ports),
            "open_ports": [],
            "closed_ports": [],
            "scan_duration": 0
        }
        
        start_time = time.time()
        
        # Scan ports concurrently
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_port = {executor.submit(scan_port, ip, port, timeout): port for port in ports}
            
            for future in concurrent.futures.as_completed(future_to_port):
                port_result = future.result()
                if port_result["is_open"]:
                    result_data["open_ports"].append(port_result)
                else:
                    result_data["closed_ports"].append(port_result["port"])
        
        result_data["scan_duration"] = round(time.time() - start_time, 2)
        result_data["open_ports_count"] = len(result_data["open_ports"])
        
        return {
            "success": True,
            "data": result_data,
            "error": None
        }
        
    except Exception as e:
        return {
            "success": False,
            "data": {"target": target},
            "error": f"Port scan error: {str(e)}"
        }

