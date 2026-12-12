"""Pytest fixtures for Flask app security tests."""
import os
import sys
import pytest

# Set SECRET_KEY before importing the app
os.environ['SECRET_KEY'] = 'test-key'

# Add dashboard directory to sys.path so import app works
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'dashboard'))


@pytest.fixture
def app():
    """Create and configure the app for testing."""
    import app as app_module
    return app_module.app


@pytest.fixture
def test_client(app):
    """Create a test client for the app."""
    return app.test_client()


@pytest.fixture
def unique_ip():
    """Generate a unique IP for each test."""
    import uuid
    return f"127.0.0.{uuid.uuid4().int % 255}"


@pytest.fixture
def unique_client(app, unique_ip):
    """Create a test client with a unique IP for rate limit isolation."""
    client = app.test_client()
    client.environ_base = {'REMOTE_ADDR': unique_ip}
    return client


@pytest.fixture(autouse=True)
def reset_app_state(app):
    """Reset global state between tests."""
    import app as app_module
    app_module.failed_login_attempts.clear()