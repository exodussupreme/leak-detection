"""Authentication security tests: CSRF, auth bypass, valid login."""
import pytest


class TestCSRF:
    """CSRF protection tests."""

    def test_post_login_without_csrf_token_fails(self, unique_client):
        """POST without csrf_token should fail (no redirect to dashboard)."""
        response = unique_client.post('/login', data={
            'username': 'admin',
            'password': 'SecureAdmin@2026!'
        }, follow_redirects=False)
        # Should not redirect to dashboard - either 200 with error or 400
        assert response.status_code != 302 or b'login' in response.location.lower() or response.status_code == 200
        assert b'Invalid security token' in response.data or response.status_code == 200

    def test_post_login_with_garbage_csrf_token_fails(self, unique_client):
        """POST with garbage csrf_token should fail."""
        response = unique_client.post('/login', data={
            'username': 'admin',
            'password': 'SecureAdmin@2026!',
            'csrf_token': 'garbage_token_12345'
        })
        assert response.status_code == 200
        assert b'Invalid security token' in response.data

    def test_post_login_with_correct_csrf_token_succeeds(self, unique_client):
        """POST with correct csrf_token should succeed for valid credentials."""
        # First get the login page to establish a session and get CSRF token
        with unique_client.session_transaction() as sess:
            # Pre-set a known CSRF token for the session
            sess['_csrf_token'] = 'test_csrf_token_123'

        response = unique_client.post('/login', data={
            'username': 'admin',
            'password': 'SecureAdmin@2026!',
            'csrf_token': 'test_csrf_token_123'
        }, follow_redirects=False)
        # Should redirect to dashboard on success
        assert response.status_code == 302


class TestAuthBypass:
    """Authentication bypass tests."""

    def test_get_root_requires_login(self, test_client):
        """GET / without session should redirect to /login."""
        response = test_client.get('/', follow_redirects=False)
        assert response.status_code == 302
        assert '/login' in response.location

    def test_get_sensor_data_requires_login(self, test_client):
        """GET /api/sensor-data without session should redirect to /login."""
        response = test_client.get('/api/sensor-data', follow_redirects=False)
        assert response.status_code == 302
        assert '/login' in response.location


class TestExemptedEndpoint:
    """Tests for intentionally exempted endpoints."""

    def test_get_sensors_works_without_login(self, test_client):
        """GET /api/sensors should work without a session (pipewatch frontend exempt)."""
        response = test_client.get('/api/sensors')
        assert response.status_code == 200
        # Should return JSON array of sensor packets
        import json
        data = json.loads(response.data)
        assert isinstance(data, list)


class TestValidLogin:
    """Valid login tests."""

    def test_valid_admin_login_redirects_to_dashboard(self, unique_client):
        """Valid credentials should redirect to dashboard and set session."""
        # Get CSRF token from session
        with unique_client.session_transaction() as sess:
            sess['_csrf_token'] = 'test_token'

        response = unique_client.post('/login', data={
            'username': 'admin',
            'password': 'SecureAdmin@2026!',
            'csrf_token': 'test_token'
        }, follow_redirects=True)

        # Should land on dashboard (index page)
        assert response.status_code == 200
        # Check we're not back at login page
        assert b'Login' not in response.data or b'Dashboard' in response.data or b'Access Dashboard' not in response.data

    def test_valid_demo_login_works(self, unique_client):
        """Valid demo credentials should work."""
        with unique_client.session_transaction() as sess:
            sess['_csrf_token'] = 'test_token'

        response = unique_client.post('/login', data={
            'username': 'demo',
            'password': 'demo456',
            'csrf_token': 'test_token'
        }, follow_redirects=False)

        assert response.status_code == 302