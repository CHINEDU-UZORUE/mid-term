import sys
import os
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.feature_engineering import FeatureEngineer
import pandas as pd

print("Loading labeled data...")
df = pd.read_csv(os.path.join(project_root, "data/processed/labeled_dataset.csv"))
print(f'Loaded {len(df)} labeled tokens')

fe = FeatureEngineer()
df_engineered = fe.create_derived_features(df)

output_path = os.path.join(project_root, "data/processed/engineered_dataset.csv")
df_engineered.to_csv(output_path, index=False)
print(f'✅ Engineered dataset saved to {output_path}')