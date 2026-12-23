from pathlib import Path
import pandas as pd, joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from app.ml.features import extract_features
ROOT=Path(__file__).resolve().parents[3]
DATA=ROOT/'datasets'/'training_data.csv'; MODEL=ROOT/'models'/'tracker_rf.joblib'
def train():
    df=pd.read_csv(DATA); X=[extract_features(x) for x in df.domain]; y=df.label.astype(int)
    Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.25,random_state=42,stratify=y)
    model=RandomForestClassifier(n_estimators=160,random_state=42,class_weight='balanced'); model.fit(Xtr,ytr)
    baseline=DummyClassifier(strategy='most_frequent').fit(Xtr,ytr)
    result={"random_forest":classification_report(yte,model.predict(Xte),output_dict=True,zero_division=0),"baseline":classification_report(yte,baseline.predict(Xte),output_dict=True,zero_division=0),"confusion_matrix":confusion_matrix(yte,model.predict(Xte)).tolist(),"dataset_note":"Synthetic educational demonstration dataset; not evidence of real-world generalization."}
    MODEL.parent.mkdir(exist_ok=True); joblib.dump(model,MODEL); return result
if __name__=='__main__': print(train())
