import pickle
import numpy as np
import os

# -----------------------------
# LOAD CKD CLASSIFICATION MODEL
# -----------------------------
ckd_model_path = os.path.join(os.path.dirname(__file__), 'model', 'lsvm_model.sav')
with open(ckd_model_path, 'rb') as file:
    ckd_model = pickle.load(file)

# -----------------------------
# LOAD SEVERITY MODEL
# -----------------------------
severity_model_path = os.path.join(os.path.dirname(__file__), 'model', 'dt_model_cluster.sav')
with open(severity_model_path, 'rb') as file:
    severity_model = pickle.load(file)

# -----------------------------
# FINAL PREDICTION FUNCTION
# -----------------------------
def final_kidney_prediction(features):

    # Convert input to array
    input_features = np.array(features).reshape(1, -1)

    # -----------------------------
    # 1) CLASSIFICATION STEP (CKD / NO CKD)
    # -----------------------------
    ckd_pred = ckd_model.predict(input_features)[0]

    # Confidence (optional)
    if hasattr(ckd_model, 'predict_proba'):
        confidence = round(np.max(ckd_model.predict_proba(input_features)) * 100, 2)
    else:
        confidence = None

    # -----------------------------
    # If NO CKD → Return only this result
    # -----------------------------
    if ckd_pred == 0:
        return {
            "label": "No Kidney Disease Detected",
            "confidence": confidence,
            "severity": None
        }

    # -----------------------------
    # If CKD Detected → Go to severity model
    # -----------------------------
    severity_pred = severity_model.predict(input_features)[0]

    severity_mapping = {
        0: "Low Severity",
        1: "Moderate Severity",
        2: "High Severity"
    }

    severity_label = severity_mapping.get(severity_pred, "Unknown Severity")

    return {
        "label": "Kidney Disease Detected",
        "confidence": confidence,
        "severity": severity_label
    }
