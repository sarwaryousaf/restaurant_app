# Vercel Deployment Fix

## Issue
"Internal Server Error" on Vercel deployment

## Root Cause
The `StaticFiles` mount in FastAPI doesn't work on Vercel's serverless environment because:
1. Vercel runs each request in an isolated serverless function
2. `StaticFiles` requires a persistent directory structure
3. File paths need to be resolved dynamically

## Fixes Applied

### 1. Removed StaticFiles Mount
**Before:**
```python
app.mount("/static", StaticFiles(directory="."), name="static")
```

**After:**
```python
@app.get("/static/charts.js")
def get_charts_js():
    file_path = os.path.join(os.path.dirname(__file__), "charts.js")
    return FileResponse(file_path, media_type="application/javascript")
```

### 2. Fixed File Path Resolution
All file reads now use `os.path.join(os.path.dirname(__file__), filename)` to ensure correct paths in serverless environment.

### 3. Updated vercel.json
Added `"version": 2` for better compatibility.

## Deployment Steps

1. **Push changes to GitHub**
2. **Redeploy on Vercel** (it will auto-deploy if connected)
3. **Check logs** if issues persist: Vercel Dashboard → Your Project → Deployments → View Function Logs

## Common Issues

### If you still see errors:
1. Check Vercel Function Logs for specific error messages
2. Ensure all files are in the deploy folder
3. Verify `requirements.txt` has all dependencies

### Data Persistence Warning
Remember: Orders are stored in memory and will reset on each deployment or when the serverless function goes to sleep.
