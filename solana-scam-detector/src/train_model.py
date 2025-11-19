import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    classification_report, confusion_matrix, 
    roc_auc_score, roc_curve, precision_recall_curve,
    accuracy_score, precision_score, recall_score, f1_score
)
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from imblearn.over_sampling import SMOTE
import joblib
import matplotlib.pyplot as plt
import seaborn as sns

class ScamDetectorTrainer:
    """
    Train and evaluate scam detection models
    """
    
    def __init__(self, random_state=42):
        self.random_state = random_state
        self.models = {}
        self.results = {}
        self.best_model = None
        self.best_model_name = None
    
    def prepare_data(self, X, y, test_size=0.2, use_smote=True):
        """
        Split data and optionally apply SMOTE
        """
        print("\n" + "="*60)
        print("DATA PREPARATION")
        print("="*60)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=self.random_state, stratify=y
        )
        
        print(f"\nOriginal split:")
        print(f"  Training set: {X_train.shape[0]} samples")
        print(f"  Test set: {X_test.shape[0]} samples")
        print(f"  Train class distribution: {np.bincount(y_train)}")
        print(f"  Test class distribution: {np.bincount(y_test)}")
        
        # Apply SMOTE to training data
        if use_smote:
            print(f"\nApplying SMOTE to balance training data...")
            smote = SMOTE(random_state=self.random_state)
            X_train, y_train = smote.fit_resample(X_train, y_train)
            print(f"  After SMOTE: {X_train.shape[0]} samples")
            print(f"  Class distribution: {np.bincount(y_train)}")
        
        return X_train, X_test, y_train, y_test
    
    def train_baseline(self, X_train, y_train):
        """Train Logistic Regression baseline"""
        print("\n" + "="*60)
        print("TRAINING: Logistic Regression (Baseline)")
        print("="*60)
        
        model = LogisticRegression(
            random_state=self.random_state,
            max_iter=1000,
            class_weight='balanced'
        )
        
        model.fit(X_train, y_train)
        self.models['logistic_regression'] = model
        
        print("✅ Logistic Regression trained")
        return model
    
    def train_random_forest(self, X_train, y_train, tune=False):
        """Train Random Forest"""
        print("\n" + "="*60)
        print("TRAINING: Random Forest")
        print("="*60)
        
        if tune:
            print("Grid searching hyperparameters...")
            param_grid = {
                'n_estimators': [100, 200],
                'max_depth': [10, 20, None],
                'min_samples_split': [2, 5],
                'min_samples_leaf': [1, 2]
            }
            
            rf = RandomForestClassifier(random_state=self.random_state, class_weight='balanced')
            grid_search = GridSearchCV(rf, param_grid, cv=3, scoring='recall', n_jobs=-1)
            grid_search.fit(X_train, y_train)
            
            model = grid_search.best_estimator_
            print(f"Best parameters: {grid_search.best_params_}")
        else:
            model = RandomForestClassifier(
                n_estimators=200,
                max_depth=20,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=self.random_state,
                class_weight='balanced',
                n_jobs=-1
            )
            model.fit(X_train, y_train)
        
        self.models['random_forest'] = model
        print("✅ Random Forest trained")
        return model
    
    def train_xgboost(self, X_train, y_train, tune=False):
        """Train XGBoost"""
        print("\n" + "="*60)
        print("TRAINING: XGBoost")
        print("="*60)
        
        # Calculate scale_pos_weight for imbalanced data
        neg_count = np.sum(y_train == 0)
        pos_count = np.sum(y_train == 1)
        scale_pos_weight = neg_count / pos_count if pos_count > 0 else 1
        
        if tune:
            print("Grid searching hyperparameters...")
            param_grid = {
                'max_depth': [3, 5, 7],
                'learning_rate': [0.01, 0.1, 0.3],
                'n_estimators': [100, 200],
                'subsample': [0.8, 1.0]
            }
            
            xgb = XGBClassifier(
                random_state=self.random_state,
                scale_pos_weight=scale_pos_weight,
                use_label_encoder=False,
                eval_metric='logloss'
            )
            
            grid_search = GridSearchCV(xgb, param_grid, cv=3, scoring='recall', n_jobs=-1)
            grid_search.fit(X_train, y_train)
            
            model = grid_search.best_estimator_
            print(f"Best parameters: {grid_search.best_params_}")
        else:
            model = XGBClassifier(
                max_depth=5,
                learning_rate=0.1,
                n_estimators=200,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=self.random_state,
                scale_pos_weight=scale_pos_weight,
                use_label_encoder=False,
                eval_metric='logloss'
            )
            model.fit(X_train, y_train)
        
        self.models['xgboost'] = model
        print("✅ XGBoost trained")
        return model
    
    def train_lightgbm(self, X_train, y_train):
        """Train LightGBM"""
        print("\n" + "="*60)
        print("TRAINING: LightGBM")
        print("="*60)
        
        model = LGBMClassifier(
            max_depth=5,
            learning_rate=0.1,
            n_estimators=200,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=self.random_state,
            class_weight='balanced',
            verbose=-1
        )
        
        model.fit(X_train, y_train)
        self.models['lightgbm'] = model
        
        print("✅ LightGBM trained")
        return model
    
    def evaluate_model(self, model, model_name, X_test, y_test):
        """Evaluate a single model"""
        print(f"\n{'='*60}")
        print(f"EVALUATION: {model_name}")
        print(f"{'='*60}")
        
        # Predictions
        y_pred = model.predict(X_test)
        y_pred_proba = model.predict_proba(X_test)[:, 1]
        
        # Metrics
        accuracy = accuracy_score(y_test, y_pred)
        precision = precision_score(y_test, y_pred)
        recall = recall_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred)
        roc_auc = roc_auc_score(y_test, y_pred_proba)
        
        print(f"\nMetrics:")
        print(f"  Accuracy:  {accuracy:.4f}")
        print(f"  Precision: {precision:.4f}")
        print(f"  Recall:    {recall:.4f} ⭐ (Most Important)")
        print(f"  F1-Score:  {f1:.4f}")
        print(f"  ROC-AUC:   {roc_auc:.4f}")
        
        print(f"\nClassification Report:")
        print(classification_report(y_test, y_pred, target_names=['Legitimate', 'Scam']))
        
        print(f"\nConfusion Matrix:")
        cm = confusion_matrix(y_test, y_pred)
        print(f"  True Negatives:  {cm[0,0]}")
        print(f"  False Positives: {cm[0,1]} (Legit flagged as scam)")
        print(f"  False Negatives: {cm[1,0]} (Scam missed) ⚠️")
        print(f"  True Positives:  {cm[1,1]}")
        
        # Store results
        self.results[model_name] = {
            'accuracy': accuracy,
            'precision': precision,
            'recall': recall,
            'f1': f1,
            'roc_auc': roc_auc,
            'confusion_matrix': cm,
            'y_pred': y_pred,
            'y_pred_proba': y_pred_proba
        }
        
        return self.results[model_name]
    
    def evaluate_all_models(self, X_test, y_test):
        """Evaluate all trained models"""
        print("\n" + "="*60)
        print("EVALUATING ALL MODELS")
        print("="*60)
        
        for model_name, model in self.models.items():
            self.evaluate_model(model, model_name, X_test, y_test)
        
        # Summary comparison
        self.print_model_comparison()
    
    def print_model_comparison(self):
        """Print comparison of all models"""
        print("\n" + "="*60)
        print("MODEL COMPARISON")
        print("="*60)
        
        comparison_df = pd.DataFrame({
            'Model': list(self.results.keys()),
            'Accuracy': [r['accuracy'] for r in self.results.values()],
            'Precision': [r['precision'] for r in self.results.values()],
            'Recall': [r['recall'] for r in self.results.values()],
            'F1-Score': [r['f1'] for r in self.results.values()],
            'ROC-AUC': [r['roc_auc'] for r in self.results.values()]
        })
        
        print("\n", comparison_df.to_string(index=False))
        
        # Find best model (prioritize recall)
        best_idx = comparison_df['Recall'].idxmax()
        self.best_model_name = comparison_df.loc[best_idx, 'Model']
        self.best_model = self.models[self.best_model_name]
        
        print(f"\n⭐ Best Model (by Recall): {self.best_model_name}")
        print(f"   Recall: {comparison_df.loc[best_idx, 'Recall']:.4f}")
        print(f"   Precision: {comparison_df.loc[best_idx, 'Precision']:.4f}")
    
    def plot_feature_importance(self, feature_names, top_n=20):
        """Plot feature importance for tree-based models"""
        if self.best_model_name in ['random_forest', 'xgboost', 'lightgbm']:
            print(f"\nPlotting feature importance for {self.best_model_name}...")
            
            importances = self.best_model.feature_importances_
            indices = np.argsort(importances)[::-1][:top_n]
            
            plt.figure(figsize=(10, 8))
            plt.title(f'Top {top_n} Feature Importances - {self.best_model_name}')
            plt.barh(range(top_n), importances[indices])
            plt.yticks(range(top_n), [feature_names[i] for i in indices])
            plt.xlabel('Importance')
            plt.tight_layout()
            plt.savefig('models/feature_importance.png', dpi=300, bbox_inches='tight')
            print("✅ Feature importance plot saved to models/feature_importance.png")
            plt.close()
    
    def save_best_model(self, filepath="models/best_model.pkl"):
        """Save the best model"""
        if self.best_model:
            joblib.dump(self.best_model, filepath)
            print(f"\n✅ Best model ({self.best_model_name}) saved to {filepath}")
            
            # Save model metadata
            metadata = {
                'model_name': self.best_model_name,
                'metrics': self.results[self.best_model_name]
            }
            joblib.dump(metadata, filepath.replace('.pkl', '_metadata.pkl'))
            print(f"✅ Model metadata saved")
        else:
            print("❌ No best model found. Train models first.")
    
    def load_model(self, filepath="models/best_model.pkl"):
        """Load a saved model"""
        self.best_model = joblib.load(filepath)
        metadata = joblib.load(filepath.replace('.pkl', '_metadata.pkl'))
        self.best_model_name = metadata['model_name']
        print(f"✅ Loaded {self.best_model_name} from {filepath}")
        return self.best_model


# Example usage
if __name__ == "__main__":
    # Load engineered data
    df = pd.read_csv("data/processed/engineered_dataset.csv")
    
    # Prepare features
    from feature_engineering import FeatureEngineer
    fe = FeatureEngineer()
    X, y, feature_names = fe.select_features(df, target_col='label')
    X_scaled = fe.fit_transform(X)
    
    # Initialize trainer
    trainer = ScamDetectorTrainer(random_state=42)
    
    # Prepare data
    X_train, X_test, y_train, y_test = trainer.prepare_data(
        X_scaled, y, test_size=0.2, use_smote=True
    )
    
    # Train models
    trainer.train_baseline(X_train, y_train)
    trainer.train_random_forest(X_train, y_train, tune=False)
    trainer.train_xgboost(X_train, y_train, tune=False)
    trainer.train_lightgbm(X_train, y_train)
    
    # Evaluate all models
    trainer.evaluate_all_models(X_test, y_test)
    
    # Plot feature importance
    trainer.plot_feature_importance(feature_names, top_n=20)
    
    # Save best model
    trainer.save_best_model("models/best_model.pkl")
    
    print("\n" + "="*60)
    print("✅ TRAINING COMPLETE")
    print("="*60)