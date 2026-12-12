# Leak Detection System - Realistic Performance Achieved

## Overview
This leak detection system has been updated to produce realistic model performance with meaningful overlap between healthy and leaking pipe classes, suitable for real-world sensor data simulation.

## Key Improvements
1. **Realistic Data Overlap**: Increased noise in synthetic data generator to create realistic class separation
2. **Appropriate Model Performance**: Models now achieve 97-98% accuracy (vs. previous unrealistic 100%)
3. **Physical Logic Preserved**: Leaks still show higher spectral entropy, envelope variation, etc.
4. **End-to-End Functionality**: Complete pipeline from data generation to prediction

## Model Performance (Test Set: 400 samples)
**SVM Classifier:**
- Accuracy: 98.00% (392/400 correct)
- Precision: 96.75%
- Recall: 96.75%
- F1-Score: 96.75%
- Misclassifications: 8 samples (4 healthy→leak, 4 leak→healthy)

**Random Forest Classifier:**
- Accuracy: 97.25% (389/400 correct)
- Precision: 95.90%
- Recall: 95.12%
- F1-Score: 95.51%
- Misclassifications: 11 samples (5 healthy→leak, 6 leak→healthy)

## Files
- `data/generate_data.py` - Synthetic data generator with realistic noise
- `data/synthetic_dataset.csv` - Generated dataset (2000 samples)
- `models/svm_model.joblib` - Trained SVM classifier
- `models/rf_model.joblib` - Trained Random Forest classifier
- `models/scaler.joblib` - Feature scaler
- `models/label_encoder.joblib` - Pump state encoder
- `models/evaluation_report.json` - Detailed performance metrics
- `backend/train_model.py` - Model training and evaluation script
- `backend/predict.py` - Prediction utility for single samples
- `backend/simulate_sensors.py` - Live sensor network simulation
- `dashboard/app.py` - Flask web dashboard for real-time monitoring

## Usage
1. Generate data: `python data/generate_data.py`
2. Train models: `python backend/train_model.py`
3. Run simulation: `python backend\simulate_sensors.py`
4. Start dashboard: `python dashboard\app.py` (visit http://localhost:5000)

The system now realistically simulates the challenges of leak detection where perfect separation is not possible, requiring ML models to learn probabilistic decision boundaries rather than deterministic rules.