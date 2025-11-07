from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
import logging

from app.database import get_db
from app.schemas.stock import (
    StockResponse, StockHistoryResponse, StockSearchResponse,
    StockQuoteResponse, BulkStockResponse, SeasonalPatternResponse
)
from app.services.stock_service import StockService
from app.services.data_fetcher import DataFetcher

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/", response_model=BulkStockResponse)
async def get_stocks(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    market: Optional[str] = Query(None),
    sector: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Get list of stocks with pagination and filtering"""
    try:
        stock_service = StockService(db)
        stocks, total = stock_service.get_stocks(skip, limit, market, sector)
        
        return BulkStockResponse(
            stocks=stocks,
            total=total,
            page=skip // limit + 1,
            size=len(stocks)
        )
    except Exception as e:
        logger.error(f"Error fetching stocks: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/{symbol}", response_model=StockResponse)
async def get_stock(symbol: str, db: Session = Depends(get_db)):
    """Get detailed information for a specific stock"""
    try:
        stock_service = StockService(db)
        stock = stock_service.get_stock_by_symbol(symbol.upper())
        
        if not stock:
            raise HTTPException(status_code=404, detail="Stock not found")
        
        return stock
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching stock {symbol}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/{symbol}/historical", response_model=List[StockHistoryResponse])
async def get_stock_history(
    symbol: str,
    period: str = Query("1y", regex="^(1d|1w|1m|3m|6m|1y|2y|5y|max)$"),
    db: Session = Depends(get_db)
):
    """Get historical price data for a stock"""
    try:
        stock_service = StockService(db)
        history = stock_service.get_stock_history(symbol.upper(), period)
        
        if not history:
            raise HTTPException(status_code=404, detail="No historical data found")
        
        return history
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching historical data for {symbol}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/{symbol}/quote", response_model=StockQuoteResponse)
async def get_stock_quote(symbol: str, db: Session = Depends(get_db)):
    """Get real-time quote for a stock"""
    try:
        data_fetcher = DataFetcher()
        quote = await data_fetcher.fetch_real_time_quote(symbol.upper())
        
        if not quote:
            raise HTTPException(status_code=404, detail="Quote not available")
        
        return quote
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching quote for {symbol}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/{symbol}/seasonal", response_model=List[SeasonalPatternResponse])
async def get_seasonal_patterns(
    symbol: str,
    years: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db)
):
    """Get seasonal patterns for a stock"""
    try:
        stock_service = StockService(db)
        patterns = stock_service.get_seasonal_patterns(symbol.upper(), years)
        
        if not patterns:
            raise HTTPException(status_code=404, detail="No seasonal patterns found")
        
        return patterns
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching seasonal patterns for {symbol}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/{symbol}/refresh")
async def refresh_stock_data(
    symbol: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Refresh stock data (price, fundamentals, etc.)"""
    try:
        data_fetcher = DataFetcher()
        
        # Add to background tasks to avoid blocking
        background_tasks.add_task(
            data_fetcher.update_stock_data,
            symbol.upper(),
            db
        )
        
        return {"message": f"Refresh initiated for {symbol}"}
    except Exception as e:
        logger.error(f"Error refreshing data for {symbol}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/search/{query}", response_model=List[StockSearchResponse])
async def search_stocks(query: str, db: Session = Depends(get_db)):
    """Search stocks by symbol or name"""
    try:
        stock_service = StockService(db)
        results = stock_service.search_stocks(query)
        return results
    except Exception as e:
        logger.error(f"Error searching stocks: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/quotes")
async def get_bulk_quotes(symbols: List[str], db: Session = Depends(get_db)):
    """Get real-time quotes for multiple stocks"""
    try:
        data_fetcher = DataFetcher()
        quotes = []
        
        for symbol in symbols:
            try:
                quote = await data_fetcher.fetch_real_time_quote(symbol.upper())
                if quote:
                    quotes.append(quote)
            except Exception as e:
                logger.warning(f"Failed to fetch quote for {symbol}: {e}")
                continue
        
        return {"quotes": quotes}
    except Exception as e:
        logger.error(f"Error fetching bulk quotes: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/{symbol}/technical")
async def get_technical_indicators(symbol: str, db: Session = Depends(get_db)):
    """Get current technical indicators for a stock"""
    try:
        from app.services.analysis_service import AnalysisService
        
        analysis_service = AnalysisService()
        indicators = await analysis_service.calculate_technical_indicators(symbol.upper(), db)
        
        return indicators
    except Exception as e:
        logger.error(f"Error calculating technical indicators for {symbol}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")