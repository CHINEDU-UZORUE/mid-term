# 🔍 Solana Token Scam Detector

Machine Learning API to detect potentially fraudulent tokens on the Solana blockchain in real-time.

![Python](https://img.shields.io/badge/Python-3.9+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green)
![Docker](https://img.shields.io/badge/Docker-Ready-blue)
![License](https://img.shields.io/badge/License-MIT-yellow)

## 📋 Project Overview

### Problem
The Solana DeFi ecosystem sees hundreds of new token launches daily. Over 90% are scams or rug pulls, costing traders millions of dollars. Manual analysis is too slow to protect investors.

### Solution
A machine learning model that analyzes on-chain metrics and provides instant risk assessment for newly launched tokens, helping traders make informed decisions.

### Key Features
- ⚡ **Real-time Analysis**: Get risk scores in under 3 seconds
- 🎯 **High Accuracy**: 85%+ recall in catching scams
- 🔍 **Transparent**: Shows specific red flags and reasoning
- 🚀 **Easy Integration**: RESTful API with comprehensive documentation
- 🐳 **Docker Ready**: One-command deployment

---

## 🎯 Use Cases

- **Day Traders**: Quick risk assessment before buying new tokens
- **Trading Bots**: Automated filtering of suspicious tokens
- **Portfolio Trackers**: Alert users about risky holdings
- **Research**: Analyze patterns in scam tokens

---

## 🏗️ Architecture

```
┌─────────────┐
│   User      │
└──────┬──────┘
       │
       ▼
┌─────────────────┐
│  FastAPI App    │
└────────┬────────┘
         │
    ┌────┴────┬──────────┬──────────┐
    ▼         ▼          ▼          ▼
┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
│DexScreen│ │Feature │ │ML Model│ │Response│
│  API    │ │Engineer│ │(XGBoost│ │Generator│
└────────┘ └────────┘ └────────┘ └────────┘
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Docker (optional)
- Git

### Installation

1. **Clone the repository:**
```bash
git clone <your-repo-url>
cd solana-scam-detector
```

2. **Create virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # Mac/Linux
# OR
venv\Scripts\activate     # Windows
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables:**
```bash
cp .env.example .env
# Edit .env and add your API keys (optional)
```

5. **Download or train the model:**
```bash
# If you have pre-trained models, place them in models/
# OR train from scratch (see Training section)
```

6. **Run the API:**
```bash
python app.py
```

The API will be available at `http://localhost:8000`

---

## 📊 Training the Model

### Step 1: Collect Data
```bash
python scripts/collect_initial_data.py
```
This collects ~100-200 tokens from DexScreener.

### Step 2: Label Data
```bash
python src/labeling.py
```
Automatically labels tokens as SCAM or LEGITIMATE.

### Step 3: Engineer Features
```bash
python src/feature_engineering.py
```
Creates derived features from raw data.

### Step 4: Train Models
```bash
python src/train_model.py
```
Trains multiple models and saves the best one.

### Step 5: Save Feature Names
```bash
python scripts/save_feature_names.py
```
Saves feature names for API use.

---

## 🔌 API Usage

### Health Check
```bash
curl http://localhost:8000/health
```

### Predict Single Token
```bash
curl -X POST "http://localhost:8000/predict" \
  -H "Content-Type: application/json" \
  -d '{
    "token_address": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
  }'
```

### Response Example
```json
{
  "token_address": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
  "token_name": "USD Coin",
  "token_symbol": "USDC",
  "is_scam": false,
  "risk_score": 5,
  "confidence": 0.95,
  "prediction_label": "LEGITIMATE",
  "red_flags": [],
  "recommendation": "✅ LOW RISK - Token appears relatively safe",
  "metrics": {
    "price_usd": 1.0,
    "liquidity_usd": 5000000,
    "volume_24h": 1000000
  }
}
```

### Interactive Documentation
Visit `http://localhost:8000/docs` for Swagger UI with live testing.

---

## 🐳 Docker Deployment

### Build and Run
```bash
# Build image
docker build -t solana-scam-detector .

# Run container
docker run -p 8000:8000 solana-scam-detector
```

### Using Docker Compose
```bash
# Start service
docker-compose up -d

# View logs
docker-compose logs -f

# Stop service
docker-compose down
```

---

## 📈 Model Performance

### Metrics (Test Set)
- **Recall**: 87% (catches 87% of scams)
- **Precision**: 72% (72% of flagged tokens are actual scams)
- **Accuracy**: 78%
- **F1-Score**: 0.79

### Key Features
Top 10 most important features:
1. Liquidity USD
2. Sell pressure (24h)
3. Price change (24h)
4. Volume/Liquidity ratio
5. Transaction count
6. Token age
7. Price volatility
8. Buy/Sell ratio
9. Social presence
10. Recent activity ratio

---

## 🛠️ Tech Stack

**Backend:**
- FastAPI - Modern web framework
- Uvicorn - ASGI server
- Pydantic - Data validation

**Machine Learning:**
- Scikit-learn - ML algorithms
- XGBoost - Gradient boosting
- LightGBM - Alternative model
- Imbalanced-learn - SMOTE for class imbalance

**Data Collection:**
- DexScreener API - Token data
- CoinGecko API (optional) - Additional metrics

**Deployment:**
- Docker - Containerization
- Docker Compose - Multi-container orchestration

---

## 📁 Project Structure

```
solana-scam-detector/
├── requirements.txt            # Python dependencies
├── Dockerfile                  # Docker configuration
├── docker-compose.yml          # Docker Compose config
├── README.md                   # This file
├── DEPLOYMENT.md              # Deployment guide
│
├── src/                        # Source code
│   ├── data_collection.py     # API data fetching
│   ├── scam_labeling.py       # Automatic labeling
│   ├── feature_engineering.py # Feature creation
│   └── train_model.py         # Model training
│
├── models/                     # Trained models
│   ├── best_model.pkl         # Best ML model
│   ├── scaler.pkl             # Feature scaler
│   └── feature_names.pkl      # Feature list
│
├── data/                       # Data directory
│   ├── raw/                   # Raw collected data
│   └── processed/             # Processed datasets
│
├── notebooks/                  # Jupyter notebooks
│   └── eda_and_training.ipynb # Analysis & training
│
├── app.py                       # FastAPI application
|
└── scripts/                    # Utility scripts
    └── collect_initial_data.py
```

---

## 🧪 Testing

### Run Tests
```bash
python test_api.py
```

### Test Endpoints Manually
```bash
# Health
curl http://localhost:8000/health

# Predict USDC (legitimate)
curl -X POST "http://localhost:8000/predict" \
  -H "Content-Type: application/json" \
  -d '{"token_address": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"}'

# Batch predict
curl -X POST "http://localhost:8000/batch-predict" \
  -H "Content-Type: application/json" \
  -d '["EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v", "So11111111111111111111111111111111111111112"]'
```

---

## 🔮 Future Improvements

- [ ] Add more data sources (Birdeye, Helius)
- [ ] Implement caching for faster responses
- [ ] Add user feedback loop to improve model
- [ ] Create time-series analysis for token evolution
- [ ] Add support for other chains (Ethereum, BSC)
- [ ] Implement GraphQL API
- [ ] Add WebSocket for real-time monitoring
- [ ] Create mobile app integration

---

## 🤝 Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

---

## 📝 License

MIT License - see LICENSE file for details

---

## ⚠️ Disclaimer

This tool is for educational and research purposes only. It provides risk assessment but should not be the sole basis for investment decisions. Always do your own research (DYOR) before investing in any cryptocurrency.

---

## 📧 Contact

For questions or feedback:
- GitHub Issues: [Create an issue]
- Email: uzoruechinedu@gmail.com

---

## 🙏 Acknowledgments

- DexScreener for providing free API access
- Solana community for blockchain data
- ML Zoomcamp for the project inspiration

---

**Built with ❤️ for the Solana community**