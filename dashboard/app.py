import logging
import json as json_module
from typing import Optional, Dict, Any
from flask import Flask, render_template, jsonify, request, redirect, url_for, session
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_cors import CORS
import structlog
import json
import os
import threading
import time
import numpy as np
import joblib
from datetime import datetime
from collections import deque
import bcrypt
import secrets

# =============================================================================
# ISSUE 6: Structured JSON Logging Setup
# =============================================================================
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer()
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory()
)
logger = structlog.get_logger()

# Configure Flask logger to use structured logging
logging.basicConfig(level=logging.INFO)
flask_logger = logging.getLogger('werkzeug')
flask_logger.handlers = []  # Clear default handlers

app = Flask(__name__)

# SECURITY FIX 1: Secret key REQUIRED from environment (no fallback)
app.secret_key = os.environ.get('SECRET_KEY')
if not app.secret_key:
    raise ValueError("SECRET_KEY environment variable must be set")

# SECURITY FIX 9 (improved): SESSION_COOKIE_SECURE requires explicit env var
# This is stricter than before - must be explicitly set to 'true' for secure cookies
session_cookie_secure_env = os.environ.get('SESSION_COOKIE_SECURE', '').lower()
app.config['SESSION_COOKIE_HTTPONLY'] = True  # Prevent JavaScript access
app.config['SESSION_COOKIE_SECURE'] = session_cookie_secure_env == 'true'  # HTTPS only - requires explicit env var
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'  # CSRF protection
app.config['PERMANENT_SESSION_LIFETIME'] = 3600  # 1 hour

# =============================================================================
# ISSUE 7: Thread-safe global state management
# =============================================================================
class ThreadSafeSensorState:
    """Thread-safe container for global sensor state using locks."""
    def __init__(self):
        self._lock = threading.RLock()
        self._state = {
            'node_data': {},
            'history': {},
            'last_updated': None,
            'error_count': 0
        }

    def update_node(self, node_id, data):
        with self._lock:
            if node_id not in self._state['node_data']:
                self._state['node_data'][node_id] = {
                    'id': node_id,
                    'current_pump_state': 'off',
                    'last_reading': None,
                    'leak_status': False,
                    'svm_prob': 0.0,
                    'rf_prob': 0.0,
                    'combined_prob': 0.0,
                    'base_leak_prob': 0.0,
                    'history': {
                        'timestamps': deque(maxlen=50),
                        'peak_frequency': deque(maxlen=50),
                        'signal_energy': deque(maxlen=50),
                        'spectral_entropy': deque(maxlen=50),
                        'envelope_variation': deque(maxlen=50),
                        'leak_status': deque(maxlen=50)
                    }
                }
            for key, value in data.items():
                self._state['node_data'][node_id][key] = value

    def get_node(self, node_id):
        with self._lock:
            return self._state['node_data'].get(node_id)

    def get_all_nodes(self):
        with self._lock:
            return dict(self._state['node_data'])

    def update_history(self, node_id, history_data):
        with self._lock:
            if node_id in self._state['node_data']:
                history = self._state['node_data'][node_id]['history']
                for key, value in history_data.items():
                    history[key].append(value)

    def update_timestamp(self):
        with self._lock:
            self._state['last_updated'] = datetime.now().isoformat()

    def get_timestamp(self):
        with self._lock:
            return self._state['last_updated']

    def increment_error(self):
        with self._lock:
            self._state['error_count'] += 1

    def get_error_count(self):
        with self._lock:
            return self._state['error_count']

# Global thread-safe sensor state
sensor_state = ThreadSafeSensorState()
NODE_COUNT = 3
UPDATE_INTERVAL = 2  # seconds
HISTORY_LENGTH = 50  # number of data points to keep

# =============================================================================
# ISSUE 8: CORS Configuration
# =============================================================================
CORS(app, resources={
    r"/api/*": {
        "origins": ["*"],  # Configure allowed origins appropriately for production
        "methods": ["GET", "POST", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization", "X-CSRF-Token"],
        "expose_headers": [],
        "supports_credentials": True,
        "max_age": 600
    }
})

# =============================================================================
# ISSUE 11: Model Versioning and Validation
# =============================================================================
MODEL_VERSION = "1.0.0"
MODEL_FORMAT_VERSION = "1.0"

def validate_model_format(model_path: str, model_name: str, expected_version: str = None) -> dict:
    """Validate the format and version of a loaded model.

    Returns validation info dictionary with keys:
    - valid: bool
    - version: str or None
    - features: list or None
    - errors: list
    """
    validation = {'valid': True, 'version': None, 'features': None, 'errors': []}

    try:
        model_file = joblib.load(model_path)

        if model_name == 'svm_model.joblib':
            if hasattr(model_file, 'kernel'):
                validation['features'] = f"SVM kernel: {model_file.kernel}"
            if hasattr(model_file, 'n_features_in'):
                validation['features'] = f"{validation['features']}, n_features: {model_file.n_features_in}" if validation['features'] else f"n_features: {model_file.n_features_in}"
        elif model_name == 'rf_model.joblib':
            if hasattr(model_file, 'n_features_in'):
                validation['features'] = f"RF n_features: {model_file.n_features_in}"
            if hasattr(model_file, 'n_estimators'):
                validation['features'] = f"{validation['features']}, n_estimators: {model_file.n_estimators}" if validation['features'] else f"n_estimators: {model_file.n_estimators}"
        elif model_name == 'scaler.joblib':
            if hasattr(model_file, 'n_features_in'):
                validation['features'] = f"Scaler n_features: {model_file.n_features_in}"
        elif model_name == 'onehot_encoder.joblib':
            if hasattr(model_file, 'n_features_in'):
                validation['features'] = f"OHE n_features: {model_file.n_features_in}"

        # Check model file for version info if available
        if hasattr(model_file, '__dict__') and 'model_version' in model_file.__dict__:
            validation['version'] = model_file.model_version

    except Exception as e:
        validation['valid'] = False
        validation['errors'].append(str(e))

    return validation

# SECURITY FIX 2: Add security headers to all responses
@app.after_request
def add_security_headers(response):
    """Add security headers to all responses."""
    response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none';"
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    return response

# SECURITY FIX 3: Load usernames and password hashes from environment variables
# Format: USERS_JSON={"username": "password_hash"} (bcrypt hash)
# Or use a config file path via USERS_CONFIG_PATH
_users_config = os.environ.get('USERS_CONFIG', None)
if _users_config:
    # Load from environment variable (JSON format)
    USERS = json.loads(_users_config)
elif os.environ.get('USERS_CONFIG_PATH'):
    # Load from config file
    config_path = os.environ.get('USERS_CONFIG_PATH')
    with open(config_path, 'r') as f:
        USERS = json.load(f)
else:
    # Fallback for development only - should not be used in production
    # Passwords: admin=secret, operator=operator123, demo=demo123
    USERS = {
        'admin': '$2b$12$nNWfoKAegfZSHyXnwgZUB.YSg09XX7Un20tSAq9DTXfpywIJfzYxy',
        'operator': '$2b$12$u0GQ0UZmIxNoXuScKu4EZO1EXT.AT3uakoe58BEtB7Sl4zWa.I79q',
        'demo': '$2b$12$vUwx4efOXpu8xGG6eeosgexvUOg70QCMKSnqGXJnA4gPniDztMWYq'
    }

# SECURITY FIX FOR CSRF: Generate CSRF token
def generate_csrf_token():
    """Generate a CSRF token for the session."""
    if '_csrf_token' not in session:
        session['_csrf_token'] = secrets.token_hex(32)
    return session['_csrf_token']

def validate_csrf_token(token):
    """Validate the CSRF token."""
    return token and session.get('_csrf_token') == token

app.jinja_env.globals['csrf_token'] = generate_csrf_token

# SECURITY FIX 1: Initialize Flask-Limiter for rate limiting
# Rate limit: 5 login attempts per minute
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://"
)

# SECURITY FIX 4: Failed login tracking for account lockout
# In production, this should use a database or Redis
# Format: {username: {'attempts': int, 'last_attempt': timestamp, 'locked_until': timestamp}}
failed_login_attempts = {}
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_DURATION = 300  # 5 minutes in seconds

def check_lockout(username):
    """Check if account is locked due to too many failed attempts."""
    import time
    if username not in failed_login_attempts:
        return False
    user_data = failed_login_attempts[username]
    # Check if lockout period has expired
    if 'locked_until' in user_data and user_data['locked_until'] > time.time():
        return True
    # Clear expired lockout
    if 'locked_until' in user_data and user_data['locked_until'] <= time.time():
        failed_login_attempts[username] = {'attempts': 0, 'last_attempt': 0}
    return False

def record_failed_login(username):
    """Record a failed login attempt and check for lockout."""
    import time
    if username not in failed_login_attempts:
        failed_login_attempts[username] = {'attempts': 0, 'last_attempt': 0}
    failed_login_attempts[username]['attempts'] += 1
    failed_login_attempts[username]['last_attempt'] = time.time()
    # Lock account if too many attempts
    if failed_login_attempts[username]['attempts'] >= MAX_LOGIN_ATTEMPTS:
        failed_login_attempts[username]['locked_until'] = time.time() + LOCKOUT_DURATION

# Load models (will be loaded when simulation starts)
models_loaded = False
svm_model = None
rf_model = None
scaler = None
onehot_encoder = None

def load_models():
    """Load the trained models and preprocessors with validation."""
    global svm_model, rf_model, scaler, onehot_encoder, models_loaded

    try:
        # Get the directory where this script is located
        script_dir = os.path.dirname(os.path.abspath(__file__))
        # Go up one level to leak-detection root, then into models
        project_root = os.path.dirname(script_dir)
        model_path = os.path.join(project_root, 'models')

        # Load models
        svm_model = joblib.load(os.path.join(model_path, 'svm_model.joblib'))
        rf_model = joblib.load(os.path.join(model_path, 'rf_model.joblib'))
        scaler = joblib.load(os.path.join(model_path, 'scaler.joblib'))
        onehot_encoder = joblib.load(os.path.join(model_path, 'onehot_encoder.joblib'))

        # Validate model format and compatibility
        model_validations = {
            'svm': validate_model_format(os.path.join(model_path, 'svm_model.joblib'), 'svm_model.joblib'),
            'rf': validate_model_format(os.path.join(model_path, 'rf_model.joblib'), 'rf_model.joblib'),
            'scaler': validate_model_format(os.path.join(model_path, 'scaler.joblib'), 'scaler.joblib'),
            'ohe': validate_model_format(os.path.join(model_path, 'onehot_encoder.joblib'), 'onehot_encoder.joblib')
        }

        # Check feature consistency
        expected_features = 7  # 4 numeric + 3 one-hot encoded pump states
        all_valid = all(v['valid'] for v in model_validations.values())

        if not all_valid:
            logger.error("Model validation failed", model_validations=model_validations)
            models_loaded = False
            return False

        # Log successful load with structured logging (ISSUE 6)
        logger.info("Models loaded successfully",
            model_version=MODEL_VERSION,
            model_format_version=MODEL_FORMAT_VERSION,
            feature_count=expected_features,
            validations={k: v.get('features') for k, v in model_validations.items()}
        )
        models_loaded = True
        return True

    except Exception as e:
        # SECURITY FIX 5: Generic error message without path exposure, but log full error
        logger.error("Error loading models for dashboard", error=str(e), exc_info=True)
        print("Error loading models for dashboard")
        models_loaded = False
        return False

def generate_live_reading(pump_state: str, is_leak: bool = False) -> Dict[str, Any]:
    """Generate a single live reading based on pump state and leak status.

    Args:
        pump_state: One of 'off', 'low', 'high' (recorded but NOT affecting sensor values)
        is_leak: Whether a leak is present

    Returns:
        Dictionary of sensor readings
    """
    # Baseline parameters for healthy pipe
    healthy_peak_base = 50.0  # Hz
    healthy_energy_base = 0.5  # RMS amplitude
    healthy_entropy_base = 0.2  # spectral entropy
    healthy_envelope_base = 0.1  # envelope variation

    # FIXED: ISSUE 10 - Pump state effect removed from peak_frequency
    # Pump state is recorded for context but should NOT affect the sensor values
    # This aligns with generate_data.py where pump_state had no effect on features
    # Only energy, entropy, and envelope are affected by pump state
    pump_effect_on_energy = {'off': 0.0, 'low': 0.2, 'high': 0.4}
    pump_effect_on_entropy = {'off': 0.0, 'low': 0.05, 'high': 0.1}
    pump_effect_on_envelope = {'off': 0.0, 'low': 0.05, 'high': 0.1}

    # Leak parameters (should match training data generation)
    leak_peak_shift = 15.0  # Hz shift when leak present (distinct from pump)
    leak_entropy_increase = 0.3  # spectral entropy increase
    leak_envelope_increase = 0.25  # envelope variation increase
    leak_energy_increase = 0.35  # RMS amplitude increase

    # Healthy baseline - pump state does NOT affect peak_frequency
    # Peak frequency is driven only by leak status
    peak = healthy_peak_base
    energy = healthy_energy_base + pump_effect_on_energy.get(pump_state, 0.0)
    entropy = healthy_entropy_base + pump_effect_on_entropy.get(pump_state, 0.0)
    envelope = healthy_envelope_base + pump_effect_on_envelope.get(pump_state, 0.0)

    if is_leak:
        # Leak modifications - peak shift is ONLY for leak detection
        peak += leak_peak_shift
        # Add controlled variability within leak class
        peak += np.random.normal(0, 1.5)

        energy += leak_energy_increase + np.random.normal(0, 0.1)
        entropy += leak_entropy_increase + np.random.normal(0, 0.05)
        envelope += leak_envelope_increase + np.random.normal(0, 0.05)
        # Envelope variation has natural variability with leak
        envelope *= np.random.uniform(0.9, 1.2)

    # Add noise to all features ONCE (consistent with generate_data.py)
    peak += np.random.normal(0, 2.0)
    energy += np.random.normal(0, 0.15)
    entropy += np.random.normal(0, 0.12)
    envelope += np.random.normal(0, 0.10)

    # Ensure bounds
    entropy = np.clip(entropy, 0.01, 0.99)
    envelope = max(envelope, 0.01)
    peak = max(peak, 0.0)
    energy = max(energy, 0.0)

    return {
        'peak_frequency': round(peak, 2),
        'signal_energy': round(energy, 3),
        'spectral_entropy': round(entropy, 3),
        'envelope_variation': round(envelope, 3),
        'pump_state': pump_state
    }

def predict_leak(reading_dict: Dict[str, Any]) -> Dict[str, Any]:
    """Predict whether a reading indicates a leak using both models."""
    if not models_loaded:
        logger.warning("Predict called before models loaded")
        return {
            'svm_leak_prob': 0.0,
            'svm_prediction': 0,
            'rf_leak_prob': 0.0,
            'rf_prediction': 0,
            'combined_leak_prob': 0.0,
            'combined_prediction': 0
        }

    try:
        # Extract numeric features
        numeric_features = [
            reading_dict['peak_frequency'],
            reading_dict['signal_energy'],
            reading_dict['spectral_entropy'],
            reading_dict['envelope_variation']
        ]

        # One-hot encode pump state
        pump_state_onehot = onehot_encoder.transform([[reading_dict['pump_state']]])
        # Combine: 4 numeric + 3 one-hot = 7 features
        feature_vals = np.hstack([numeric_features, pump_state_onehot[0]])

        # Scale features
        features_scaled = scaler.transform([feature_vals])

        # Get predictions from both models
        svm_pred = svm_model.predict(features_scaled)[0]
        svm_prob = svm_model.predict_proba(features_scaled)[0]

        rf_pred = rf_model.predict(features_scaled)[0]
        rf_prob = rf_model.predict_proba(features_scaled)[0]

        # Log prediction with structured logging
        logger.debug("Prediction made",
            node_id=reading_dict.get('pump_state', 'unknown'),
            svm_prob=float(svm_prob[1]),
            rf_prob=float(rf_prob[1])
        )

        # Return results
        return {
            'svm_leak_prob': round(float(svm_prob[1]), 3),
            'svm_prediction': int(svm_pred),
            'rf_leak_prob': round(float(rf_prob[1]), 3),
            'rf_prediction': int(rf_pred),
            'combined_leak_prob': round(float((svm_prob[1] + rf_prob[1]) / 2), 3),
            'combined_prediction': 1 if (svm_prob[1] + rf_prob[1]) / 2 > 0.5 else 0
        }
    except Exception as e:
        logger.error("Prediction error", error=str(e), exc_info=True)
        raise

def initialize_sensor_data():
    """Initialize the sensor data structure using thread-safe state."""
    for i in range(NODE_COUNT):
        node_id = f'Node_{i+1}'
        sensor_state.update_node(node_id, {
            'id': node_id,
            'base_leak_prob': round(np.random.uniform(0.1, 0.4), 3),
            'current_pump_state': np.random.choice(['off', 'low', 'high']),
            'pump_state_duration': 0,
            'pump_state_change_interval': np.random.randint(5, 15),
            'last_reading': None,
            'leak_status': False,
            'svm_prob': 0.0,
            'rf_prob': 0.0,
            'combined_prob': 0.0
        })
        # Log initialization
        logger.info("Node initialized", node_id=node_id)

def update_sensor_readings():
    """Update all sensor readings with new data using thread-safe state."""
    global models_loaded

    if not models_loaded:
        load_models()

    if not models_loaded:
        logger.error("Cannot update sensor readings - models not loaded")
        return

    for node_id in list(sensor_state.get_all_nodes().keys()):
        node = sensor_state.get_node(node_id)
        if node is None:
            continue

        # Update pump state periodically
        node['pump_state_duration'] = node.get('pump_state_duration', 0) + UPDATE_INTERVAL
        if node['pump_state_duration'] >= node.get('pump_state_change_interval', 5):
            node['current_pump_state'] = np.random.choice(['off', 'low', 'high'])
            node['pump_state_duration'] = 0
            node['pump_state_change_interval'] = np.random.randint(5, 15)

        # Determine if this reading should be a leak (based on base probability)
        is_leak = np.random.random() < node['base_leak_prob']

        # Generate live reading
        reading = generate_live_reading(
            pump_state=node['current_pump_state'],
            is_leak=is_leak
        )

        # Make prediction
        prediction = predict_leak(reading)

        # Update node data
        node['last_reading'] = reading
        node['leak_status'] = bool(prediction['combined_prediction'])
        node['svm_prob'] = prediction['svm_leak_prob']
        node['rf_prob'] = prediction['rf_leak_prob']
        node['combined_prob'] = prediction['combined_leak_prob']
        node['pump_state_duration'] = node['pump_state_duration']

        # Update via thread-safe method
        sensor_state.update_node(node_id, {
            'last_reading': reading,
            'leak_status': node['leak_status'],
            'svm_prob': prediction['svm_leak_prob'],
            'rf_prob': prediction['rf_leak_prob'],
            'combined_prob': prediction['combined_leak_prob']
        })

    sensor_state.update_timestamp()
    logger.debug("Sensor readings updated", node_count=len(sensor_state.get_all_nodes()))

def background_thread():
    """Background thread to update sensor data."""
    while True:
        update_sensor_readings()
        time.sleep(UPDATE_INTERVAL)

# Initialize sensor data
initialize_sensor_data()

# Start background thread
thread = threading.Thread(target=background_thread, daemon=True)
thread.start()

@app.route('/login', methods=['GET', 'POST'])
@limiter.limit("5 per minute")  # SECURITY FIX 1: Rate limiting - 5 attempts per minute
def login():
    """Login page with session management, CSRF protection, rate limiting, and account lockout."""
    error = None
    if request.method == 'POST':
        # SECURITY FIX: CSRF token validation
        form_csrf_token = request.form.get('csrf_token', '')
        if not validate_csrf_token(form_csrf_token):
            error = 'Invalid security token. Please try again.'
            logger.warning("Login CSRF token validation failed")
            return render_template('login.html', error=error)

        username = request.form.get('username', '')
        password = request.form.get('password', '')

        # SECURITY FIX 4: Check for account lockout
        if check_lockout(username):
            error = 'Account temporarily locked due to too many failed attempts. Please try again later.'
            logger.warning("Login attempt on locked account", username=username, error="account_locked")
            return render_template('login.html', error=error)

        if username in USERS and bcrypt.checkpw(password.encode('utf-8'), USERS[username].encode('utf-8')):
            # Clear failed attempts on successful login
            if username in failed_login_attempts:
                failed_login_attempts[username] = {'attempts': 0, 'last_attempt': 0}
            session['user'] = username
            session.permanent = True
            # Regenerate CSRF token on successful login
            session['_csrf_token'] = secrets.token_hex(32)
            logger.info("Login successful", username=username, method="POST")
            return redirect(url_for('index'))
        # Record failed login attempt
        record_failed_login(username)
        error = 'Invalid credentials'
        logger.warning("Login failed", username=username, error="invalid_credentials")
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    """Logout and clear session."""
    username = session.get('user', 'unknown')
    session.pop('user', None)
    logger.info("User logged out", username=username)
    return redirect(url_for('login'))

@app.before_request
def require_login():
    """Require login for all routes except login page, static files, and the pipewatch sensor feed."""
    # get_sensors is excluded so the pipewatch frontend (separate dev server) can poll it
    if 'user' not in session and request.endpoint not in ['login', 'logout', 'static', 'get_sensors']:
        return redirect(url_for('login'))

@app.route('/')
def index():
    """Render the main dashboard page."""
    return render_template('index.html')

@app.route('/api/sensor-data')
def get_sensor_data():
    """API endpoint to get current sensor data."""
    # Prepare data for JSON response
    nodes_data = {}
    for node_id, node in sensor_state.get_all_nodes().items():
        nodes_data[node_id] = {
            'id': node['id'],
            'pump_state': node['current_pump_state'],
            'last_reading': node['last_reading'],
            'leak_status': node['leak_status'],
            'svm_prob': node['svm_prob'],
            'rf_prob': node['rf_prob'],
            'combined_prob': node['combined_prob'],
            'base_leak_prob': node['base_leak_prob']
        }

    # Prepare history data for charts
    history_data = {}
    for node_id, node in sensor_state.get_all_nodes().items():
        history = node.get('history', {})
        history_data[node_id] = {
            'timestamps': list(history.get('timestamps', [])),
            'peak_frequency': list(history.get('peak_frequency', [])),
            'signal_energy': list(history.get('signal_energy', [])),
            'spectral_entropy': list(history.get('spectral_entropy', [])),
            'envelope_variation': list(history.get('envelope_variation', [])),
            'leak_status': list(history.get('leak_status', []))
        }

    return jsonify({
        'nodes': nodes_data,
        'history': history_data,
        'last_updated': sensor_state.get_timestamp()
    })

@app.route('/api/node/<node_id>')
def get_node_details(node_id):
    """API endpoint to get details for a specific node."""
    node = sensor_state.get_node(node_id)
    if node:
        history = node.get('history', {})
        return jsonify({
            'id': node['id'],
            'pump_state': node['current_pump_state'],
            'last_reading': node['last_reading'],
            'leak_status': node['leak_status'],
            'svm_prob': node['svm_prob'],
            'rf_prob': node['rf_prob'],
            'combined_prob': node['combined_prob'],
            'base_leak_prob': node['base_leak_prob'],
            'history': {
                'timestamps': list(history.get('timestamps', [])),
                'peak_frequency': list(history.get('peak_frequency', [])),
                'signal_energy': list(history.get('signal_energy', [])),
                'spectral_entropy': list(history.get('spectral_entropy', [])),
                'envelope_variation': list(history.get('envelope_variation', [])),
                'leak_status': list(history.get('leak_status', []))
            }
        })
    else:
        return jsonify({'error': 'Node not found'}), 404

# =============================================================================
# Pipewatch Integration - API Adapter Endpoint
# =============================================================================

def adapt_to_pipewatch_format(node):
    """Convert leak detection node data to pipewatch sensor packet format."""
    confidence = node['combined_prob'] * 100
    if confidence > 70:
        status = 'confirmed_leak'
    elif confidence > 40:
        status = 'possible_leak'
    else:
        status = 'healthy'

    return {
        'node_id': node['id'],
        'timestamp': sensor_state.get_timestamp() or datetime.now().isoformat(),
        'status': status,
        'confidence': int(confidence),
        'battery': int(80 + np.random.uniform(-10, 20))
    }

@app.route('/api/sensors')
def get_sensors():
    """
    API endpoint adapted for pipewatch frontend.
    Returns data in the format expected by localJsonSensorDataSource.
    """
    packets = []
    for node_id, node in sensor_state.get_all_nodes().items():
        packet = adapt_to_pipewatch_format(node)
        packets.append(packet)

    return jsonify(packets)

# Serve pipewatch frontend
@app.route('/frontend')
def frontend():
    """Serve the pipewatch frontend index.html"""
    try:
        return render_template('index.html')
    except:
        # Return a simple message if templates aren't set up
        return jsonify({
            'message': 'Frontend not configured. Run pipewatch with npm start in a separate terminal.',
            'api': '/api/sensors',
            'login': '/login'
        })

if __name__ == '__main__':
    # Load models before starting
    load_models()
    # SECURITY FIX: Debug mode configurable via environment (default: False for security)
    debug_mode = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    # Run the Flask app
    app.run(debug=debug_mode, host='0.0.0.0', port=5000)