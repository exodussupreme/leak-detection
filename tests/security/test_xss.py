"""XSS protection tests - ensure script tags are escaped in error messages."""
import pytest


class TestXSSProtection:
    """XSS protection tests."""

    def test_script_tag_in_username_is_escaped_in_response(self, unique_client):
        """POST login with username containing script tags should have escaped output."""
        with unique_client.session_transaction() as sess:
            sess['_csrf_token'] = 'xss_test_token'

        malicious_username = '<script>alert("xss")</script>'

        response = unique_client.post('/login', data={
            'username': malicious_username,
            'password': 'wrongpassword',
            'csrf_token': 'xss_test_token'
        })

        # Response should not contain unescaped script tag
        # Jinja2 escapes by default, so the script tag should be HTML-encoded
        assert b'<script>alert("xss")</script>' not in response.data, \
            "Unescaped script tag found in response!"

        # The escaped version should be present (or the script tag should be sanitized)
        # Jinja2 escapes to: &lt;script&gt;alert("xss")&lt;/script&gt;
        assert b'&lt;script&gt;' in response.data or \
               b'<script>' not in response.data, \
            "Script tag was not properly escaped"

    def test_script_tag_in_error_message_is_escaped(self, unique_client):
        """Error message rendering should escape HTML entities."""
        with unique_client.session_transaction() as sess:
            sess['_csrf_token'] = 'xss_error_token'

        # Attempt login with XSS payload in username
        xss_payload = '<img src=x onerror=alert(1)>'

        response = unique_client.post('/login', data={
            'username': xss_payload,
            'password': 'wrongpassword',
            'csrf_token': 'xss_error_token'
        })

        # Should not contain unescaped img tag with onerror
        assert b'<img src=x onerror=alert(1)>' not in response.data
        # Escaped version should be present
        assert b'&lt;img' in response.data or b'<img' not in response.data

    def test_valid_login_with_special_characters_in_username(self, unique_client):
        """Login should handle special characters safely."""
        with unique_client.session_transaction() as sess:
            sess['_csrf_token'] = 'special_char_token'

        # Use a username that doesn't exist but has special chars
        response = unique_client.post('/login', data={
            'username': 'user<>test',
            'password': 'password',
            'csrf_token': 'special_char_token'
        })

        # Should not crash, should show error
        assert response.status_code == 200
        # Error message should be visible
        assert b'Invalid credentials' in response.data