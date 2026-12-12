"""Account lockout tests - 5 failed attempts triggers 5-minute lockout."""
import pytest


class TestAccountLockout:
    """Account lockout tests."""

    def test_five_failed_attempts_locks_account(self, app):
        """5 failed login attempts should set a lockout."""
        username = 'lockout_test_user'

        # Use a unique IP for this test to avoid rate limit interference
        # We need a NEW IP for each request since rate limit is 5 per minute
        import uuid

        client = app.test_client()
        # Use initial IP for first 5 requests
        client.environ_base = {'REMOTE_ADDR': '127.0.0.100'}

        with client.session_transaction() as sess:
            sess['_csrf_token'] = 'lockout_token'

        # Make 5 failed attempts
        for i in range(5):
            response = client.post('/login', data={
                'username': username,
                'password': 'wrongpassword',
                'csrf_token': 'lockout_token'
            })
            # Each should fail with 'Invalid credentials'
            assert b'Invalid credentials' in response.data

        # 6th attempt with CORRECT password should still be rejected
        # (Account is now locked) - use a new IP to avoid rate limit
        client2 = app.test_client()
        client2.environ_base = {'REMOTE_ADDR': '127.0.0.101'}
        with client2.session_transaction() as sess:
            sess['_csrf_token'] = 'lockout_token'

        response = client2.post('/login', data={
            'username': username,
            'password': 'SecureAdmin@2026!',  # Correct password format
            'csrf_token': 'lockout_token'
        })

        assert b'locked' in response.data.lower(), \
            f"Expected 'locked' in response, got: {response.data.decode()}"

    def test_locked_account_rejects_correct_password(self, app):
        """Even with correct password, locked account is rejected."""
        username = 'locked_user_test'

        import uuid

        client = app.test_client()
        client.environ_base = {'REMOTE_ADDR': '127.0.0.102'}

        with client.session_transaction() as sess:
            sess['_csrf_token'] = 'locked_token'

        # Trigger lockout with 5 failed attempts
        for i in range(5):
            client.post('/login', data={
                'username': username,
                'password': 'wrongpassword',
                'csrf_token': 'locked_token'
            })

        # Now try with correct password - use a new IP to avoid rate limit
        client2 = app.test_client()
        client2.environ_base = {'REMOTE_ADDR': '127.0.0.103'}
        with client2.session_transaction() as sess:
            sess['_csrf_token'] = 'locked_token'

        response = client2.post('/login', data={
            'username': username,
            'password': 'SecureAdmin@2026!',
            'csrf_token': 'locked_token'
        })

        assert b'locked' in response.data.lower()
        assert response.status_code == 200  # Not a redirect to dashboard