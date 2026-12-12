"""Rate limiting tests for login endpoint."""
import pytest


class TestRateLimiting:
    """Rate limiting tests - 5 attempts per minute on /login."""

    def test_rate_limit_429_on_sixth_rapid_request(self, unique_client):
        """Six rapid POST requests to /login should return 429 on the 6th."""
        # First get CSRF token
        with unique_client.session_transaction() as sess:
            sess['_csrf_token'] = 'rate_test_token'

        # Make 6 rapid requests
        responses = []
        for i in range(6):
            response = unique_client.post('/login', data={
                'username': f'ratelimit_user_{i}',
                'password': 'wrongpassword',
                'csrf_token': 'rate_test_token'
            })
            responses.append(response.status_code)

        # The 6th request (index 5) should get rate limited (429)
        # Note: Rate limiting is per-process and shared across tests
        assert responses[5] == 429, f"Expected 429 on 6th request, got {responses}"

    def test_rate_limit_after_five_attempts(self, unique_client):
        """After 5 attempts, expect 429 on subsequent attempt."""
        with unique_client.session_transaction() as sess:
            sess['_csrf_token'] = 'rate_test_2'

        # Make exactly 5 requests to consume the limit
        for i in range(5):
            unique_client.post('/login', data={
                'username': f'ratelimit_user2_{i}',
                'password': 'wrongpassword',
                'csrf_token': 'rate_test_2'
            })

        # 6th should be rate limited
        response = unique_client.post('/login', data={
            'username': 'ratelimit_user2_extra',
            'password': 'wrongpassword',
            'csrf_token': 'rate_test_2'
        })
        assert response.status_code == 429