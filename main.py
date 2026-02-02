# Main FastAPI application

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager
import logging
import time
from typing import Optional

from models import CommandRequest, CommandResponse, ScanResponse
from device_scanner import SmitchDeviceScanner
from device_controller import SmitchDeviceController
from config import API_HOST, API_PORT, DEFAULT_NETWORK

# Setup simplified logging
logging.basicConfig(
    level=logging.WARNING,  # Reduce log verbosity
    format='%(levelname)s: %(message)s'  # Simplified format
)
logger = logging.getLogger(__name__)

# Initialize services
scanner = SmitchDeviceScanner()
controller = SmitchDeviceController()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("🚀 Smitch Bulb API Server started")
    yield
    # Shutdown
    print("🔄 Server shutdown complete")

# Initialize FastAPI app with lifespan
app = FastAPI(
    title="Smitch Bulb API",
    description="Simple API to discover and control Smitch smart bulbs",
    version="2.0.0",
    lifespan=lifespan
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main dashboard"""
    with open("static/index.html", "r") as f:
        return HTMLResponse(f.read())

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "smitch-api", "version": "2.0.0"}

@app.post("/scan", response_model=ScanResponse)
async def scan_for_devices(network_range: Optional[str] = None, timeout: int = 10):
    """Scan network for Smitch bulbs with configurable timeout"""
    logger.info(f"🔍 Starting device scan for network: {network_range or DEFAULT_NETWORK} (timeout: {timeout}s)")
    
    start_time = time.time()
    
    try:
        # Perform scan with custom timeout
        devices = scanner.scan_network(network_range, timeout)
        
        scan_time = time.time() - start_time
        total_ips = len(list(scanner.get_target_network(network_range).hosts()))
        
        response = ScanResponse(
            found_devices=devices,
            scan_time_seconds=round(scan_time, 2),
            total_ips_scanned=total_ips,
            network_range=network_range or DEFAULT_NETWORK
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Scan failed: {e}")
        raise HTTPException(status_code=500, detail=f"Scan failed: {str(e)}")

@app.post("/scan/quick", response_model=ScanResponse)
async def quick_scan(network_range: Optional[str] = None):
    """Quick 2-second scan for immediate results"""
    return await scan_for_devices(network_range, timeout=2)

@app.post("/scan/thorough", response_model=ScanResponse)
async def thorough_scan(network_range: Optional[str] = None):
    """Thorough 10-second scan for comprehensive results"""
    return await scan_for_devices(network_range, timeout=10)

@app.post("/command", response_model=CommandResponse)
async def send_command(request: CommandRequest):
    """Send command to specific bulb"""
    
    try:
        response = controller.send_command(request)
        return response
        
    except Exception as e:
        logger.error(f"Command failed: {e}")
        raise HTTPException(status_code=500, detail=f"Command failed: {str(e)}")

@app.get("/devices")
async def list_devices():
    """Get list of recently found devices"""
    return {
        "devices": scanner.found_devices,
        "count": len(scanner.found_devices),
        "note": "Run /scan to discover devices"
    }

if __name__ == "__main__":
    import uvicorn
    print(f"🌟 Starting server on http://{API_HOST}:{API_PORT}")
    uvicorn.run(app, host=API_HOST, port=API_PORT, log_level="error")
