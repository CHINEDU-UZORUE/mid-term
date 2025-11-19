
import requests
import time
import pandas as pd
from typing import Dict, Optional, List
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()


class SimplifiedDataCollector:
    """Collect Solana token data using DexScreener"""
    
    def __init__(self):
        self.dexscreener_base = "https://api.dexscreener.com/latest/dex"

        
    def get_token_from_dexscreener(self, token_address: str) -> Optional[Dict]:
        """
        Get comprehensive token data from DexScreener
        This is our PRIMARY data source - gets most features we need
        """
        try:
            url = f"{self.dexscreener_base}/tokens/{token_address}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                pairs = data.get('pairs', [])
                
                if not pairs:
                    return None
                
                # Get the most liquid pair (usually the main one)
                pair = max(pairs, key=lambda x: float(x.get('liquidity', {}).get('usd', 0)))
                
                # Extract all useful features
                features = {
                    # Basic info
                    'token_address': token_address,
                    'token_name': pair.get('baseToken', {}).get('name', ''),
                    'token_symbol': pair.get('baseToken', {}).get('symbol', ''),
                    'dex': pair.get('dexId', ''),
                    'pair_address': pair.get('pairAddress', ''),
                    
                    # Price & Market Data
                    'price_usd': float(pair.get('priceUsd', 0)),
                    'price_native': float(pair.get('priceNative', 0)),
                    'liquidity_usd': float(pair.get('liquidity', {}).get('usd', 0)),
                    'liquidity_base': float(pair.get('liquidity', {}).get('base', 0)),
                    'liquidity_quote': float(pair.get('liquidity', {}).get('quote', 0)),
                    'fdv': float(pair.get('fdv', 0)),
                    'market_cap': float(pair.get('marketCap', 0)),
                    
                    # Volume
                    'volume_5m': float(pair.get('volume', {}).get('m5', 0)),
                    'volume_1h': float(pair.get('volume', {}).get('h1', 0)),
                    'volume_6h': float(pair.get('volume', {}).get('h6', 0)),
                    'volume_24h': float(pair.get('volume', {}).get('h24', 0)),
                    
                    # Price Changes
                    'price_change_5m': float(pair.get('priceChange', {}).get('m5', 0)),
                    'price_change_1h': float(pair.get('priceChange', {}).get('h1', 0)),
                    'price_change_6h': float(pair.get('priceChange', {}).get('h6', 0)),
                    'price_change_24h': float(pair.get('priceChange', {}).get('h24', 0)),
                    
                    # Transaction counts
                    'txns_5m_buys': pair.get('txns', {}).get('m5', {}).get('buys', 0),
                    'txns_5m_sells': pair.get('txns', {}).get('m5', {}).get('sells', 0),
                    'txns_1h_buys': pair.get('txns', {}).get('h1', {}).get('buys', 0),
                    'txns_1h_sells': pair.get('txns', {}).get('h1', {}).get('sells', 0),
                    'txns_6h_buys': pair.get('txns', {}).get('h6', {}).get('buys', 0),
                    'txns_6h_sells': pair.get('txns', {}).get('h6', {}).get('sells', 0),
                    'txns_24h_buys': pair.get('txns', {}).get('h24', {}).get('buys', 0),
                    'txns_24h_sells': pair.get('txns', {}).get('h24', {}).get('sells', 0),
                    
                    # Timing
                    'pair_created_at': pair.get('pairCreatedAt', 0),
                    'age_hours': (int(time.time() * 1000) - pair.get('pairCreatedAt', 0)) / (1000 * 3600) if pair.get('pairCreatedAt') else 0,
                    
                    # Social & Info
                    'website': pair.get('info', {}).get('websites', [{}])[0].get('url', '') if pair.get('info', {}).get('websites') else '',
                    'has_website': bool(pair.get('info', {}).get('websites')),
                    'has_socials': bool(pair.get('info', {}).get('socials')),
                    
                    # Collection timestamp
                    'collected_at': datetime.now().isoformat()
                }
                
                return features
                
            return None
            
        except Exception as e:
            print(f"Error fetching from DexScreener for {token_address}: {e}")
            return None
    
    
    
    def collect_token_features(self, token_address: str) -> Optional[Dict]:
        """
        Collect all features for a single token
        Args:
            token_address: Solana token address
            
        Returns:
            Dictionary with all features or None if failed
        """
        print(f"Collecting data for {token_address}...")
        
        # Get primary data from DexScreener
        dex_features = self.get_token_from_dexscreener(token_address)
        
        if not dex_features:
            print(f"  ❌ Failed to get data from DexScreener")
            return None
        
        print(f"  ✅ Got DexScreener data")
        
        return dex_features
    
    def get_new_tokens_dexscreener(self, chain: str = "solana", hours_ago: int = 24, min_liquidity: float = 1000) -> List[str]:
        """
        Get newly created tokens from DexScreener
        Args:
            chain: Blockchain (default: solana)
            hours_ago: How far back to look
            min_liquidity: Minimum liquidity in USD to filter out dust
        Returns:
            List of token addresses
        """
        try:
            # DexScreener latest pairs endpoint
            url = f"{self.dexscreener_base}/pairs/{chain}"
            response = requests.get(url, timeout=10)
            
            if response.status_code != 200:
                print(f"Failed to fetch pairs: {response.status_code}")
                return []
            
            data = response.json()
            pairs = data.get('pairs', [])
            
            # Filter for recent tokens with sufficient liquidity
            cutoff_time = int((datetime.now() - timedelta(hours=hours_ago)).timestamp() * 1000)
            
            filtered_tokens = []
            for pair in pairs:
                created_at = pair.get('pairCreatedAt', 0)
                liquidity = float(pair.get('liquidity', {}).get('usd', 0))
                token_address = pair.get('baseToken', {}).get('address')
                
                if (created_at > cutoff_time and 
                    liquidity >= min_liquidity and 
                    token_address):
                    filtered_tokens.append(token_address)
            
            # Remove duplicates
            unique_tokens = list(set(filtered_tokens))
            print(f"Found {len(unique_tokens)} tokens created in last {hours_ago} hours")
            
            return unique_tokens
            
        except Exception as e:
            print(f"Error getting new tokens: {e}")
            return []
    
    def search_tokens_by_keyword(self, keyword: str = "pump") -> List[str]:
        """
        Search for tokens by keyword (useful for finding pump.fun tokens)
        """
        try:
            url = f"{self.dexscreener_base}/search"
            params = {'q': keyword}
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                pairs = data.get('pairs', [])
                
                # Filter for Solana only
                solana_tokens = [
                    pair.get('baseToken', {}).get('address')
                    for pair in pairs
                    if pair.get('chainId') == 'solana' and pair.get('baseToken', {}).get('address')
                ]
                
                return list(set(solana_tokens))
            
            return []
            
        except Exception as e:
            print(f"Error searching tokens: {e}")
            return []
    
    def collect_dataset(self, 
                       token_addresses: List[str], 
                       output_file: str = "data/raw/token_data.csv",
                       batch_size: int = 10) -> pd.DataFrame:
        """
        Collect features for multiple tokens and save to CSV
        Args:
            token_addresses: List of token addresses
            output_file: Output CSV file path
           
            batch_size: Save progress every N tokens
        Returns:
            DataFrame with collected data
        """
        all_features = []
        failed_tokens = []
        
        print(f"\n{'='*60}")
        print(f"Starting data collection for {len(token_addresses)} tokens")
        print(f"{'='*60}\n")
        
        for i, address in enumerate(token_addresses, 1):
            print(f"\n[{i}/{len(token_addresses)}] Processing: {address[:8]}...")
            
            try:
                features = self.collect_token_features(address)
                
                if features:
                    all_features.append(features)
                    print(f"  ✅ Success - Total collected: {len(all_features)}")
                else:
                    failed_tokens.append(address)
                    print(f"  ❌ Failed")
                
                # Save progress periodically
                if i % batch_size == 0 and all_features:
                    df = pd.DataFrame(all_features)
                    df.to_csv(output_file, index=False)
                    print(f"\n💾 Progress saved: {len(all_features)} tokens → {output_file}")
                
                # Rate limiting
                time.sleep(0.5)
                
            except Exception as e:
                print(f"  ❌ Error: {e}")
                failed_tokens.append(address)
                continue
        
        # Final save
        if all_features:
            df = pd.DataFrame(all_features)
            df.to_csv(output_file, index=False)
            
            print(f"\n{'='*60}")
            print(f"✅ COLLECTION COMPLETE")
            print(f"{'='*60}")
            print(f"Total tokens collected: {len(all_features)}")
            print(f"Failed tokens: {len(failed_tokens)}")
            print(f"Success rate: {len(all_features)/(len(all_features)+len(failed_tokens))*100:.1f}%")
            print(f"Output file: {output_file}")
            print(f"{'='*60}\n")
            
            return df
        else:
            print("❌ No data collected!")
            return pd.DataFrame()


# Example usage
if __name__ == "__main__":
    collector = SimplifiedDataCollector()
    
    # Test with a single well-known token
    test_token = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"  # USDC
    print("Testing with USDC token...\n")
    features = collector.collect_token_features(test_token)
    
    if features:
        print("\n✅ Sample features collected:")
        for key, value in list(features.items())[:15]:  # Show first 15 features
            print(f"  {key}: {value}")
        print(f"  ... and {len(features)-15} more features")
    else:
        print("❌ Test failed")
    

    



