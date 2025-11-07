from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import socketio
import asyncio
from contextlib import asynccontextmanager
import logging
from datetime import datetime
import os

from app.config import settings
from app.database import engine, SessionLocal, Base
from app.routes import stocks, analysis, strategies, market, auth
from app.services.websocket_manager import socketio_manager
from app.services.data_fetcher import DataFetcher
from app.utils.helpers import setup_logging
from app.utils.auth import init_auth

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

# Create database tables
try:
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")
except Exception as e:
    logger.error(f"Error creating database tables: {e}")

# Initialize authentication
try:
    init_auth(settings.SECRET_KEY)
    logger.info("Authentication system initialized")
except Exception as e:
    logger.error(f"Error initializing authentication: {e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting ZimStocks AI Backend")
    
    try:
        # Initialize data fetcher
        data_fetcher = DataFetcher()
        asyncio.create_task(data_fetcher.start_real_time_updates())
        logger.info("Data fetcher initialized")
    except Exception as e:
        logger.error(f"Error initializing data fetcher: {e}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down ZimStocks AI Backend")

# Create FastAPI app
app = FastAPI(
    title="ZimStocks AI API",
    description="Zimbabwe Stock Exchange AI Analysis Platform",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Socket.IO setup
sio = socketio.AsyncServer(
    async_mode='asgi',
    cors_allowed_origins=settings.CORS_ORIGINS
)
socketio_app = socketio.ASGIApp(sio, app)

# Create static directory if it doesn't exist
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(stocks.router, prefix="/api/stocks", tags=["Stocks"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["Analysis"])
app.include_router(strategies.router, prefix="/api/strategies", tags=["Strategies"])
app.include_router(market.router, prefix="/api/market", tags=["Market"])

# Socket.IO events
@sio.event
async def connect(sid, environ):
    logger.info(f"Client connected: {sid}")
    await sio.emit('connected', {'message': 'Connected to ZimStocks AI'}, room=sid)
    socketio_manager.add_connection(sid)

@sio.event
async def disconnect(sid):
    logger.info(f"Client disconnected: {sid}")
    socketio_manager.remove_connection(sid)

@sio.event
async def subscribe(sid, data):
    """Subscribe to stock updates"""
    symbol = data.get('symbol')
    if symbol:
        socketio_manager.subscribe(sid, symbol)
        await sio.emit('subscribed', {'symbol': symbol}, room=sid)
        logger.info(f"Client {sid} subscribed to {symbol}")

@sio.event
async def unsubscribe(sid, data):
    """Unsubscribe from stock updates"""
    symbol = data.get('symbol')
    if symbol:
        socketio_manager.unsubscribe(sid, symbol)
        await sio.emit('unsubscribed', {'symbol': symbol}, room=sid)
        logger.info(f"Client {sid} unsubscribed from {symbol}")

@sio.event
async def subscribe_market(sid, data):
    """Subscribe to market updates"""
    socketio_manager.subscribe_market(sid)
    await sio.emit('market_subscribed', {'message': 'Subscribed to market updates'}, room=sid)
    logger.info(f"Client {sid} subscribed to market updates")

@sio.event
async def request_analysis(sid, data):
    """Request real-time analysis"""
    symbol = data.get('symbol')
    analysis_type = data.get('analysis_type', 'comprehensive')
    
    if symbol:
        from app.services.analysis_service import AnalysisService
        analysis_service = AnalysisService()
        
        try:
            # Use a simple analysis without complex dependencies
            result = await analysis_service.get_basic_analysis(symbol)
            await sio.emit('analysis_result', {
                'symbol': symbol,
                'analysis_type': analysis_type,
                'result': result
            }, room=sid)
        except Exception as e:
            logger.error(f"Analysis error for {symbol}: {e}")
            await sio.emit('analysis_error', {
                'symbol': symbol,
                'error': str(e)
            }, room=sid)

# Health check endpoint
@app.get("/")
async def root():
    return {
        "message": "ZimStocks AI Backend",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "database": "connected",
            "websocket": "running",
            "authentication": "initialized"
        }
    }

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error"}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:socketio_app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )
else:
    # When imported by an ASGI server or during tests, expose the combined Socket.IO + FastAPI
    # ASGI app under a clear name. Some deployment setups import `app.main:asgi_app`.
    asgi_app = socketio_app