"""Security headers tests."""
import pytest


class TestSecurityHeaders:
    """Tests for security headers set in @app.after_request."""

    EXPECTED_HEADERS = [
        'Content-Security-Policy',
        'X-Frame-Options',
        'X-Content-Type-Options',
        'X-XSS-Protection',
        'Referrer-Policy'
    ]

    def test_security_headers_on_login_page(self, unique_client):
        """All 5 security headers should be present on GET /login."""
        response = unique_client.get('/login')
        assert response.status_code == 200

        for header in self.EXPECTED_HEADERS:
            assert header in response.headers, f"Missing header: {header}"

    def test_x_frame_options_is_deny(self, test_client):
        """X-Frame-Options should be DENY."""
        response = test_client.get('/login')
        assert response.headers.get('X-Frame-Options') == 'DENY'

    def test_x_content_type_options_is_nosniff(self, test_client):
        """X-Content-Type-Options should be nosniff."""
        response = test_client.get('/login')
        assert response.headers.get('X-Content-Type-Options') == 'nosniff'

    def test_x_xss_protection_header(self, test_client):
        """X-XSS-Protection should be set."""
        response = test_client.get('/login')
        assert 'X-XSS-Protection' in response.headers

    def test_referrer_policy_header(self, test_client):
        """Referrer-Policy should be set."""
        response = test_client.get('/login')
        assert response.headers.get('Referrer-Policy') is not None

    def test_csp_header_present(self, test_client):
        """Content-Security-Policy header should be present."""
        response = test_client.get('/login')
        assert 'Content-Security-Policy' in response.headers
        csp = response.headers.get('Content-Security-Policy')
        assert "default-src 'self'" in csp

    def test_security_headers_on_api_sensors(self, test_client):
        """Security headers should be present on /api/sensors (no auth required)."""
        response = test_client.get('/api/sensors')

        for header in self.EXPECTED_HEADERS:
            assert header in response.headers, f"Missing header on /api/sensors: {header}"