import os 
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, classification_report
import joblib
import json
import os

def main():
    # Load the synthetic dataset
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_PATH = os.path.join(BASE_DIR, '..', 'data', 'synthetic_dataset.csv')
    MODEL_DIR = os.path.join(BASE_DIR, '..', 'models')
    df = pd.read_csv(DATA_PATH)

    # Features and label
    # We have 4 numeric features and one categorical feature (pump_state)
    numeric_features = ['peak_frequency', 'signal_energy', 'spectral_entropy', 'envelope_variation']
    categorical_feature = ['pump_state']

    # Extract features
    X_numeric = df[numeric_features].values

    # Use OneHotEncoder for pump_state (no ordinal assumption)
    # Categories are sorted alphabetically: ['high', 'low', 'off']
    ohe = OneHotEncoder(sparse_output=False, handle_unknown='ignore')
    X_pump = ohe.fit_transform(df[categorical_feature])

    # Combine features: 4 numeric + 3 one-hot encoded pump_state = 7 features
    X = np.hstack([X_numeric, X_pump])
    y = df['label'].values

    # Feature names for reference (after encoding)
    # OneHotEncoder puts categories in alphabetical order
    pump_feature_names = ['pump_state_high', 'pump_state_low', 'pump_state_off']
    feature_names = numeric_features + pump_feature_names
    
    print(f"Dataset shape: {X.shape}")
    print(f"Features: {feature_names}")
    print(f"Class distribution: {np.bincount(y)}")
    
    # Split into train and test (80/20, stratified by label)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # Scale features (important for SVM)
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # Train SVM (RBF kernel)
    print("\nTraining SVM (RBF kernel)...")
    svm_model = SVC(kernel='rbf', C=1.0, gamma='scale', random_state=42, probability=True)
    svm_model.fit(X_train_scaled, y_train)
    svm_pred = svm_model.predict(X_test_scaled)
    svm_prob = svm_model.predict_proba(X_test_scaled)
    
    # Train Random Forest
    print("Training Random Forest...")
    rf_model = RandomForestClassifier(n_estimators=100, random_state=42)
    rf_model.fit(X_train_scaled, y_train)
    rf_pred = rf_model.predict(X_test_scaled)
    rf_prob = rf_model.predict_proba(X_test_scaled)
    
    # Evaluate SVM
    print("\n=== SVM Evaluation ===")
    svm_accuracy = accuracy_score(y_test, svm_pred)
    svm_precision = precision_score(y_test, svm_pred)
    svm_recall = recall_score(y_test, svm_pred)
    svm_f1 = f1_score(y_test, svm_pred)
    svm_conf_matrix = confusion_matrix(y_test, svm_pred)
    
    print(f"Accuracy:  {svm_accuracy:.4f}")
    print(f"Precision: {svm_precision:.4f}")
    print(f"Recall:    {svm_recall:.4f}")
    print(f"F1 Score:  {svm_f1:.4f}")
    print("Confusion Matrix:")
    print(svm_conf_matrix)
    
    # Evaluate Random Forest
    print("\n=== Random Forest Evaluation ===")
    rf_accuracy = accuracy_score(y_test, rf_pred)
    rf_precision = precision_score(y_test, rf_pred)
    rf_recall = recall_score(y_test, rf_pred)
    rf_f1 = f1_score(y_test, rf_pred)
    rf_conf_matrix = confusion_matrix(y_test, rf_pred)
    
    print(f"Accuracy:  {rf_accuracy:.4f}")
    print(f"Precision: {rf_precision:.4f}")
    print(f"Recall:    {rf_recall:.4f}")
    print(f"F1 Score:  {rf_f1:.4f}")
    print("Confusion Matrix:")
    print(rf_conf_matrix)
    
    # Feature importances for Random Forest
    print("\n=== Random Forest Feature Importances (ranked) ===")
    importances = rf_model.feature_importances_
    feature_importance_pairs = list(zip(feature_names, importances))
    feature_importance_pairs.sort(key=lambda x: x[1], reverse=True)
    
    for feature, importance in feature_importance_pairs:
        print(f"{feature}: {importance:.4f}")
    
    # Save models and scaler
    model_dir = os.path.join(os.path.dirname(__file__), '..', 'models')
    os.makedirs(model_dir, exist_ok=True)
    joblib.dump(svm_model, os.path.join(model_dir, 'svm_model.joblib'))
    joblib.dump(rf_model, os.path.join(model_dir, 'rf_model.joblib'))
    joblib.dump(scaler, os.path.join(model_dir, 'scaler.joblib'))
    joblib.dump(ohe, os.path.join(model_dir, 'onehot_encoder.joblib'))  # Save the one-hot encoder for pump_state
    
    print("\nModels saved to ../models/")
    
    # Create evaluation report
    evaluation_report = {
        "svm": {
            "accuracy": float(svm_accuracy),
            "precision": float(svm_precision),
            "recall": float(svm_recall),
            "f1_score": float(svm_f1),
            "confusion_matrix": svm_conf_matrix.tolist()
        },
        "random_forest": {
            "accuracy": float(rf_accuracy),
            "precision": float(rf_precision),
            "recall": float(rf_recall),
            "f1_score": float(rf_f1),
            "confusion_matrix": rf_conf_matrix.tolist()
        },
        "feature_importances": [
            {"feature": feature, "importance": float(importance)}
            for feature, importance in feature_importance_pairs
        ]
    }
    
    # Save evaluation report
    report_path = os.path.join(model_dir, 'evaluation_report.json')
    with open(report_path, 'w') as f:
        json.dump(evaluation_report, f, indent=2)

    print(f"Evaluation report saved to {report_path}")

if __name__ == '__main__':
    main()
