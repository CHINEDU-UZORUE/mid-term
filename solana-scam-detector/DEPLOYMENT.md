# Deployment Guide

## Local Deployment

### Option 1: Run with Python (Development)

```bash
# Make sure you're in the project root
cd solana-scam-detector

# Activate virtual environment
source venv/bin/activate  # Mac/Linux
# OR
venv\Scripts\activate     # Windows

# Run the API
python app.py

# API will be available at:
# http://localhost:8000
# Docs: http://localhost:8000/docs
```

### Option 2: Run with Docker

```bash
# Build the Docker image
docker build -t solana-scam-detector .

# Run the container
docker run -p 8000:8000 solana-scam-detector

# API available at http://localhost:8000
```

### Option 3: Run with Docker Compose (Recommended)

```bash
# Start the service
docker-compose up -d

# Check logs
docker-compose logs -f

# Stop the service
docker-compose down
```

---

## Cloud Deployment

### Deploy to Render.com (Recommended - Free Tier)

1. **Push your code to GitHub:**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin <your-github-repo-url>
   git push -u origin main
   ```

2. **Create Render account:**
   - Go to https://render.com
   - Sign up with GitHub

3. **Create new Web Service:**
   - Click "New +" → "Web Service"
   - Connect your GitHub repository
   - Configure:
     - **Name:** solana-scam-detector
     - **Environment:** Docker
     - **Region:** Choose closest to you
     - **Branch:** main
     - **Build Command:** (auto-detected from Dockerfile)
     - **Start Command:** (auto-detected)

4. **Add Environment Variables:**
   - Click "Environment" tab
   - Add `COINGECKO_API_KEY` if you're using it

5. **Deploy:**
   - Click "Create Web Service"
   - Wait 5-10 minutes for build
   - Your API will be live at: `https://your-app-name.onrender.com`

6. **Test deployment:**
   ```bash
   curl https://your-app-name.onrender.com/health
   ```

### Deploy to Railway.app

1. **Push code to GitHub**

2. **Create Railway account:**
   - Go to https://railway.app
   - Sign up with GitHub

3. **Create new project:**
   - Click "New Project"
   - Select "Deploy from GitHub repo"
   - Choose your repository

4. **Configure:**
   - Railway auto-detects Dockerfile
   - Add environment variables in Settings → Variables
   - Set port to 8000

5. **Deploy:**
   - Railway automatically deploys
   - Get your URL from Settings → Domains

### Deploy to DigitalOcean App Platform

1. **Push code to GitHub**

2. **Create DigitalOcean account:**
   - Go to https://digitalocean.com
   - Sign up ($5/month minimum)

3. **Create App:**
   - Apps → Create App
   - Connect GitHub
   - Select repository
   - Choose Docker as build method

4. **Configure:**
   - Name: solana-scam-detector
   - Region: Choose closest
   - Plan: Basic ($5/month)
   - Add environment variables

5. **Deploy:**
   - Click "Create Resources"
   - Wait for deployment
   - Access your URL

---

## Testing Deployed API

Once deployed, test with:

```bash
# Replace with your actual deployment URL
API_URL="https://your-app.onrender.com"

# Health check
curl $API_URL/health

# Test prediction
curl -X POST "$API_URL/predict" \
  -H "Content-Type: application/json" \
  -d '{"token_address": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"}'
```

---

## Monitoring & Maintenance

### Check Logs

**Docker Compose:**
```bash
docker-compose logs -f
```

**Render:**
- Dashboard → Your Service → Logs

**Railway:**
- Project → Deployments → Click deployment → Logs

### Update Deployment

**Git-based (Render/Railway):**
```bash
git add .
git commit -m "Update model"
git push origin main
# Auto-deploys in 2-5 minutes
```

**Docker:**
```bash
docker build -t solana-scam-detector .
docker push your-registry/solana-scam-detector
```

---

## API Endpoints

Once deployed, your API has these endpoints:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check |
| `/health` | GET | Detailed health status |
| `/docs` | GET | Interactive API documentation (Swagger UI) |
| `/redoc` | GET | Alternative documentation |
| `/predict` | POST | Predict single token |
| `/batch-predict` | POST | Predict multiple tokens |

---

## Performance Optimization

### For Production:

1. **Use Gunicorn with Uvicorn workers:**
   
   Update Dockerfile CMD:
   ```dockerfile
   CMD ["gunicorn", "app:app", "--workers", "4", "--worker-class", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000"]
   ```
   
   Add to requirements.txt:
   ```
   gunicorn==21.2.0
   ```

2. **Enable caching:**
   - Cache token data for 5 minutes to reduce API calls
   - Use Redis for distributed caching

3. **Rate limiting:**
   - Add rate limiting to prevent abuse
   - Use slowapi or similar

4. **Monitoring:**
   - Add application monitoring (Sentry, DataDog)
   - Set up uptime monitoring (UptimeRobot)

---

## Troubleshooting

### Model not loading
- Check if `models/` directory contains all required files
- Ensure files are included in Docker image
- Check file paths are correct

### High memory usage
- Reduce model complexity
- Use smaller batch sizes
- Increase container memory limit

### Slow predictions
- Token data fetching from APIs is the bottleneck
- Consider caching recent token data
- Optimize feature engineering

### Connection errors
- Check API rate limits (DexScreener: 300/min)
- Add exponential backoff for retries
- Verify network connectivity

---

## Security Best Practices

1. **Environment Variables:**
   - Never commit API keys to Git
   - Use `.env` file locally
   - Use platform secrets in production

2. **CORS:**
   - Update `allow_origins` in `app.py` to specific domains
   - Don't use `["*"]` in production

3. **Rate Limiting:**
   - Implement per-IP rate limiting
   - Set maximum batch size

4. **Input Validation:**
   - Already handled by Pydantic
   - Add additional checks if needed

---

## Cost Estimates

### Free Tier Options:
- **Render.com:** Free (sleeps after 15 min inactivity)
- **Railway:** $5 credit/month (usually enough)
- **Heroku:** Free tier discontinued

### Paid Options:
- **Render.com:** $7/month (always on)
- **Railway:** ~$5-10/month (pay as you go)
- **DigitalOcean:** $5/month minimum

### API Costs:
- **DexScreener:** Free (300 req/min)
- **CoinGecko Pro:** Free tier available