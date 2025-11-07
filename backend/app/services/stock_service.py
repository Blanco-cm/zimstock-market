from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, asc, func
from typing import List, Optional, Tuple
import logging
from datetime import datetime, timedelta

from app.models.stock import Stock, StockHistory, SeasonalPattern, MarketIndex
from app.schemas.stock import StockCreate, StockUpdate

logger = logging.getLogger(__name__)

class StockService:
    def __init__(self, db: Session):
        self.db = db

    def get_stocks(
        self, 
        skip: int = 0, 
        limit: int = 100,
        market: Optional[str] = None,
        sector: Optional[str] = None
    ) -> Tuple[List[Stock], int]:
        """Get stocks with filtering and pagination"""
        try:
            query = self.db.query(Stock).filter(Stock.is_active == True)
            
            if market:
                query = query.filter(Stock.market == market)
            if sector:
                query = query.filter(Stock.sector == sector)
            
            total = query.count()
            stocks = query.offset(skip).limit(limit).all()
            
            return stocks, total
        except Exception as e:
            logger.error(f"Error fetching stocks: {e}")
            raise

    def get_stock_by_symbol(self, symbol: str) -> Optional[Stock]:
        """Get stock by symbol"""
        try:
            return self.db.query(Stock).filter(
                Stock.symbol == symbol,
                Stock.is_active == True
            ).first()
        except Exception as e:
            logger.error(f"Error fetching stock {symbol}: {e}")
            raise

    def get_stock_history(
        self, 
        symbol: str, 
        period: str = "1y"
    ) -> List[StockHistory]:
        """Get historical data for a stock"""
        try:
            # Calculate start date based on period
            end_date = datetime.now()
            if period == "1d":
                start_date = end_date - timedelta(days=1)
            elif period == "1w":
                start_date = end_date - timedelta(weeks=1)
            elif period == "1m":
                start_date = end_date - timedelta(days=30)
            elif period == "3m":
                start_date = end_date - timedelta(days=90)
            elif period == "6m":
                start_date = end_date - timedelta(days=180)
            elif period == "1y":
                start_date = end_date - timedelta(days=365)
            elif period == "2y":
                start_date = end_date - timedelta(days=730)
            elif period == "5y":
                start_date = end_date - timedelta(days=1825)
            else:  # max
                start_date = datetime(2000, 1, 1)

            history = self.db.query(StockHistory).filter(
                StockHistory.symbol == symbol,
                StockHistory.date >= start_date,
                StockHistory.date <= end_date
            ).order_by(StockHistory.date.asc()).all()

            return history
        except Exception as e:
            logger.error(f"Error fetching history for {symbol}: {e}")
            raise

    def get_seasonal_patterns(
        self, 
        symbol: str, 
        years: int = 5
    ) -> List[SeasonalPattern]:
        """Get seasonal patterns for a stock"""
        try:
            current_year = datetime.now().year
            start_year = current_year - years

            patterns = self.db.query(SeasonalPattern).filter(
                SeasonalPattern.symbol == symbol,
                SeasonalPattern.year >= start_year
            ).order_by(
                SeasonalPattern.year.desc(),
                SeasonalPattern.month.asc()
            ).all()

            return patterns
        except Exception as e:
            logger.error(f"Error fetching seasonal patterns for {symbol}: {e}")
            raise

    def search_stocks(self, query: str) -> List[Stock]:
        """Search stocks by symbol or name"""
        try:
            search_term = f"%{query.upper()}%"
            stocks = self.db.query(Stock).filter(
                Stock.is_active == True,
                or_(
                    Stock.symbol.like(search_term),
                    Stock.name.like(search_term)
                )
            ).limit(50).all()

            return stocks
        except Exception as e:
            logger.error(f"Error searching stocks: {e}")
            raise

    def update_stock_data(self, symbol: str, stock_data: dict) -> Stock:
        """Update stock data"""
        try:
            stock = self.get_stock_by_symbol(symbol)
            if not stock:
                # Create new stock if it doesn't exist
                stock = Stock(
                    symbol=symbol,
                    name=stock_data.get('name', ''),
                    market=stock_data.get('market', 'ZSE')
                )
                self.db.add(stock)

            # Update fields
            update_fields = [
                'current_price', 'previous_close', 'open_price',
                'day_high', 'day_low', 'volume', 'change', 'change_percent',
                'market_cap', 'pe_ratio', 'eps', 'dividend_yield', 'beta',
                'rsi', 'macd', 'moving_avg_20', 'moving_avg_50', 'moving_avg_200',
                'bollinger_upper', 'bollinger_lower', 'sector', 'industry'
            ]

            for field in update_fields:
                if field in stock_data and stock_data[field] is not None:
                    setattr(stock, field, stock_data[field])

            stock.last_updated = datetime.now()
            self.db.commit()
            self.db.refresh(stock)

            return stock
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error updating stock {symbol}: {e}")
            raise

    def add_stock_history(self, history_data: dict) -> StockHistory:
        """Add historical data point"""
        try:
            history = StockHistory(**history_data)
            self.db.add(history)
            self.db.commit()
            self.db.refresh(history)
            return history
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error adding stock history: {e}")
            raise

    def get_top_performers(
        self, 
        period: str = "1d", 
        limit: int = 10
    ) -> List[Stock]:
        """Get top performing stocks"""
        try:
            # For simplicity, using current change_percent
            # In production, you'd calculate based on historical data
            performers = self.db.query(Stock).filter(
                Stock.is_active == True,
                Stock.change_percent.isnot(None)
            ).order_by(desc(Stock.change_percent)).limit(limit).all()

            return performers
        except Exception as e:
            logger.error(f"Error fetching top performers: {e}")
            raise

    def get_stocks_by_sector(self, sector: str) -> List[Stock]:
        """Get all stocks in a sector"""
        try:
            stocks = self.db.query(Stock).filter(
                Stock.sector == sector,
                Stock.is_active == True
            ).all()
            return stocks
        except Exception as e:
            logger.error(f"Error fetching stocks for sector {sector}: {e}")
            raise

    def calculate_sector_performance(self, sector: str) -> dict:
        """Calculate performance metrics for a sector"""
        try:
            stocks = self.get_stocks_by_sector(sector)
            if not stocks:
                return {}

            total_change = sum(stock.change_percent or 0 for stock in stocks)
            avg_change = total_change / len(stocks)
            
            positive_stocks = sum(1 for stock in stocks if (stock.change_percent or 0) > 0)
            negative_stocks = sum(1 for stock in stocks if (stock.change_percent or 0) < 0)

            return {
                'sector': sector,
                'total_stocks': len(stocks),
                'average_change': avg_change,
                'positive_stocks': positive_stocks,
                'negative_stocks': negative_stocks,
                'performance_rating': 'positive' if avg_change > 0 else 'negative'
            }
        except Exception as e:
            logger.error(f"Error calculating sector performance for {sector}: {e}")
            raise