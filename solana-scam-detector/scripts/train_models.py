import sys
import os
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.train_model import ScamDetectorTrainer
from src.feature_engineering import FeatureEngineer
import pandas as pd

os.makedirs(os.path.join(project_root, 'models'), exist_ok=True)

print("Loading engineered data...")
df = pd.read_csv(os.path.join(project_root, "data/processed/engineered_dataset.csv"))
print(f'Loaded {len(df)} engineered samples')

fe = FeatureEngineer()
X, y, feature_names = fe.select_features(df, target_col='label')
X_scaled = fe.fit_transform(X)
fe.save_scaler(os.path.join(project_root, 'models/scaler.pkl'))

trainer = ScamDetectorTrainer(random_state=42)
X_train, X_test, y_train, y_test = trainer.prepare_data(X_scaled, y, test_size=0.2, use_smote=True)

print('Training models...')
trainer.train_baseline(X_train, y_train)
trainer.train_random_forest(X_train, y_train, tune=False)
trainer.train_xgboost(X_train, y_train, tune=False)
trainer.train_lightgbm(X_train, y_train)

trainer.evaluate_all_models(X_test, y_test)
trainer.plot_feature_importance(feature_names, top_n=20)
trainer.save_best_model(os.path.join(project_root, 'models/best_model.pkl'))

print('✅ Training complete!')