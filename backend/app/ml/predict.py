from pathlib import Path
import joblib
from app.ml.features import extract_features
from app.core.config import RISK_THRESHOLD
MODEL=Path(__file__).resolve().parents[3]/'models'/'tracker_rf.joblib'
_model=None
def predict(domain):
    global _model
    if _model is None:
        if not MODEL.exists(): return {"domain":domain,"risk_score":0.0,"classification":"unavailable","recommended_action":"review","features":extract_features(domain),"model_version":"not-trained"}
        _model=joblib.load(MODEL)
    score=float(_model.predict_proba([extract_features(domain)])[0][1])
    return {"domain":domain,"risk_score":round(score,4),"classification":"suspicious" if score>=RISK_THRESHOLD else "likely_legitimate","recommended_action":"administrator_review" if score>=RISK_THRESHOLD else "allow_pending_rules","features":extract_features(domain),"model_version":"rf-demo-v1"}
