from flask import render_template, request, flash, redirect, url_for
from app import app
from app.predict import final_kidney_prediction

# Interpretation Functions
def interpret_bp(bp):
    if bp < 90:
        return "Low Blood Pressure", "bg-danger", 20
    elif 90 <= bp < 120:
        return "Normal", "bg-success", 40
    elif 120 <= bp <= 129:
        return "Elevated", "bg-warning", 60
    elif 130 <= bp <= 139:
        return "Hypertension Stage 1", "bg-warning", 80
    else:
        return "Hypertension Stage 2", "bg-danger", 100

def interpret_glucose(value):
    if value < 70:
        return "Very Low (Hypoglycemia)", "bg-danger", 10
    elif 70 <= value < 100:
        return "Low", "bg-warning", 30
    elif 100 <= value <= 180:
        return "Normal", "bg-success", 60
    elif 180 < value <= 250:
        return "High", "bg-warning", 85
    else:
        return "Very High (Hyperglycemia)", "bg-danger", 100

def interpret_haemoglobin(hb):
    if hb < 10:
        return "Severe Anemia", "bg-danger", 20
    elif 10 <= hb < 12:
        return "Mild Anemia", "bg-warning", 50
    elif 12 <= hb <= 16.5:
        return "Normal", "bg-success", 70
    else:
        return "High", "bg-warning", 90

def interpret_sg(sg):
    if sg < 1.005:
        return "Very Dilute Urine", "bg-warning", 20
    elif 1.005 <= sg <= 1.030:
        return "Normal", "bg-success", 60
    else:
        return "Very Concentrated Urine", "bg-warning", 80

def interpret_urea(urea):
    if urea < 7:
        return "Below Normal", "bg-warning", 30
    elif 7 <= urea <= 20:
        return "Normal", "bg-success", 60
    else:
        return "Elevated (Kidney Stress)", "bg-danger", 90

def interpret_pcv(pcv):
    if pcv < 36:
        return "Low PCV (Anemia)", "bg-warning", 40
    elif 36 <= pcv <= 50:
        return "Normal", "bg-success", 70
    else:
        return "High PCV", "bg-warning", 90

def interpret_rbc(rbc):
    if rbc < 4.5:
        return "Low RBC (Anemia Risk)", "bg-warning", 30
    elif 4.5 <= rbc <= 6.0:
        return "Normal", "bg-success", 70
    else:
        return "High RBC", "bg-warning", 90

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/predict', methods=['GET', 'POST'])
def predict():
    # fields coming from the form
    fields = ['sg', 'al', 'su', 'bgr', 'bu', 'sc', 'hemo', 'pcv', 'rc', 'htn']
    form_fields = fields + ['bp']

    if request.method == 'POST':
        # Basic validation / safe extraction
        try:
            values = []
            for field in fields:
                raw = request.form.get(field, None)
                if raw is None or raw == '':
                    raise ValueError(f"Missing value for {field}")
                values.append(float(raw))

            form_values = {}
            for field in form_fields:
                raw = request.form.get(field, None)
                if raw is None or raw == '':
                    raise ValueError(f"Missing value for {field}")
                form_values[field] = float(raw)

        except ValueError as e:
            # show a friendly error and redirect back to form
            flash(str(e), 'danger')
            return redirect(url_for('predict'))

        # -----------------------
        # Call final CKD + Severity predictor
        # -----------------------
        try:
            result = final_kidney_prediction(values)
        except Exception as e:
            # handle model failure gracefully
            flash("Prediction failed: " + str(e), "danger")
            return redirect(url_for('predict'))

        # Unpack results
        classification_label = result.get("label")
        confidence = result.get("confidence")
        severity = result.get("severity")   # None if No CKD

        # -----------------------
        # Insights (these run always)
        # -----------------------
        insights = {
            'Blood Pressure (mm Hg)': interpret_bp(form_values['bp']),
            'Blood Glucose (mg/dL)': interpret_glucose(form_values['bgr']),
            'Haemoglobin (g/dL)': interpret_haemoglobin(form_values['hemo']),
            'Specific Gravity': interpret_sg(form_values['sg']),
            'Blood Urea (mg/dL)': interpret_urea(form_values['bu']),
            'Packed Cell Volume (%)': interpret_pcv(form_values['pcv']),
            'Red Blood Cell Count': interpret_rbc(form_values['rc'])
        }

        # -----------------------
        # Build recommendations based on severity (only when severity is present)
        # -----------------------
        recommendations = None
        if severity:
            sev_key = severity.lower()
            if "very low" in sev_key or "stage 1" in sev_key or "severity 1" in sev_key:
                sev_token = "low"
            elif "low" in sev_key or "stage 2" in sev_key or "severity 2" in sev_key:
                sev_token = "moderate"
            else:
                sev_token = "very_high"

            rec_map = {
                "very_low": {
                    "title": "Stage 1 – Normal / High Kidney Function",
                    "diet": [
                        "Maintain a balanced diet with fresh vegetables, fruits, whole grains.",
                        "Limit processed foods and reduce salt intake (<5g/day).",
                        "Keep hydrated but avoid over-hydration."
                    ],
                    "precautions": [
                        "Monitor kidney panel every 6–12 months.",
                        "Control blood pressure and blood sugar.",
                        "Avoid unnecessary NSAIDs and nephrotoxic drugs."
                    ],
                    "exercises": [
                        "Brisk walking 30 mins, 5 days/week.",
                        "Light strength training twice a week.",
                        "Yoga / breathing exercises to reduce stress."
                    ],
                    "urgent_symptoms": [
                        "Rapid swelling of legs/face.",
                        "Severe shortness of breath.",
                        "Very low urine output or blood in urine — consult immediately."
                    ]
                },
                "low": {
                    "title": "Stage 2 – Mild CKD",
                    "diet": [
                        "Moderate protein intake (discuss exact grams with clinician).",
                        "Reduce salt intake and avoid processed snacks.",
                        "Limit high-potassium foods if potassium is elevated."
                    ],
                    "precautions": [
                        "Frequent monitoring (every 3–6 months).",
                        "Tight control of diabetes and hypertension.",
                        "Avoid NSAIDs and check new medications with doctor."
                    ],
                    "exercises": [
                        "Moderate aerobic activity 30 mins most days.",
                        "Gentle lower-body strength exercises.",
                        "Balance and flexibility exercises (yoga/tai chi)."
                    ],
                    "urgent_symptoms": [
                        "Sudden worsening swelling.",
                        "Symptoms of infection (fever, persistent cough).",
                        "Dizziness, fainting, or very low urine output."
                    ]
                },
                "moderate": {
                    "title": "Stage 3 – Moderate CKD",
                    "diet": [
                        "Protein moderation with clinician/dietician guidance.",
                        "Limit sodium and possibly potassium; check labs first.",
                        "Avoid high-phosphate foods (cola, processed cheese)."
                    ],
                    "precautions": [
                        "Regular nephrology follow-up (as advised).",
                        "Review all medicines for kidney safety.",
                        "Vaccinations (influenza, pneumococcal) as recommended."
                    ],
                    "exercises": [
                        "Low-impact aerobic activity 20–30 mins daily.",
                        "Supervised resistance training a few times/week.",
                        "Avoid extreme exertion; stay hydrated appropriately."
                    ],
                    "urgent_symptoms": [
                        "Marked breathlessness or chest pain.",
                        "Confusion, severe nausea/vomiting.",
                        "Anuria (no urine) or gross hematuria — urgent care."
                    ]
                },
                "high": {
                    "title": "Stage 4 – Severe CKD",
                    "diet": [
                        "Strict dietary plan from renal dietician (protein, K, P, Na).",
                        "Limit fluids if advised by clinician.",
                        "Close attention to potassium-rich foods."
                    ],
                    "precautions": [
                        "Frequent labs and nephrologist visits.",
                        "Prepare for possible renal replacement planning.",
                        "Avoid any nephrotoxic drugs; check every prescription."
                    ],
                    "exercises": [
                        "Gentle, supervised low-impact exercise.",
                        "Short walks with rest breaks; avoid heavy lifting.",
                        "Focus on mobility and maintaining independence."
                    ],
                    "urgent_symptoms": [
                        "Severe fluid overload (difficulty breathing).",
                        "Rapid decline in urine output.",
                        "Severe electrolyte symptoms (palpitations, muscle weakness)."
                    ]
                },
                "very_high": {
                    "title": "Stage 5 – Kidney Failure",
                    "diet": [
                        "Immediate nephrology and dietician referral.",
                        "Strict fluid and electrolyte management per specialist.",
                        "Possible need for dialysis or transplant evaluation."
                    ],
                    "precautions": [
                        "Urgent specialist follow-up and planning.",
                        "Medication review in hospital setting if needed.",
                        "Avoid home remedies / OTC meds without nephrology approval."
                    ],
                    "exercises": [
                        "Very gentle mobility exercises as tolerated.",
                        "Focus on activities of daily living and physiotherapy advice."
                    ],
                    "urgent_symptoms": [
                        "Severe breathlessness, extreme fatigue, confusion.",
                        "Uncontrolled fluid overload or severe electrolyte imbalance.",
                        "Any rapidly worsening symptoms — go to ER immediately."
                    ]
                }
            }

            recommendations = rec_map.get(sev_token)

        # -----------------------
        # Render template with everything
        # -----------------------
        return render_template(
            'result.html',
            input_data=form_values,
            result=classification_label,
            confidence=confidence,
            severity=severity,
            insights=insights,
            recommendations=recommendations
        )

    # GET -> show form
    return render_template('predict.html')