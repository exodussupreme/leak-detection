import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score
import joblib
import os

def train_models():
    # Load the synthetic dataset
    df = pd.read_csv('../data/synthetic_dataset.csv')

    # Features and label
    feature_cols = ['peak_frequency', 'signal_energy', 'spectral_entropy', 'envelope_variation']
    X = df[feature_cols].values
    y = df['label'].values

    # Split the data
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Scale features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # Train SVM
    svm_model = SVC(kernel='rbf', C=1.0, gamma='scale', random_state=42, probability=True)
    svm_model.fit(X_train_scaled, y_train)
    svm_pred = svm_model.predict(X_test_scaled)
    print("SVM Accuracy:", accuracy_score(y_test, svm_pred))

    # Train Random Forest
    rf_model = RandomForestClassifier(n_estimators=100, random_state=42)
    rf_model.fit(X_train_scaled, y_train)
    rf_pred = rf_model.predict(X_test_scaled)
    print("Random Forest Accuracy:", accuracy_score(y_test, rf_pred))

    # Save models and scaler
    os.makedirs('../models', exist_ok=True)
    joblib.dump(svm_model, '../models/svm_model.pkl')
    joblib.dump(rf_model, '../models/rf_model.pkl')
    joblib.dump(scaler, '../models/scaler.pkl')

    print("Models saved to ../models/")

if __name__ == '__main__':
    train_models()