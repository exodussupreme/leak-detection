import joblib
import numpy as np
import os

def load_model(model_type='svm'):
    """
    Load a saved model and associated preprocessors.

    Args:
        model_type (str): 'svm' or 'rf' for Random Forest

    Returns:
        tuple: (model, scaler, onehot_encoder)
    """
    model_dir = os.path.join(os.path.dirname(__file__), '..', 'models')

    # Load the model
    if model_type.lower() == 'svm':
        model = joblib.load(os.path.join(model_dir, 'svm_model.joblib'))
    elif model_type.lower() == 'rf' or model_type.lower() == 'random_forest':
        model = joblib.load(os.path.join(model_dir, 'rf_model.joblib'))
    else:
        raise ValueError("model_type must be 'svm' or 'rf'")

    # Load preprocessors
    scaler = joblib.load(os.path.join(model_dir, 'scaler.joblib'))
    onehot_encoder = joblib.load(os.path.join(model_dir, 'onehot_encoder.joblib'))

    return model, scaler, onehot_encoder

def encode_pump_state(onehot_encoder, pump_state):
    """
    One-hot encode pump_state using the fitted encoder.

    Args:
        onehot_encoder: Fitted OneHotEncoder
        pump_state (str): 'off', 'low', or 'high'

    Returns:
        np.array: One-hot encoded array of shape (1, 3)
    """
    return onehot_encoder.transform([[pump_state]])

def predict_leak(features, model_type='svm'):
    """
    Predict whether a feature vector indicates a leak.

    Args:
        features (dict or list): Feature vector. If dict, should contain:
            - peak_frequency (float)
            - signal_energy (float)
            - spectral_entropy (float)
            - envelope_variation (float)
            - pump_state (str: 'off', 'low', or 'high')
        If list, should be in order: [peak_frequency, signal_energy, spectral_entropy, envelope_variation, pump_state_off, pump_state_low, pump_state_high]
        model_type (str): 'svm' or 'rf' for Random Forest

    Returns:
        tuple: (prediction, confidence)
            prediction (int): 0 for healthy, 1 for leak
            confidence (float): Probability of the predicted class
    """
    # Load model and preprocessors
    model, scaler, onehot_encoder = load_model(model_type)

    # Process features
    if isinstance(features, dict):
        # Extract numeric features
        numeric_features = [
            features['peak_frequency'],
            features['signal_energy'],
            features['spectral_entropy'],
            features['envelope_variation']
        ]
        # One-hot encode pump_state
        pump_state_onehot = onehot_encoder.transform([[features['pump_state']]])
        # Combine: 4 numeric + 3 one-hot = 7 features
        feature_vector = np.hstack([numeric_features, pump_state_onehot[0]]).reshape(1, -1)
    elif isinstance(features, list):
        # Assume already in correct order: 7 features (4 numeric + 3 one-hot)
        feature_vector = np.array(features).reshape(1, -1)
    else:
        raise ValueError("features must be a dict or list")

    # Scale features
    features_scaled = scaler.transform(feature_vector)

    # Make prediction
    prediction = model.predict(features_scaled)[0]
    probabilities = model.predict_proba(features_scaled)[0]
    confidence = np.max(probabilities)  # Probability of the predicted class

    return int(prediction), float(confidence)

def predict_leak_with_details(features, model_type='svm'):
    """
    Predict leak with detailed output including probabilities for both classes.

    Args:
        features (dict or list): Feature vector (same format as predict_leak)
        model_type (str): 'svm' or 'rf' for Random Forest

    Returns:
        dict: Contains prediction, confidence, and class probabilities
    """
    # Load model and preprocessors
    model, scaler, onehot_encoder = load_model(model_type)

    # Process features
    if isinstance(features, dict):
        # Extract numeric features
        numeric_features = [
            features['peak_frequency'],
            features['signal_energy'],
            features['spectral_entropy'],
            features['envelope_variation']
        ]
        # One-hot encode pump_state
        pump_state_onehot = onehot_encoder.transform([[features['pump_state']]])
        # Combine: 4 numeric + 3 one-hot = 7 features
        feature_vector = np.hstack([numeric_features, pump_state_onehot[0]]).reshape(1, -1)
    elif isinstance(features, list):
        # Assume already in correct order: 7 features (4 numeric + 3 one-hot)
        feature_vector = np.array(features).reshape(1, -1)
    else:
        raise ValueError("features must be a dict or list")

    # Scale features
    features_scaled = scaler.transform(feature_vector)

    # Make prediction
    prediction = model.predict(features_scaled)[0]
    probabilities = model.predict_proba(features_scaled)[0]
    confidence = np.max(probabilities)  # Probability of the predicted class

    return {
        'prediction': int(prediction),  # 0: healthy, 1: leak
        'confidence': float(confidence),
        'probability_healthy': float(probabilities[0]),
        'probability_leak': float(probabilities[1]),
        'model_type': model_type
    }

# Example usage
if __name__ == '__main__':
    # Example feature vector as dict
    example_features = {
        'peak_frequency': 62.5,
        'signal_energy': 1.2,
        'spectral_entropy': 0.35,
        'envelope_variation': 0.18,
        'pump_state': 'high'
    }

    print("Example prediction:")
    print(f"Features: {example_features}")

    # Test with SVM
    pred_svm, conf_svm = predict_leak(example_features, 'svm')
    print(f"SVM - Prediction: {'Leak' if pred_svm == 1 else 'Healthy'}, Confidence: {conf_svm:.3f}")

    # Test with Random Forest
    pred_rf, conf_rf = predict_leak(example_features, 'rf')
    print(f"RF - Prediction: {'Leak' if pred_rf == 1 else 'Healthy'}, Confidence: {conf_rf:.3f}")

    # Detailed prediction
    details = predict_leak_with_details(example_features, 'svm')
    print(f"\nDetailed SVM output:")
    print(f"  Prediction: {details['prediction']} ({'Leak' if details['prediction'] == 1 else 'Healthy'})")
    print(f"  Confidence: {details['confidence']:.3f}")
    print(f"  P(Healthy): {details['probability_healthy']:.3f}")
    print(f"  P(Leak): {details['probability_leak']:.3f}")