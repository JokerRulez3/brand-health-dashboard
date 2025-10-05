# Brand Health Dashboard - Replit Project

## Overview
A full-stack Brand Health Dashboard that computes a heuristic Brand Health Score (0-850) from sample DAM (Digital Asset Management) data. The dashboard displays KPIs, top assets, usage heatmaps, and color consistency metrics with interactive weight adjustments.

## Project Structure

### Backend (Python/FastAPI)
- **Location**: `/backend`
- **Framework**: FastAPI with Uvicorn
- **Port**: 8000
- **Dependencies**: FastAPI, Pydantic, Pandas, NumPy, Pillow, python-dateutil
- **Main file**: `backend/app/main.py`

### Frontend (React/Vite)
- **Location**: `/frontend`
- **Framework**: React 18 with Vite
- **Port**: 5000
- **Dependencies**: React, Recharts, TailwindCSS
- **Main files**: 
  - `frontend/src/ui/App.jsx` - Main dashboard component
  - `frontend/src/main.jsx` - Entry point
  - `frontend/vite.config.js` - Vite configuration

### Sample Data
- **Location**: `/sample`
- Assets data: `assets.csv`
- Usage data: `usage.csv`
- Color palettes: `palettes.json`
- Thumbnails: `sample/thumbs/`

## Technical Setup

### Current Configuration
- **Backend**: Bound to `0.0.0.0:8000` with CORS enabled for all origins
- **Frontend**: Vite dev server on `0.0.0.0:5000` with HMR configured for Replit
- **API Communication**: Frontend automatically detects Replit environment and constructs backend URL

### Workflows
1. **Backend API**: Runs `uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`
2. **Frontend**: Runs `vite` dev server on port 5000

### Key Features
- **Brand Health Score**: Weighted composite score (0-850) based on:
  - Rights compliance (25%)
  - Expiry status (20%)
  - Usage metrics (20%)
  - Color consistency (20%)
  - Engagement trends (15%)
- **Interactive Weights**: Sliders to adjust scoring weights in real-time
- **Usage Heatmap**: Visualizes asset usage over last 10 weeks
- **Color Consistency**: CIEDE2000 color distance calculations for brand palette adherence
- **Top Assets**: Ranked list of best-performing assets

## API Endpoints
- `GET /scores/overview` - Overall score, KPIs, and top assets
- `POST /scores/recompute` - Recompute scores with custom weights
- `GET /assets` - List all assets
- `GET /usage` - List all usage data
- `GET /usage/heatmap?top=5&weeks=10` - Usage heatmap data
- `GET /color/consistency/{asset_id}` - Color consistency debug info

## Recent Changes
- **2025-10-05**: Initial Replit setup
  - Fixed missing `math` import in backend
  - Added CORS middleware for cross-origin requests
  - Configured Vite for Replit environment (host, port, HMR)
  - Fixed frontend API URL detection for Replit domains
  - Fixed Gauge component rendering issue
  - Installed all dependencies (Python and Node.js)
  - Created workflows for both backend and frontend

## Development Notes
- The color consistency feature uses simplified random drift in demo mode
- For production, replace `deltaE_simple()` with `color_consistency_real()` which uses actual CIEDE2000 calculations
- Sample data includes 5 assets with associated usage patterns and color palettes
