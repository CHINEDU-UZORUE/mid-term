from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
import joblib
import numpy as np
import pandas as pd
from datetime import datetime
import uvicorn
import os
import sys

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

# Import our custom modules
from src.data_collection import SimplifiedDataCollector
from src.feature_engineering import FeatureEngineer

# Initialize FastAPI app
app = FastAPI(
    title="Solana Token Scam Detector API",
    description="Machine Learning API to detect potential scam tokens on Solana blockchain",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables
model = None
scaler = None
feature_engineer = None
data_collector = None
feature_names = None

@app.on_event("startup")
async def load_model_components():
    """Load ML model and preprocessing components"""
    global model, scaler, feature_engineer, data_collector, feature_names
    
    try:
        model = joblib.load("models/best_model.pkl")
        print("✅ Model loaded successfully")
        
        scaler = joblib.load("models/scaler.pkl")
        print("✅ Scaler loaded successfully")
        
        feature_names = joblib.load("models/feature_names.pkl")
        print(f"✅ Feature names loaded ({len(feature_names)} features)")
        
        feature_engineer = FeatureEngineer()
        feature_engineer.scaler = scaler
        feature_engineer.feature_names = feature_names
        
        data_collector = SimplifiedDataCollector()
        print("✅ Data collector initialized")
        
        print("\n" + "="*60)
        print("🚀 API Ready to serve predictions!")
        print("="*60 + "\n")
        
    except Exception as e:
        print(f"❌ Error loading model components: {e}")

class TokenPredictionRequest(BaseModel):
    token_address: str = Field(..., description="Solana token address to analyze")

class RedFlag(BaseModel):
    severity: str
    message: str

class TokenPredictionResponse(BaseModel):
    token_address: str
    token_name: str
    token_symbol: str
    is_scam: bool
    risk_score: int
    confidence: float
    prediction_label: str
    red_flags: List[RedFlag]
    recommendation: str
    analyzed_at: str
    metrics: Dict[str, float]

class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    version: str
    timestamp: str

@app.get("/", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "model_loaded": model is not None,
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health", response_model=HealthResponse)
async def health():
    """Detailed health check"""
    return {
        "status": "healthy" if model is not None else "model_not_loaded",
        "model_loaded": model is not None,
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat()
    }

def analyze_red_flags(features: Dict) -> List[RedFlag]:
    """Analyze token features and identify red flags"""
    red_flags = []
    
    if features.get('liquidity_usd', 0) < 1000:
        red_flags.append(RedFlag(
            severity="high",
            message=f"Very low liquidity: ${features.get('liquidity_usd', 0):.2f}"
        ))
    
    price_change_24h = features.get('price_change_24h', 0)
    if price_change_24h < -50:
        red_flags.append(RedFlag(
            severity="high",
            message=f"Severe price crash: {price_change_24h:.1f}% in 24h"
        ))
    
    total_txns = features.get('txns_24h_buys', 0) + features.get('txns_24h_sells', 0)
    if total_txns > 0:
        sell_ratio = features.get('txns_24h_sells', 0) / total_txns
        if sell_ratio > 0.8:
            red_flags.append(RedFlag(
                severity="high",
                message=f"Heavy sell pressure: {sell_ratio*100:.0f}% of transactions are sells"
            ))
    
    if features.get('volume_24h', 0) < 100:
        red_flags.append(RedFlag(
            severity="high",
            message=f"Extremely low trading volume: ${features.get('volume_24h', 0):.2f}"
        ))
    
    if not features.get('has_website') and not features.get('has_socials'):
        red_flags.append(RedFlag(
            severity="medium",
            message="No website or social media presence"
        ))
    
    return red_flags

def get_recommendation(risk_score: int, is_scam: bool) -> str:
    """Generate recommendation based on risk score"""
    if risk_score >= 80:
        return "🚨 CRITICAL RISK - Do NOT trade this token. Very high probability of scam."
    elif risk_score >= 60:
        return "⚠️ HIGH RISK - Strongly recommend avoiding this token."
    elif risk_score >= 40:
        return "⚡ MEDIUM RISK - Exercise extreme caution. Do thorough research before trading."
    elif risk_score >= 20:
        return "💡 LOW-MEDIUM RISK - Some concerns detected. Additional due diligence recommended."
    else:
        return "✅ LOW RISK - Token appears relatively safe, but always do your own research."

@app.post("/predict", response_model=TokenPredictionResponse)
async def predict_scam(request: TokenPredictionRequest):
    """Predict if a token is a scam based on its address"""
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded. Server starting up...")
    
    try:
        print(f"\n{'='*60}")
        print(f"Analyzing token: {request.token_address}")
        print(f"{'='*60}")
        
        token_data = data_collector.collect_token_features(
            request.token_address
        )
        
        if not token_data:
            raise HTTPException(
                status_code=404, 
                detail="Token not found or no data available."
            )
        
        token_name = token_data.get('token_name', 'Unknown')
        token_symbol = token_data.get('token_symbol', 'Unknown')
        
        df = pd.DataFrame([token_data])
        df_engineered = feature_engineer.create_derived_features(df)
        
        X = pd.DataFrame(columns=feature_names)
        for col in feature_names:
            if col in df_engineered.columns:
                X[col] = df_engineered[col]
            else:
                X[col] = 0
        
        X = X.fillna(0)
        X = X.replace([np.inf, -np.inf], 0)
        
        X_scaled = scaler.transform(X)
        
        prediction = model.predict(X_scaled)[0]
        probability = model.predict_proba(X_scaled)[0]
        
        scam_probability = probability[1]
        is_scam = bool(prediction == 1)
        risk_score = int(scam_probability * 100)
        
        print(f"Prediction: {'SCAM' if is_scam else 'LEGITIMATE'}")
        print(f"Risk Score: {risk_score}/100")
        
        red_flags = analyze_red_flags(token_data)
        recommendation = get_recommendation(risk_score, is_scam)
        
        response = TokenPredictionResponse(
            token_address=request.token_address,
            token_name=token_name,
            token_symbol=token_symbol,
            is_scam=is_scam,
            risk_score=risk_score,
            confidence=float(scam_probability),
            prediction_label="SCAM" if is_scam else "LEGITIMATE",
            red_flags=red_flags,
            recommendation=recommendation,
            analyzed_at=datetime.now().isoformat(),
            metrics={
                "price_usd": token_data.get('price_usd', 0),
                "liquidity_usd": token_data.get('liquidity_usd', 0),
                "volume_24h": token_data.get('volume_24h', 0),
                "price_change_24h": token_data.get('price_change_24h', 0),
                "age_hours": token_data.get('age_hours', 0),
            }
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")

if __name__ == "__main__":
    if not os.path.exists("models/best_model.pkl"):
        print("❌ Model files not found. Please train the model first.")
        exit(1)
    
    print("\n" + "="*60)
    print("Starting Solana Scam Detector API...")
    print("="*60 + "\n")
    
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )