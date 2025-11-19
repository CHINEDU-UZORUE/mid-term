import sys
import os
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.scam_labelling import TokenLabeler
import pandas as pd

print("Loading collected data...")
df = pd.read_csv(os.path.join(project_root, "data/raw/initial_dataset.csv"))
print(f"Loaded {len(df)} tokens")

labeler = TokenLabeler()
df_labeled = labeler.label_dataset(df, method='simple')

output_path = os.path.join(project_root, "data/processed/labeled_dataset.csv")
df_labeled.to_csv(output_path, index=False)
print(f'✅ Labeled dataset saved to {output_path}')