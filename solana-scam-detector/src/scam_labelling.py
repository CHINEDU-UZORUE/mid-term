import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List
import time
import requests

class TokenLabeler:
    """
    Automatically label tokens as SCAM or LEGITIMATE based on behavior
    """
    
    def __init__(self):
        self.dexscreener_base = "https://api.dexscreener.com/latest/dex"
    
    def get_current_token_data(self, token_address: str) -> Dict:
        """Get current data for a token to compare with historical data"""
        try:
            url = f"{self.dexscreener_base}/tokens/{token_address}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                pairs = data.get('pairs', [])
                if pairs:
                    pair = max(pairs, key=lambda x: float(x.get('liquidity', {}).get('usd', 0)))
                    return {
                        'current_price': float(pair.get('priceUsd', 0)),
                        'current_liquidity': float(pair.get('liquidity', {}).get('usd', 0)),
                        'current_volume_24h': float(pair.get('volume', {}).get('h24', 0)),
                    }
            return None
        except Exception as e:
            print(f"Error fetching current data for {token_address}: {e}")
            return None
    
    def label_token_simple(self, row: pd.Series) -> int:
        """
        Simple rule-based labeling for tokens
        Returns: 1 (SCAM) or 0 (LEGITIMATE)
        
        Scam indicators:
        - Extreme price drop (>90% in 24h)
        - Very low liquidity (<$1000)
        - Zero volume after initial pump
        - Extremely high sell pressure (sells >> buys)
        """
        
        # Rule 1: Extreme price crash
        if row['price_change_24h'] < -90:
            return 1  # SCAM
        
        # Rule 2: Very low liquidity (likely rug pulled or abandoned)
        if row['liquidity_usd'] < 1000:
            return 1  # SCAM
        
        # Rule 3: Dead token (no volume, very young)
        if row['volume_24h'] < 100 and row['age_hours'] < 72:
            return 1  # SCAM
        
        # Rule 4: Extreme sell pressure
        total_txns = row['txns_24h_buys'] + row['txns_24h_sells']
        if total_txns > 0:
            sell_ratio = row['txns_24h_sells'] / total_txns
            if sell_ratio > 0.8:  # 80%+ sells
                return 1  # SCAM
        
        # Rule 5: Suspicious volume/liquidity ratio (pump & dump indicator)
        if row['liquidity_usd'] > 0:
            vol_liq_ratio = row['volume_24h'] / row['liquidity_usd']
            if vol_liq_ratio > 50:  # Volume 50x liquidity (unsustainable)
                return 1  # SCAM
        
        # If none of the scam indicators triggered, likely legitimate
        return 0  # LEGITIMATE
    
    def label_token_advanced(self, row: pd.Series, current_data: Dict = None) -> Dict:
        """
        Advanced labeling with confidence scores
        Returns: Dictionary with label and reasoning
        """
        scam_signals = []
        legit_signals = []
        
        # Check price action
        if row['price_change_24h'] < -90:
            scam_signals.append("Crashed >90% in 24h")
        elif row['price_change_24h'] > -10 and row['price_change_24h'] < 50:
            legit_signals.append("Stable price action")
        
        # Check liquidity
        if row['liquidity_usd'] < 1000:
            scam_signals.append("Very low liquidity")
        elif row['liquidity_usd'] > 10000:
            legit_signals.append("Strong liquidity")
        
        # Check volume
        if row['volume_24h'] < 100 and row['age_hours'] < 72:
            scam_signals.append("Dead token - no volume")
        elif row['volume_24h'] > 10000:
            legit_signals.append("Healthy trading volume")
        
        # Check transaction patterns
        total_txns = row['txns_24h_buys'] + row['txns_24h_sells']
        if total_txns > 0:
            sell_ratio = row['txns_24h_sells'] / total_txns
            if sell_ratio > 0.8:
                scam_signals.append("Heavy sell pressure (80%+ sells)")
            elif 0.4 <= sell_ratio <= 0.6:
                legit_signals.append("Balanced buy/sell ratio")
        
        # Check social presence
        if not row['has_website'] and not row['has_socials']:
            scam_signals.append("No website or social media")
        elif row['has_website'] and row['has_socials']:
            legit_signals.append("Has social presence")
        
        # Check volatility
        if row['liquidity_usd'] > 0:
            vol_liq_ratio = row['volume_24h'] / row['liquidity_usd']
            if vol_liq_ratio > 50:
                scam_signals.append("Unsustainable volume/liquidity ratio")
        
        # Check age
        if row['age_hours'] > 720:  # 30+ days
            legit_signals.append("Survived 30+ days")
        
        # Compare with current data if provided
        if current_data:
            price_change_since = ((current_data['current_price'] - row['price_usd']) 
                                 / row['price_usd'] * 100) if row['price_usd'] > 0 else 0
            
            if price_change_since < -80:
                scam_signals.append("Token crashed since collection")
            elif price_change_since > 0:
                legit_signals.append("Price held or increased")
        
        # Determine label
        scam_score = len(scam_signals)
        legit_score = len(legit_signals)
        
        if scam_score >= 3:
            label = 1  # SCAM
            confidence = min(0.95, 0.6 + (scam_score * 0.1))
        elif legit_score >= 3:
            label = 0  # LEGITIMATE
            confidence = min(0.95, 0.6 + (legit_score * 0.1))
        elif scam_score > legit_score:
            label = 1
            confidence = 0.6
        else:
            label = 0
            confidence = 0.6
        
        return {
            'label': label,
            'confidence': confidence,
            'scam_signals': scam_signals,
            'legit_signals': legit_signals,
            'scam_score': scam_score,
            'legit_score': legit_score
        }
    
    def label_dataset(self, 
                     df: pd.DataFrame, 
                     method: str = 'simple',
                     check_current: bool = False) -> pd.DataFrame:
        """
        Label entire dataset
        Args:
            df: DataFrame with token data
            method: 'simple' or 'advanced'
            check_current: Whether to fetch current data for comparison (slower)
        Returns:
            DataFrame with labels added
        """
        print(f"\n{'='*60}")
        print(f"Labeling dataset using {method} method")
        print(f"Check current data: {check_current}")
        print(f"{'='*60}\n")
        
        df = df.copy()
        
        if method == 'simple':
            df['label'] = df.apply(self.label_token_simple, axis=1)
            df['confidence'] = 0.8  # Default confidence
            
        elif method == 'advanced':
            labels = []
            confidences = []
            scam_signals_list = []
            
            for idx, row in df.iterrows():
                print(f"Processing {idx+1}/{len(df)}: {row['token_symbol']}")
                
                current_data = None
                if check_current:
                    current_data = self.get_current_token_data(row['token_address'])
                    time.sleep(1)  # Rate limiting
                
                result = self.label_token_advanced(row, current_data)
                labels.append(result['label'])
                confidences.append(result['confidence'])
                scam_signals_list.append('; '.join(result['scam_signals']) if result['scam_signals'] else 'None')
                
                print(f"  → Label: {'SCAM' if result['label'] else 'LEGIT'} "
                      f"(confidence: {result['confidence']:.2f})")
            
            df['label'] = labels
            df['confidence'] = confidences
            df['scam_signals'] = scam_signals_list
        
        # Add label names
        df['label_name'] = df['label'].map({0: 'LEGITIMATE', 1: 'SCAM'})
        
        # Statistics
        print(f"\n{'='*60}")
        print("LABELING SUMMARY")
        print(f"{'='*60}")
        print(f"Total tokens: {len(df)}")
        print(f"Scams detected: {(df['label'] == 1).sum()} ({(df['label'] == 1).sum()/len(df)*100:.1f}%)")
        print(f"Legitimate: {(df['label'] == 0).sum()} ({(df['label'] == 0).sum()/len(df)*100:.1f}%)")
        print(f"Average confidence: {df['confidence'].mean():.2f}")
        print(f"{'='*60}\n")
        
        return df
    
    def filter_ambiguous(self, df: pd.DataFrame, min_confidence: float = 0.7) -> pd.DataFrame:
        """Remove tokens with low confidence labels"""
        original_len = len(df)
        df_filtered = df[df['confidence'] >= min_confidence].copy()
        removed = original_len - len(df_filtered)
        
        print(f"Filtered out {removed} ambiguous tokens (confidence < {min_confidence})")
        print(f"Remaining: {len(df_filtered)} tokens")
        
        return df_filtered
    
    def balance_dataset(self, df: pd.DataFrame, method: str = 'undersample') -> pd.DataFrame:
        """
        Balance the dataset if one class dominates
        Args:
            df: Labeled dataframe
            method: 'undersample' or 'keep_all'
        """
        scam_count = (df['label'] == 1).sum()
        legit_count = (df['label'] == 0).sum()
        
        print(f"\nClass distribution before balancing:")
        print(f"  Scams: {scam_count}")
        print(f"  Legitimate: {legit_count}")
        print(f"  Ratio: 1:{legit_count/scam_count if scam_count > 0 else 0:.2f}")
        
        if method == 'undersample':
            # Undersample majority class
            min_count = min(scam_count, legit_count)
            
            scam_df = df[df['label'] == 1].sample(n=min_count, random_state=42)
            legit_df = df[df['label'] == 0].sample(n=min_count, random_state=42)
            
            balanced_df = pd.concat([scam_df, legit_df]).sample(frac=1, random_state=42).reset_index(drop=True)
            
            print(f"\nAfter undersampling:")
            print(f"  Scams: {(balanced_df['label'] == 1).sum()}")
            print(f"  Legitimate: {(balanced_df['label'] == 0).sum()}")
            
            return balanced_df
        
        return df


