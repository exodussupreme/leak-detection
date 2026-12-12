# Leak Detection System

## Project Structure

- **data/**          → Contains generated datasets (synthetic vibration sensor readings)
- **models/**        → Contains saved trained models (SVM and Random Forest classifiers)
- **backend/**       → Contains scripts for:
    - Data generation (`generate_data.py`)
    - Model training (`train_model.py`)
    - Live simulation and prediction (`simulate_sensors.py`)
- **dashboard/**     → Contains the Flask web dashboard app (`app.py`) for live node status
- **docs/**          → Documentation (this README and any additional notes)

## Setup

1. Navigate to the project directory:
   ```bash
   cd E:\leak-detection
   ```

2. Create and activate the virtual environment (if not already done):
   ```bash
   venv\Scripts\activate
   ```

3. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. Generate synthetic data:
   ```bash
   python backend\generate_data.py
   ```

2. Train the models:
   ```bash
   python backend\train_model.py
   ```

3. Run the sensor network simulation (which uses the trained models to predict leaks):
   ```bash
   python backend\simulate_sensors.py
   ```

4. Start the web dashboard (in a separate terminal):
   ```bash
   python dashboard\app.py
   ```
   Then open a web browser and go to `http://localhost:5000` to view the live node status.

## Notes

- The synthetic data generator creates vibration sensor readings with features that can be used to classify leak vs no-leak.
- The classical ML pipeline uses SVM and Random Forest classifiers on 4 features extracted from the sensor readings.
- The simulated sensor network consists of 2-3 nodes that generate live readings, run them through the trained model, and report leak status.
- The dashboard provides a simple web interface to monitor the status of each node in real time.