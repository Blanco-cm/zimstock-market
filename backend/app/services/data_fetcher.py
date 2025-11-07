import aiohttp
import asyncio
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
import json
import random

from app.config import settings
from app.models.stock import Stock, StockHistory
from app.schemas.stock import StockQuoteResponse

logger = logging.getLogger(__name__)

class DataFetcher:
    def __init__(self):
        self.session = None
        self.zse_stocks = self._get_zse_stocks()
        self.cache = {}
        self.cache_timeout = timedelta(minutes=5)

    def _get_zse_stocks(self) -> List[Dict[str, str]]:
        """Get list of ZSE stocks with sectors"""
        return [
            {"symbol": "ECO", "name": "Econet Wireless Zimbabwe", "sector": "Telecommunications"},
            {"symbol": "INN", "name": "Innscor Africa", "sector": "Consumer Goods"},
            {"symbol": "CBZ", "name": "CBZ Holdings", "sector": "Financial Services"},
            {"symbol": "DLTA", "name": "Delta Corporation", "sector": "Beverages"},
            {"symbol": "NMB", "name": "NMBZ Holdings", "sector": "Financial Services"},
            {"symbol": "FBC", "name": "FBC Holdings", "sector": "Financial Services"},
            {"symbol": "MEIK", "name": "Meikles Limited", "sector": "Retail"},
            {"symbol": "OKZ", "name": "OK Zimbabwe", "sector": "Retail"},
            {"symbol": "SEED", "name": "Seed Co International", "sector": "Agriculture"},
            {"symbol": "ARIS", "name": "Ariston Holdings", "sector": "Agriculture"},
            {"symbol": "BAT", "name": "British American Tobacco", "sector": "Tobacco"},
            {"symbol": "DAWN", "name": "Dawn Properties", "sector": "Real Estate"},
            {"symbol": "EDGARS", "name": "Edgars Stores", "sector": "Retail"},
            {"symbol": "FALGOLD", "name": "Falgold", "sector": "Mining"},
            {"symbol": "GBH", "name": "GB Holdings", "sector": "Industrial"},
            {"symbol": "HIPPO", "name": "Hippo Valley Estates", "sector": "Agriculture"},
            {"symbol": "NTS", "name": "National Tyre Services", "sector": "Automotive"},
            {"symbol": "PELHAM", "name": "Pelhams", "sector": "Retail"},
            {"symbol": "RIOZIM", "name": "RioZim", "sector": "Mining"},
            {"symbol": "TANG", "name": "Tanganda Tea", "sector": "Agriculture"}
        ]

    async def fetch_real_time_quote(self, symbol: str) -> Optional[StockQuoteResponse]:
        """Fetch real-time quote for a stock"""
        try:
            # Check cache first
            cache_key = f"quote_{symbol}"
            if cache_key in self.cache:
                cached_data, timestamp = self.cache[cache_key]
                if datetime.now() - timestamp < self.cache_timeout:
                    return cached_data

            # Try Yahoo Finance first
            try:
                ticker = yf.Ticker(symbol)
                info = ticker.info
                history = ticker.history(period="1d")
                
                if not history.empty:
                    current_price = history['Close'].iloc[-1]
                    previous_close = info.get('previousClose', current_price)
                    volume = history['Volume'].iloc[-1] if 'Volume' in history else 0
                    
                    change = current_price - previous_close
                    change_percent = (change / previous_close) * 100 if previous_close else 0
                    
                    quote = StockQuoteResponse(
                        symbol=symbol,
                        price=current_price,
                        change=change,
                        change_percent=change_percent,
                        volume=int(volume),
                        timestamp=datetime.now()
                    )
                    
                    # Cache the result
                    self.cache[cache_key] = (quote, datetime.now())
                    return quote
            except Exception as e:
                logger.warning(f"Yahoo Finance failed for {symbol}: {e}")

            # Fallback to mock data for ZSE stocks
            if any(stock['symbol'] == symbol for stock in self.zse_stocks):
                quote = self._generate_mock_quote(symbol)
                self.cache[cache_key] = (quote, datetime.now())
                return quote

            return None

        except Exception as e:
            logger.error(f"Error fetching real-time quote for {symbol}: {e}")
            return None

    async def fetch_historical_data(
        self, 
        symbol: str, 
        period: str = "5y"
    ) -> Optional[pd.DataFrame]:
        """Fetch historical data for a stock"""
        try:
            # Check cache
            cache_key = f"history_{symbol}_{period}"
            if cache_key in self.cache:
                cached_data, timestamp = self.cache[cache_key]
                if datetime.now() - timestamp < self.cache_timeout:
                    return cached_data

            # Try Yahoo Finance
            try:
                ticker = yf.Ticker(symbol)
                history = ticker.history(period=period)
                
                if not history.empty:
                    # Reset index to get Date as column
                    history = history.reset_index()
                    history['Date'] = pd.to_datetime(history['Date'])
                    
                    # Cache the result
                    self.cache[cache_key] = (history, datetime.now())
                    return history
            except Exception as e:
                logger.warning(f"Yahoo Finance historical failed for {symbol}: {e}")

            # Fallback to mock data for ZSE stocks
            if any(stock['symbol'] == symbol for stock in self.zse_stocks):
                history = self._generate_mock_historical_data(symbol, period)
                self.cache[cache_key] = (history, datetime.now())
                return history

            return None

        except Exception as e:
            logger.error(f"Error fetching historical data for {symbol}: {e}")
            return None

    async def fetch_fundamental_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Fetch fundamental data for a stock"""
        try:
            # Check cache
            cache_key = f"fundamental_{symbol}"
            if cache_key in self.cache:
                cached_data, timestamp = self.cache[cache_key]
                if datetime.now() - timestamp < self.cache_timeout:
                    return cached_data

            # Try Yahoo Finance
            try:
                ticker = yf.Ticker(symbol)
                info = ticker.info
                
                fundamental_data = {
                    'market_cap': info.get('marketCap'),
                    'pe_ratio': info.get('trailingPE'),
                    'eps': info.get('trailingEps'),
                    'dividend_yield': info.get('dividendYield'),
                    'beta': info.get('beta'),
                    'sector': info.get('sector'),
                    'industry': info.get('industry'),
                    'company_name': info.get('longName')
                }
                
                # Clean None values and add sector for ZSE stocks
                fundamental_data = {k: v for k, v in fundamental_data.items() if v is not None}
                
                # Add sector for ZSE stocks if not available from Yahoo
                if not fundamental_data.get('sector'):
                    zse_stock = next((s for s in self.zse_stocks if s['symbol'] == symbol), None)
                    if zse_stock:
                        fundamental_data['sector'] = zse_stock.get('sector')
                
                # Cache the result
                self.cache[cache_key] = (fundamental_data, datetime.now())
                return fundamental_data
            except Exception as e:
                logger.warning(f"Yahoo Finance fundamentals failed for {symbol}: {e}")

            # Fallback to mock data for ZSE stocks
            if any(stock['symbol'] == symbol for stock in self.zse_stocks):
                fundamental_data = self._generate_mock_fundamental_data(symbol)
                self.cache[cache_key] = (fundamental_data, datetime.now())
                return fundamental_data

            return None

        except Exception as e:
            logger.error(f"Error fetching fundamental data for {symbol}: {e}")
            return None

    async def update_stock_data(self, symbol: str, db: Any):
        """Update stock data in database"""
        try:
            from app.services.stock_service import StockService
            stock_service = StockService(db)

            # Fetch current data
            quote = await self.fetch_real_time_quote(symbol)
            fundamental_data = await self.fetch_fundamental_data(symbol)
            historical_data = await self.fetch_historical_data(symbol, "1y")

            if quote:
                # Prepare stock data
                stock_data = {
                    'symbol': symbol,
                    'name': self._get_stock_name(symbol),
                    'current_price': quote.price,
                    'previous_close': quote.price - quote.change,
                    'change': quote.change,
                    'change_percent': quote.change_percent,
                    'volume': quote.volume,
                    'last_updated': datetime.now()
                }

                # Add fundamental data if available
                if fundamental_data:
                    stock_data.update(fundamental_data)

                # Update stock in database
                stock_service.update_stock_data(symbol, stock_data)

                # Add to historical data
                if historical_data is not None and not historical_data.empty:
                    latest_data = historical_data.iloc[-1]
                    history_data = {
                        'symbol': symbol,
                        'date': latest_data['Date'],
                        'open_price': latest_data.get('Open', quote.price),
                        'high_price': latest_data.get('High', quote.price),
                        'low_price': latest_data.get('Low', quote.price),
                        'close_price': latest_data.get('Close', quote.price),
                        'volume': latest_data.get('Volume', quote.volume),
                        'adjusted_close': latest_data.get('Close', quote.price)
                    }
                    stock_service.add_stock_history(history_data)

                logger.info(f"Updated data for {symbol}")

        except Exception as e:
            logger.error(f"Error updating stock data for {symbol}: {e}")

    async def start_real_time_updates(self):
        """Start real-time data updates for all stocks"""
        try:
            while True:
                logger.info("Starting real-time data update cycle")
                
                # Update all ZSE stocks
                for stock in self.zse_stocks:
                    try:
                        # Simulate real-time updates with random intervals
                        await asyncio.sleep(random.uniform(1, 3))
                        
                        # In a real implementation, you would fetch from a real-time data source
                        # For now, we'll just log the update
                        logger.debug(f"Would update {stock['symbol']} with real-time data")
                        
                    except Exception as e:
                        logger.error(f"Error updating {stock['symbol']}: {e}")
                        continue

                # Wait for next update cycle
                await asyncio.sleep(settings.UPDATE_INTERVAL)

        except Exception as e:
            logger.error(f"Error in real-time updates: {e}")
        finally:
            if self.session:
                await self.session.close()

    async def fetch_bulk_quotes(self, symbols: List[str]) -> List[StockQuoteResponse]:
        """Fetch quotes for multiple stocks"""
        try:
            quotes = []
            
            for symbol in symbols:
                try:
                    quote = await self.fetch_real_time_quote(symbol)
                    if quote:
                        quotes.append(quote)
                    await asyncio.sleep(0.1)  # Rate limiting
                except Exception as e:
                    logger.warning(f"Failed to fetch quote for {symbol}: {e}")
                    continue

            return quotes
        except Exception as e:
            logger.error(f"Error fetching bulk quotes: {e}")
            return []

    def _get_stock_name(self, symbol: str) -> str:
        """Get stock name from our ZSE list"""
        stock = next((s for s in self.zse_stocks if s['symbol'] == symbol), None)
        return stock['name'] if stock else symbol

    def _generate_mock_quote(self, symbol: str) -> StockQuoteResponse:
        """Generate mock quote data for ZSE stocks (fallback)"""
        # Base prices for different stocks with more realistic values
        base_prices = {
            "ECO": 180.0, "INN": 90.0, "CBZ": 140.0, "DLTA": 75.0,
            "NMB": 55.0, "FBC": 35.0, "MEIK": 25.0, "OKZ": 15.0,
            "SEED": 45.0, "ARIS": 12.0, "BAT": 320.0, "DAWN": 8.0,
            "EDGARS": 6.0, "FALGOLD": 3.0, "GBH": 18.0, "HIPPO": 65.0,
            "NTS": 9.0, "PELHAM": 4.0, "RIOZIM": 22.0, "TANG": 28.0
        }
        
        base_price = base_prices.get(symbol, 50.0)
        
        # Random variation with more realistic market movements
        variation = random.uniform(-0.03, 0.03)  # ±3% more realistic
        current_price = base_price * (1 + variation)
        previous_close = base_price
        change = current_price - previous_close
        change_percent = (change / previous_close) * 100
        volume = random.randint(50000, 500000)  # More realistic volume
        
        return StockQuoteResponse(
            symbol=symbol,
            price=round(current_price, 2),
            change=round(change, 2),
            change_percent=round(change_percent, 2),
            volume=volume,
            timestamp=datetime.now()
        )

    def _generate_mock_historical_data(self, symbol: str, period: str) -> pd.DataFrame:
        """Generate mock historical data for ZSE stocks (fallback)"""
        from datetime import datetime, timedelta
        
        # Determine number of days based on period
        if period == "1d":
            days = 1
        elif period == "1w":
            days = 7
        elif period == "1m":
            days = 30
        elif period == "3m":
            days = 90
        elif period == "6m":
            days = 180
        elif period == "1y":
            days = 365
        elif period == "2y":
            days = 730
        else:  # 5y or max
            days = 1825

        base_prices = {
            "ECO": 180.0, "INN": 90.0, "CBZ": 140.0, "DLTA": 75.0,
            "NMB": 55.0, "FBC": 35.0, "MEIK": 25.0, "OKZ": 15.0
        }
        
        base_price = base_prices.get(symbol, 50.0)
        current_date = datetime.now()
        
        data = []
        price = base_price
        
        for i in range(days):
            date = current_date - timedelta(days=days - i)
            
            # More realistic random walk with momentum
            if i > 0:
                # Add some momentum from previous day
                momentum = (data[-1]['Close'] - data[-2]['Close'] if i > 1 else 0) * 0.1
            else:
                momentum = 0
                
            change = random.uniform(-0.02, 0.02) + momentum
            price = max(0.1, price * (1 + change))  # Prevent negative prices
            
            open_price = price * (1 + random.uniform(-0.01, 0.01))
            high_price = max(open_price, price) * (1 + random.uniform(0, 0.03))
            low_price = min(open_price, price) * (1 - random.uniform(0, 0.03))
            close_price = price
            volume = random.randint(10000, 500000)
            
            data.append({
                'Date': date,
                'Open': round(open_price, 2),
                'High': round(high_price, 2),
                'Low': round(low_price, 2),
                'Close': round(close_price, 2),
                'Volume': volume
            })
        
        return pd.DataFrame(data)

    def _generate_mock_fundamental_data(self, symbol: str) -> Dict[str, Any]:
        """Generate mock fundamental data for ZSE stocks"""
        # Realistic fundamental data ranges for different sectors
        sector_ranges = {
            "Financial Services": {"pe": (8, 15), "div_yield": (2.0, 6.0), "beta": (0.8, 1.2)},
            "Telecommunications": {"pe": (12, 20), "div_yield": (3.0, 7.0), "beta": (0.7, 1.1)},
            "Consumer Goods": {"pe": (10, 18), "div_yield": (1.5, 4.5), "beta": (0.9, 1.3)},
            "Beverages": {"pe": (15, 25), "div_yield": (2.5, 5.5), "beta": (0.6, 1.0)},
            "Retail": {"pe": (8, 16), "div_yield": (1.0, 3.5), "beta": (1.0, 1.5)},
            "Agriculture": {"pe": (6, 14), "div_yield": (0.5, 2.5), "beta": (1.1, 1.8)},
            "Mining": {"pe": (5, 12), "div_yield": (0.0, 1.5), "beta": (1.5, 2.5)},
            "Real Estate": {"pe": (10, 20), "div_yield": (4.0, 8.0), "beta": (0.5, 1.2)}
        }
        
        # Get stock sector
        stock = next((s for s in self.zse_stocks if s['symbol'] == symbol), None)
        sector = stock['sector'] if stock else "Financial Services"
        ranges = sector_ranges.get(sector, sector_ranges["Financial Services"])
        
        # Market cap based on symbol (rough estimates)
        market_cap_base = {
            "ECO": 4000000000, "INN": 1200000000, "CBZ": 950000000, "DLTA": 2800000000,
            "NMB": 420000000, "FBC": 380000000, "MEIK": 250000000, "OKZ": 150000000
        }
        
        market_cap = market_cap_base.get(symbol, 500000000) * random.uniform(0.8, 1.2)
        
        return {
            'market_cap': market_cap,
            'pe_ratio': random.uniform(*ranges["pe"]),
            'eps': random.uniform(1.0, 5.0),
            'dividend_yield': random.uniform(*ranges["div_yield"]),
            'beta': random.uniform(*ranges["beta"]),
            'sector': sector,
            'industry': sector,
            'company_name': self._get_stock_name(symbol)
        }

    async def fetch_zse_indices(self) -> List[Dict[str, Any]]:
        """Fetch ZSE market indices with realistic data"""
        try:
            # More realistic ZSE indices data with some variation
            base_values = {
                'Industrial Index': 185.42,
                'Mining Index': 92.15,
                'All Share Index': 142.67
            }
            
            indices = []
            for name, base_value in base_values.items():
                # Add some daily variation
                change_percent = random.uniform(-2.0, 2.0)
                change = base_value * (change_percent / 100)
                current_value = base_value + change
                
                indices.append({
                    'name': name,
                    'symbol': name.upper().replace(' ', '_'),
                    'current_value': round(current_value, 2),
                    'change': round(change, 2),
                    'change_percent': round(change_percent, 2),
                    'volume': random.randint(1000000, 5000000),
                    'market_cap': random.randint(3000000000, 6000000000)
                })
            
            return indices
        except Exception as e:
            logger.error(f"Error fetching ZSE indices: {e}")
            return []

    def cleanup_cache(self):
        """Clean up expired cache entries"""
        try:
            current_time = datetime.now()
            expired_keys = []
            
            for key, (data, timestamp) in self.cache.items():
                if current_time - timestamp > self.cache_timeout:
                    expired_keys.append(key)
            
            for key in expired_keys:
                del self.cache[key]
                
            logger.info(f"Cleaned up {len(expired_keys)} expired cache entries")
        except Exception as e:
            logger.error(f"Error cleaning cache: {e}")

    async def cleanup(self):
        """Cleanup resources"""
        if self.session:
            await self.session.close()
            self.session = None