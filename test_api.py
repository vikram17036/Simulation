"""Test cases for Property Management Agent API."""

import requests
import json
from typing import Dict, Any


BASE_URL = "http://localhost:8000"


def print_test_result(test_name: str, passed: bool, details: str = ""):
    """Print test result in a formatted way."""
    status = "✅ PASSED" if passed else "❌ FAILED"
    print(f"{status}: {test_name}")
    if details:
        print(f"   {details}")
    print()


def test_health_check():
    """Test the health check endpoint."""
    test_name = "Health Check"
    try:
        response = requests.get(f"{BASE_URL}/health")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert data["status"] == "healthy", "Status should be healthy"
        assert "timestamp" in data, "Should have timestamp"
        assert "version" in data, "Should have version"
        print_test_result(test_name, True, f"Status: {data['status']}, Version: {data['version']}")
        return True
    except Exception as e:
        print_test_result(test_name, False, str(e))
        return False


def test_booking_request_available():
    """Test booking request that results in available booking."""
    test_name = "Booking Request - Available"
    try:
        payload = {"message": "I would like to book a viewing for next week"}
        response = requests.post(f"{BASE_URL}/run", json=payload)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        
        assert "output" in data, "Should have output"
        assert "logs" in data, "Should have logs"
        assert "state_transitions" in data, "Should have state_transitions"
        assert "final_state" in data, "Should have final_state"
        assert data["final_state"]["intent"] == "booking", "Intent should be booking"
        assert data["final_state"]["current_node"] == "booking_handler", "Should be in booking_handler"
        
        # Check logs contain booking handler
        booking_logs = [log for log in data["logs"] if log["node"] == "booking_handler"]
        assert len(booking_logs) > 0, "Should have booking_handler logs"
        
        print_test_result(
            test_name, 
            True, 
            f"Intent: {data['final_state']['intent']}, Status: {data['final_state']['metadata'].get('booking_status', 'N/A')}"
        )
        return True
    except Exception as e:
        print_test_result(test_name, False, str(e))
        return False


def test_booking_request_unavailable():
    """Test booking request that results in unavailable booking."""
    test_name = "Booking Request - Unavailable"
    try:
        payload = {"message": "I need to reserve an apartment viewing"}
        response = requests.post(f"{BASE_URL}/run", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        assert data["final_state"]["intent"] == "booking"
        assert "booking_status" in data["final_state"]["metadata"]
        
        print_test_result(
            test_name, 
            True, 
            f"Status: {data['final_state']['metadata']['booking_status']}"
        )
        return True
    except Exception as e:
        print_test_result(test_name, False, str(e))
        return False


def test_maintenance_request():
    """Test maintenance request."""
    test_name = "Maintenance Request"
    try:
        payload = {"message": "The heating is broken and not working, urgent repair needed"}
        response = requests.post(f"{BASE_URL}/run", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        assert data["final_state"]["intent"] == "maintenance"
        assert data["final_state"]["current_node"] == "maintenance_handler"
        assert "ticket_id" in data["final_state"]["metadata"]
        assert "priority" in data["final_state"]["metadata"]
        
        ticket_id = data["final_state"]["metadata"]["ticket_id"]
        priority = data["final_state"]["metadata"]["priority"]
        
        print_test_result(
            test_name, 
            True, 
            f"Ticket ID: {ticket_id}, Priority: {priority}"
        )
        return True
    except Exception as e:
        print_test_result(test_name, False, str(e))
        return False


def test_maintenance_request_normal_priority():
    """Test maintenance request with normal priority."""
    test_name = "Maintenance Request - Normal Priority"
    try:
        payload = {"message": "The door handle is loose, can someone fix it?"}
        response = requests.post(f"{BASE_URL}/run", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        assert data["final_state"]["intent"] == "maintenance"
        assert "ticket_id" in data["final_state"]["metadata"]
        
        print_test_result(
            test_name, 
            True, 
            f"Ticket ID: {data['final_state']['metadata']['ticket_id']}, Priority: {data['final_state']['metadata']['priority']}"
        )
        return True
    except Exception as e:
        print_test_result(test_name, False, str(e))
        return False


def test_ordering_request():
    """Test ordering request."""
    test_name = "Ordering Request"
    try:
        payload = {"message": "I need to order replacement glass for a broken window"}
        response = requests.post(f"{BASE_URL}/run", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        assert data["final_state"]["intent"] == "ordering"
        assert data["final_state"]["current_node"] == "ordering_handler"
        assert "order_id" in data["final_state"]["metadata"]
        assert "item" in data["final_state"]["metadata"]
        assert "estimated_delivery" in data["final_state"]["metadata"]
        
        order_id = data["final_state"]["metadata"]["order_id"]
        item = data["final_state"]["metadata"]["item"]
        
        print_test_result(
            test_name, 
            True, 
            f"Order ID: {order_id}, Item: {item}"
        )
        return True
    except Exception as e:
        print_test_result(test_name, False, str(e))
        return False


def test_ordering_request_door():
    """Test ordering request for door."""
    test_name = "Ordering Request - Door"
    try:
        payload = {"message": "I need to buy a new door for my apartment"}
        response = requests.post(f"{BASE_URL}/run", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        assert data["final_state"]["intent"] == "ordering"
        assert "door" in data["final_state"]["metadata"]["item"].lower()
        
        print_test_result(
            test_name, 
            True, 
            f"Item: {data['final_state']['metadata']['item']}"
        )
        return True
    except Exception as e:
        print_test_result(test_name, False, str(e))
        return False


def test_unknown_intent():
    """Test unknown intent handling."""
    test_name = "Unknown Intent"
    try:
        payload = {"message": "Hello, how are you doing today?"}
        response = requests.post(f"{BASE_URL}/run", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        assert data["final_state"]["intent"] == "unknown"
        assert data["final_state"]["current_node"] == "unknown_handler"
        
        print_test_result(
            test_name, 
            True, 
            f"Handled by: {data['final_state']['metadata'].get('handled_by', 'unknown_handler')}"
        )
        return True
    except Exception as e:
        print_test_result(test_name, False, str(e))
        return False


def test_state_transitions():
    """Test that state transitions are properly tracked."""
    test_name = "State Transitions Tracking"
    try:
        payload = {"message": "I need maintenance for a leak in the bathroom"}
        response = requests.post(f"{BASE_URL}/run", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        transitions = data["state_transitions"]
        assert len(transitions) >= 2, "Should have at least 2 transitions"
        
        # Check first transition (start -> classify_intent)
        assert transitions[0]["from_node"] == "start"
        assert transitions[0]["to_node"] == "classify_intent"
        
        # Check second transition (classify_intent -> handler)
        assert transitions[1]["from_node"] == "classify_intent"
        assert transitions[1]["to_node"] in ["booking_handler", "maintenance_handler", "ordering_handler", "unknown_handler"]
        
        print_test_result(
            test_name, 
            True, 
            f"Total transitions: {len(transitions)}"
        )
        return True
    except Exception as e:
        print_test_result(test_name, False, str(e))
        return False


def test_logging():
    """Test that logging is working properly."""
    test_name = "Logging Structure"
    try:
        payload = {"message": "I want to schedule an appointment"}
        response = requests.post(f"{BASE_URL}/run", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        logs = data["logs"]
        assert len(logs) > 0, "Should have logs"
        
        # Check log structure
        for log in logs:
            assert "timestamp" in log
            assert "level" in log
            assert "node" in log
            assert "message" in log
            assert "data" in log
        
        # Check for classify_intent log
        classify_logs = [log for log in logs if log["node"] == "classify_intent"]
        assert len(classify_logs) > 0, "Should have classify_intent logs"
        
        print_test_result(
            test_name, 
            True, 
            f"Total logs: {len(logs)}"
        )
        return True
    except Exception as e:
        print_test_result(test_name, False, str(e))
        return False


def test_validation_empty_message():
    """Test validation with empty message."""
    test_name = "Validation - Empty Message"
    try:
        payload = {"message": ""}
        response = requests.post(f"{BASE_URL}/run", json=payload)
        assert response.status_code == 422, "Should return validation error"
        
        print_test_result(test_name, True, "Correctly rejected empty message")
        return True
    except Exception as e:
        print_test_result(test_name, False, str(e))
        return False


def test_validation_whitespace_message():
    """Test validation with whitespace-only message."""
    test_name = "Validation - Whitespace Only"
    try:
        payload = {"message": "   "}
        response = requests.post(f"{BASE_URL}/run", json=payload)
        assert response.status_code == 422, "Should return validation error"
        
        print_test_result(test_name, True, "Correctly rejected whitespace-only message")
        return True
    except Exception as e:
        print_test_result(test_name, False, str(e))
        return False


def test_validation_missing_message():
    """Test validation with missing message field."""
    test_name = "Validation - Missing Message Field"
    try:
        payload = {}
        response = requests.post(f"{BASE_URL}/run", json=payload)
        assert response.status_code == 422, "Should return validation error"
        
        print_test_result(test_name, True, "Correctly rejected missing message field")
        return True
    except Exception as e:
        print_test_result(test_name, False, str(e))
        return False


def test_long_message():
    """Test with a long message (within limit)."""
    test_name = "Long Message (Within Limit)"
    try:
        long_message = "I need to book a viewing " * 20  # ~500 chars
        payload = {"message": long_message}
        response = requests.post(f"{BASE_URL}/run", json=payload)
        assert response.status_code == 200, "Should accept long message"
        
        print_test_result(test_name, True, f"Message length: {len(long_message)} chars")
        return True
    except Exception as e:
        print_test_result(test_name, False, str(e))
        return False


def test_response_structure():
    """Test that response has all required fields."""
    test_name = "Response Structure"
    try:
        payload = {"message": "Test message"}
        response = requests.post(f"{BASE_URL}/run", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        required_fields = ["output", "logs", "state_transitions", "final_state"]
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"
        
        # Check final_state structure
        final_state = data["final_state"]
        required_state_fields = ["message", "intent", "current_node", "output", "retry_count", "error", "metadata"]
        for field in required_state_fields:
            assert field in final_state, f"Missing required field in final_state: {field}"
        
        print_test_result(test_name, True, "All required fields present")
        return True
    except Exception as e:
        print_test_result(test_name, False, str(e))
        return False


def run_all_tests():
    """Run all test cases."""
    print("=" * 60)
    print("Property Management Agent API - Test Suite")
    print("=" * 60)
    print()
    
    tests = [
        test_health_check,
        test_booking_request_available,
        test_booking_request_unavailable,
        test_maintenance_request,
        test_maintenance_request_normal_priority,
        test_ordering_request,
        test_ordering_request_door,
        test_unknown_intent,
        test_state_transitions,
        test_logging,
        test_validation_empty_message,
        test_validation_whitespace_message,
        test_validation_missing_message,
        test_long_message,
        test_response_structure,
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"❌ ERROR in {test.__name__}: {str(e)}")
            results.append(False)
        print()
    
    # Summary
    print("=" * 60)
    print("Test Summary")
    print("=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Total Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"Success Rate: {(passed/total)*100:.1f}%")
    print("=" * 60)
    
    return all(results)


if __name__ == "__main__":
    try:
        # Check if server is running
        requests.get(f"{BASE_URL}/health", timeout=2)
        print("✅ Server is running\n")
    except requests.exceptions.RequestException:
        print("❌ ERROR: Server is not running!")
        print("Please start the server first:")
        print("  python -m app.main")
        print("  or")
        print("  uvicorn app.main:app --host 0.0.0.0 --port 8000")
        exit(1)
    
    success = run_all_tests()
    exit(0 if success else 1)

