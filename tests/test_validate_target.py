"""
Unit tests for validate_target tool.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tools.validate_target import validate_target


def test_validate_domain():
    """Test domain validation."""
    result = validate_target("example.com")
    assert result["success"] == True
    assert result["data"]["target_type"] == "domain"
    assert result["data"]["is_valid"] == True
    print("✓ Domain validation test passed")


def test_validate_ip():
    """Test IP address validation."""
    result = validate_target("8.8.8.8")
    assert result["success"] == True
    assert result["data"]["target_type"] == "ip"
    assert result["data"]["is_valid"] == True
    print("✓ IP validation test passed")


def test_validate_invalid():
    """Test invalid target."""
    result = validate_target("not-a-valid-target-12345")
    assert result["success"] == False or result["data"]["is_valid"] == False
    print("✓ Invalid target test passed")


if __name__ == "__main__":
    print("Running validate_target tests...")
    test_validate_domain()
    test_validate_ip()
    test_validate_invalid()
    print("All tests passed!")

