import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, LabelEncoder
import joblib

class FeatureEngineer:
    """
    Create and transform features for the ML model
    """
    
    def __init__(self):
        self.scaler = StandardScaler()
        self.feature_names = []
    
    def create_derived_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create additional features from existing ones
        """
        df = df.copy()
        
        print("Creating derived features...")
        
        # 1. Buy/Sell Ratios
        df['buy_sell_ratio_24h'] = np.where(
            df['txns_24h_sells'] > 0,
            df['txns_24h_buys'] / df['txns_24h_sells'],
            df['txns_24h_buys']  # If no sells, use buy count
        )
        
        df['buy_sell_ratio_1h'] = np.where(
            df['txns_1h_sells'] > 0,
            df['txns_1h_buys'] / df['txns_1h_sells'],
            df['txns_1h_buys']
        )
        
        # 2. Volume to Liquidity Ratios
        df['volume_liquidity_ratio'] = np.where(
            df['liquidity_usd'] > 0,
            df['volume_24h'] / df['liquidity_usd'],
            0
        )
        
        # 3. Price Volatility Score (higher = more volatile)
        df['price_volatility_score'] = (
            abs(df['price_change_5m']) + 
            abs(df['price_change_1h']) + 
            abs(df['price_change_6h'])
        ) / 3
        
        # 4. Price Momentum (direction of change)
        df['price_momentum'] = (
            df['price_change_5m'] * 0.1 +
            df['price_change_1h'] * 0.3 +
            df['price_change_24h'] * 0.6
        )
        
        # 5. Transaction Activity Score
        df['total_txns_24h'] = df['txns_24h_buys'] + df['txns_24h_sells']
        df['total_txns_1h'] = df['txns_1h_buys'] + df['txns_1h_sells']
        
        df['txn_activity_score'] = (
            df['total_txns_1h'] * 0.3 +
            df['total_txns_24h'] * 0.7
        )
        
        # 6. Sell Pressure (percentage of transactions that are sells)
        df['sell_pressure_24h'] = np.where(
            df['total_txns_24h'] > 0,
            df['txns_24h_sells'] / df['total_txns_24h'],
            0.5  # Neutral if no transactions
        )
        
        # 7. Liquidity per transaction (how much liquidity per trade)
        df['liquidity_per_txn'] = np.where(
            df['total_txns_24h'] > 0,
            df['liquidity_usd'] / df['total_txns_24h'],
            0
        )
        
        # 8. Age-adjusted metrics
        df['age_days'] = df['age_hours'] / 24
        
        df['volume_per_day'] = np.where(
            df['age_days'] > 0,
            df['volume_24h'] / df['age_days'],
            df['volume_24h']
        )
        
        # 9. Market Cap to Liquidity Ratio
        df['mcap_liquidity_ratio'] = np.where(
            df['liquidity_usd'] > 0,
            df['market_cap'] / df['liquidity_usd'],
            0
        )
        
        # 10. Social Presence Score
        df['social_score'] = (
            df['has_website'].astype(int) + 
            df['has_socials'].astype(int)
        )
        
        # 11. Recent Activity (short-term vs long-term)
        df['recent_activity_ratio'] = np.where(
            df['volume_24h'] > 0,
            df['volume_1h'] / (df['volume_24h'] / 24),
            1
        )
        
        # 12. Liquidity Stability (FDV/Liquidity)
        df['liquidity_stability'] = np.where(
            df['liquidity_usd'] > 0,
            df['fdv'] / df['liquidity_usd'],
            0
        )
        
        # 13. Log transformations for skewed features
        df['log_liquidity'] = np.log1p(df['liquidity_usd'])
        df['log_volume'] = np.log1p(df['volume_24h'])
        df['log_market_cap'] = np.log1p(df['market_cap'])
        
        # 14. Binary flags
        df['is_very_young'] = (df['age_hours'] < 24).astype(int)
        df['is_low_liquidity'] = (df['liquidity_usd'] < 5000).astype(int)
        df['is_high_sell_pressure'] = (df['sell_pressure_24h'] > 0.7).astype(int)
        df['has_extreme_volatility'] = (df['price_volatility_score'] > 50).astype(int)
        
        print(f"✅ Created {14} groups of derived features")
        
        return df
    
    def select_features(self, df: pd.DataFrame, target_col: str = 'label') -> tuple:
        """
        Select relevant features for modeling
        Returns: (X, y, feature_names)
        """
        # Features to EXCLUDE (non-predictive or leaky)
        exclude_cols = [
            'token_address', 'token_name', 'token_symbol', 'dex', 'pair_address',
            'pair_created_at', 'collected_at', 'timestamp',
            'website',  # Text field
            target_col, 'label_name', 'confidence', 'scam_signals',  # Target and meta
            'coingecko_id'  # If present
        ]
        
        # Select numeric features
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        feature_cols = [col for col in numeric_cols if col not in exclude_cols]
        
        # Remove features with too many missing values
        missing_pct = df[feature_cols].isnull().sum() / len(df)
        valid_features = missing_pct[missing_pct < 0.3].index.tolist()
        
        print(f"\nFeature Selection:")
        print(f"  Total numeric columns: {len(numeric_cols)}")
        print(f"  After excluding meta columns: {len(feature_cols)}")
        print(f"  After removing high-missing features: {len(valid_features)}")
        
        # Get X and y
        X = df[valid_features].copy()
        y = df[target_col].copy()
        
        # Fill remaining missing values
        X = X.fillna(X.median())
        
        # Handle infinities
        X = X.replace([np.inf, -np.inf], np.nan)
        X = X.fillna(0)
        
        self.feature_names = valid_features
        
        print(f"\n✅ Final feature set: {len(self.feature_names)} features")
        
        return X, y, self.feature_names
    
    def get_feature_importance_names(self) -> list:
        """Get list of feature names (for model interpretation)"""
        return self.feature_names
    
    def fit_transform(self, X: pd.DataFrame) -> np.ndarray:
        """Fit scaler and transform features"""
        print("\nScaling features...")
        X_scaled = self.scaler.fit_transform(X)
        print("✅ Features scaled")
        return X_scaled
    
    def transform(self, X: pd.DataFrame) -> np.ndarray:
        """Transform features using fitted scaler"""
        return self.scaler.transform(X)
    
    def save_scaler(self, filepath: str = "models/scaler.pkl"):
        """Save fitted scaler"""
        joblib.dump(self.scaler, filepath)
        print(f"✅ Scaler saved to {filepath}")
    
    def load_scaler(self, filepath: str = "models/scaler.pkl"):
        """Load fitted scaler"""
        self.scaler = joblib.load(filepath)
        print(f"✅ Scaler loaded from {filepath}")
    
    def get_feature_summary(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Get summary statistics for all features
        """
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        summary = pd.DataFrame({
            'feature': numeric_cols,
            'mean': df[numeric_cols].mean(),
            'std': df[numeric_cols].std(),
            'min': df[numeric_cols].min(),
            'max': df[numeric_cols].max(),
            'missing_pct': (df[numeric_cols].isnull().sum() / len(df) * 100)
        })
        
        return summary.sort_values('missing_pct', ascending=False)
