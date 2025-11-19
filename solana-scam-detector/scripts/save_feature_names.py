import sys
import os

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

import joblib
from src.feature_engineering import FeatureEngineer
import pandas as pd

os.makedirs(os.path.join(project_root, "models"), exist_ok=True)

print("Loading engineered dataset...")
df = pd.read_csv(os.path.join(project_root, "data/processed/engineered_dataset.csv"))

print("Extracting feature names...")
fe = FeatureEngineer()
X, y, feature_names = fe.select_features(df, target_col='label')

print(f"Saving {len(feature_names)} feature names...")
joblib.dump(feature_names, os.path.join(project_root, "models/feature_names.pkl"))

print("✅ Feature names saved to models/feature_names.pkl")
print("\nFeature list:")
for i, name in enumerate(feature_names[:20], 1):
    print(f"  {i}. {name}")
if len(feature_names) > 20:
    print(f"  ... and {len(feature_names)-20} more")