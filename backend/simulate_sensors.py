import numpy as np
import pandas as pd
import joblib
import os
import time
import random
from datetime import datetime

def generate_live_reading(pump_state, is_leak=False):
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

def load_model_components(model_dir=None):
    """Load the trained models and preprocessors."""
    if model_dir is None:
        # Get the directory where this script is located, then go up to models
        script_dir = os.path.dirname(os.path.abspath(__file__))
        model_dir = os.path.join(script_dir, '..', 'models')

    svm_model = joblib.load(os.path.join(model_dir, 'svm_model.joblib'))
    rf_model = joblib.load(os.path.join(model_dir, 'rf_model.joblib'))
    scaler = joblib.load(os.path.join(model_dir, 'scaler.joblib'))
    onehot_encoder = joblib.load(os.path.join(model_dir, 'onehot_encoder.joblib'))

    return svm_model, rf_model, scaler, onehot_encoder

def predict_leak(reading_dict, svm_model, rf_model, scaler, onehot_encoder):
    """Predict whether a reading indicates a leak using both models."""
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

    # Return results
    return {
        'svm_leak_prob': svm_prob[1],
        'svm_prediction': svm_pred,
        'rf_leak_prob': rf_prob[1],
        'rf_prediction': rf_pred,
        'combined_leak_prob': (svm_prob[1] + rf_prob[1]) / 2,
        'combined_prediction': 1 if (svm_prob[1] + rf_prob[1]) / 2 > 0.5 else 0
    }

def simulate_sensor_network(n_nodes=3, duration_seconds=60, update_interval=2):
    """Simulate a sensor network with multiple nodes generating live readings."""
    print(f"Starting sensor network simulation with {n_nodes} nodes...")
    print(f"Duration: {duration_seconds}s, Update interval: {update_interval}s")
    print("-" * 50)

    # Load models
    try:
        svm_model, rf_model, scaler, onehot_encoder = load_model_components()
        print("Models loaded successfully.")
    except Exception as e:
        print(f"Error loading models: {e}")
        print("Please train models first using backend/train_model.py")
        return

    # Node states
    nodes = []
    for i in range(n_nodes):
        # Each node has a base leak probability and pump state pattern
        nodes.append({
            'id': f'Node_{i+1}',
            'base_leak_prob': random.uniform(0.1, 0.4),  # Base probability of leak
            'current_pump_state': random.choice(['off', 'low', 'high']),
            'pump_state_duration': 0,
            'pump_state_change_interval': random.randint(5, 15),  # seconds
            'last_reading': None,
            'leak_status': False,
            'svm_prob_history': [],
            'rf_prob_history': []
        })

    start_time = time.time()
    last_update = start_time

    try:
        while time.time() - start_time < duration_seconds:
            current_time = time.time()

            # Update every update_interval seconds
            if current_time - last_update >= update_interval:
                timestamp = datetime.now().strftime("%H:%M:%S")
                print(f"\n[{timestamp}] Sensor Readings:")
                print("-" * 30)

                for node in nodes:
                    # Update pump state periodically
                    node['pump_state_duration'] += update_interval
                    if node['pump_state_duration'] >= node['pump_state_change_interval']:
                        node['current_pump_state'] = random.choice(['off', 'low', 'high'])
                        node['pump_state_duration'] = 0
                        node['pump_state_change_interval'] = random.randint(5, 15)

                    # Determine if this reading should be a leak (based on base probability)
                    is_leak = random.random() < node['base_leak_prob']

                    # Generate live reading
                    reading = generate_live_reading(
                        pump_state=node['current_pump_state'],
                        is_leak=is_leak
                    )

                    # Make prediction
                    prediction = predict_leak(
                        reading, svm_model, rf_model, scaler, onehot_encoder
                    )

                    # Store reading and prediction
                    node['last_reading'] = reading
                    node['leak_status'] = bool(prediction['combined_prediction'])
                    node['svm_prob_history'].append(prediction['svm_leak_prob'])
                    node['rf_prob_history'].append(prediction['rf_leak_prob'])

                    # Keep history limited
                    if len(node['svm_prob_history']) > 10:
                        node['svm_prob_history'] = node['svm_prob_history'][-10:]
                        node['rf_prob_history'] = node['rf_prob_history'][-10:]

                    # Display node status
                    status_indicator = "🚨 LEAK" if node['leak_status'] else "✅ HEALTHY"
                    print(f"{node['id']}: {status_indicator}")
                    print(f"  Pump: {node['current_pump_state']:>4} | "
                          f"Peak: {reading['peak_frequency']:5.1f}Hz | "
                          f"Energy: {reading['signal_energy']:5.3f} | "
                          f"Entropy: {reading['spectral_entropy']:5.3f} | "
                          f"Envelope: {reading['envelope_variation']:5.3f}")
                    print(f"  SVM Leak Prob: {prediction['svm_leak_prob']:.3f} | "
                          f"RF Leak Prob: {prediction['rf_leak_prob']:.3f} | "
                          f"Combined: {prediction['combined_leak_prob']:.3f}")
                    print()

                last_update = current_time

            time.sleep(0.1)  # Small sleep to prevent excessive CPU usage

    except KeyboardInterrupt:
        print("\nSimulation stopped by user.")
    except Exception as e:
        print(f"\nError during simulation: {e}")

    print("Simulation completed.")

if __name__ == '__main__':
    # Run the simulation
    simulate_sensor_network(n_nodes=3, duration_seconds=30, update_interval=3)