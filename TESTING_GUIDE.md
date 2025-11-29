# Testing the Deploy Folder Locally

## The Problem
You're opening the HTML file directly in the browser (`file://` or via Live Server on port 5500), which doesn't connect to the backend API.

## How to Test the Deploy Folder Correctly

### Option 1: Run the Deploy Folder Locally (Recommended)

1. **Open a new terminal** in the `deploy` folder
2. **Run the server:**
   ```bash
   cd deploy
   uvicorn api:app --reload --port 8001
   ```
3. **Open in browser:** `http://127.0.0.1:8001`

This will test the exact code that will run on Vercel.

### Option 2: Test with the Root Folder (Current Setup)

If you want to test the root folder version (which is already running on port 8000):
- **Open:** `http://127.0.0.1:8000` (NOT port 5500)
- This uses the root `api.py` which is already running

## Why Port 5500 Doesn't Work

Port 5500 is **VS Code Live Server** - it only serves HTML files, it doesn't run the Python backend. That's why:
- ❌ Menu is empty (can't fetch from `/menu`)
- ❌ Orders don't work (can't POST to `/orders`)
- ❌ No backend connection

## For Vercel Deployment

The deploy folder is ready. When you push to Vercel:
- Vercel will automatically run the `api.py` 
- Everything will be connected
- No need to worry about ports

## Quick Test Command

Run this in a new terminal to test the deploy folder:
```bash
cd d:\resturant-app\deploy
uvicorn api:app --reload --port 8001
```

Then open: `http://127.0.0.1:8001`
