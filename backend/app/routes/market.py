from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import logging
from typing import List

from app.database import get_db
from app.schemas.stock import MarketIndexResponse
from app.services.market_service import MarketService

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/overview")
async def market_overview(db: Session = Depends(get_db)):
    """Get market overview and summary"""
    try:
        market_service = MarketService(db)
        overview = market_service.get_market_overview()
        return overview
    except Exception as e:
        logger.error(f"Error fetching market overview: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/indices", response_model=List[MarketIndexResponse])
async def market_indices(db: Session = Depends(get_db)):
    """Get all market indices"""
    try:
        market_service = MarketService(db)
        indices = market_service.get_market_indices()
        return indices
    except Exception as e:
        logger.error(f"Error fetching market indices: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/top-performers")
async def top_performers(
    period: str = "1d",
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """Get top performing stocks"""
    try:
        market_service = MarketService(db)
        performers = market_service.get_top_performers(period, limit)
        return performers
    except Exception as e:
        logger.error(f"Error fetching top performers: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/sectors")
async def sector_performance(db: Session = Depends(get_db)):
    """Get performance by sector"""
    try:
        market_service = MarketService(db)
        sectors = market_service.get_sector_performance()
        return sectors
    except Exception as e:
        logger.error(f"Error fetching sector performance: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/market-cap")
async def market_cap_distribution(db: Session = Depends(get_db)):
    """Get market cap distribution"""
    try:
        market_service = MarketService(db)
        distribution = market_service.get_market_cap_distribution()
        return distribution
    except Exception as e:
        logger.error(f"Error fetching market cap distribution: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/volume")
async def volume_analysis(db: Session = Depends(get_db)):
    """Get volume analysis"""
    try:
        market_service = MarketService(db)
        volume_data = market_service.get_volume_analysis()
        return volume_data
    except Exception as e:
        logger.error(f"Error fetching volume analysis: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/advancers-decliners")
async def advancers_decliners(db: Session = Depends(get_db)):
    """Get advancers vs decliners"""
    try:
        market_service = MarketService(db)
        data = market_service.get_advancers_decliners()
        return data
    except Exception as e:
        logger.error(f"Error fetching advancers/decliners: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/volatility")
async def market_volatility(db: Session = Depends(get_db)):
    """Get market volatility indicators"""
    try:
        market_service = MarketService(db)
        volatility = market_service.get_market_volatility()
        return volatility
    except Exception as e:
        logger.error(f"Error fetching market volatility: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")