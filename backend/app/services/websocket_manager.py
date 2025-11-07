import logging
from typing import Dict, Set, List, Any
from datetime import datetime
import asyncio

logger = logging.getLogger(__name__)

class WebSocketManager:
    def __init__(self):
        self.connections: Dict[str, Set[str]] = {}  # symbol -> set of connection IDs
        self.connection_symbols: Dict[str, Set[str]] = {}  # connection ID -> set of symbols
        self.market_subscribers: Set[str] = set()  # connection IDs subscribed to market updates
        self.connection_data: Dict[str, Dict[str, Any]] = {}  # connection metadata

    def add_connection(self, connection_id: str):
        """Add a new connection"""
        self.connection_symbols[connection_id] = set()
        self.connection_data[connection_id] = {
            'connected_at': datetime.now(),
            'last_activity': datetime.now()
        }
        logger.info(f"Added connection: {connection_id}")

    def remove_connection(self, connection_id: str):
        """Remove a connection and cleanup subscriptions"""
        # Remove from symbol subscriptions
        if connection_id in self.connection_symbols:
            symbols = self.connection_symbols[connection_id].copy()
            for symbol in symbols:
                self.unsubscribe(connection_id, symbol)
        
        # Remove from market subscribers
        if connection_id in self.market_subscribers:
            self.market_subscribers.remove(connection_id)
        
        # Cleanup dictionaries
        self.connection_symbols.pop(connection_id, None)
        self.connection_data.pop(connection_id, None)
        
        logger.info(f"Removed connection: {connection_id}")

    def subscribe(self, connection_id: str, symbol: str):
        """Subscribe connection to symbol updates"""
        symbol = symbol.upper()
        
        # Add to connection's symbols
        if connection_id not in self.connection_symbols:
            self.connection_symbols[connection_id] = set()
        self.connection_symbols[connection_id].add(symbol)
        
        # Add to symbol's connections
        if symbol not in self.connections:
            self.connections[symbol] = set()
        self.connections[symbol].add(connection_id)
        
        # Update activity
        self._update_activity(connection_id)
        
        logger.debug(f"Connection {connection_id} subscribed to {symbol}")

    def unsubscribe(self, connection_id: str, symbol: str):
        """Unsubscribe connection from symbol updates"""
        symbol = symbol.upper()
        
        # Remove from connection's symbols
        if connection_id in self.connection_symbols:
            self.connection_symbols[connection_id].discard(symbol)
        
        # Remove from symbol's connections
        if symbol in self.connections and connection_id in self.connections[symbol]:
            self.connections[symbol].remove(connection_id)
            
            # Cleanup empty symbol sets
            if not self.connections[symbol]:
                del self.connections[symbol]
        
        # Update activity
        self._update_activity(connection_id)
        
        logger.debug(f"Connection {connection_id} unsubscribed from {symbol}")

    def subscribe_market(self, connection_id: str):
        """Subscribe connection to market updates"""
        self.market_subscribers.add(connection_id)
        self._update_activity(connection_id)
        logger.debug(f"Connection {connection_id} subscribed to market updates")

    def unsubscribe_market(self, connection_id: str):
        """Unsubscribe connection from market updates"""
        self.market_subscribers.discard(connection_id)
        self._update_activity(connection_id)
        logger.debug(f"Connection {connection_id} unsubscribed from market updates")

    def get_subscribers(self, symbol: str) -> Set[str]:
        """Get all connections subscribed to a symbol"""
        return self.connections.get(symbol.upper(), set())

    def get_market_subscribers(self) -> Set[str]:
        """Get all market subscribers"""
        return self.market_subscribers.copy()

    def get_connection_symbols(self, connection_id: str) -> Set[str]:
        """Get all symbols a connection is subscribed to"""
        return self.connection_symbols.get(connection_id, set()).copy()

    def get_connection_info(self, connection_id: str) -> Dict[str, Any]:
        """Get information about a connection"""
        return self.connection_data.get(connection_id, {}).copy()

    def get_all_connections(self) -> List[str]:
        """Get all active connection IDs"""
        return list(self.connection_symbols.keys())

    def get_subscribed_symbols(self) -> List[str]:
        """Get all symbols that have subscribers"""
        return list(self.connections.keys())

    def get_stats(self) -> Dict[str, Any]:
        """Get WebSocket manager statistics"""
        total_connections = len(self.connection_symbols)
        total_symbols = len(self.connections)
        market_subscribers = len(self.market_subscribers)
        
        # Calculate total subscriptions
        total_subscriptions = sum(len(symbols) for symbols in self.connection_symbols.values())
        
        # Find most popular symbols
        symbol_popularity = {
            symbol: len(connections) 
            for symbol, connections in self.connections.items()
        }
        popular_symbols = sorted(
            symbol_popularity.items(), 
            key=lambda x: x[1], 
            reverse=True
        )[:10]
        
        return {
            'total_connections': total_connections,
            'total_symbols': total_symbols,
            'market_subscribers': market_subscribers,
            'total_subscriptions': total_subscriptions,
            'popular_symbols': popular_symbols,
            'timestamp': datetime.now()
        }

    def _update_activity(self, connection_id: str):
        """Update last activity timestamp for a connection"""
        if connection_id in self.connection_data:
            self.connection_data[connection_id]['last_activity'] = datetime.now()

    def cleanup_inactive_connections(self, max_inactive_minutes: int = 60):
        """Remove connections that have been inactive for too long"""
        cutoff_time = datetime.now() - timedelta(minutes=max_inactive_minutes)
        inactive_connections = []
        
        for connection_id, data in self.connection_data.items():
            if data['last_activity'] < cutoff_time:
                inactive_connections.append(connection_id)
        
        for connection_id in inactive_connections:
            logger.info(f"Removing inactive connection: {connection_id}")
            self.remove_connection(connection_id)
        
        return len(inactive_connections)

    async def broadcast_stock_update(self, sio, symbol: str, data: Dict[str, Any]):
        """Broadcast stock update to all subscribers"""
        try:
            subscribers = self.get_subscribers(symbol)
            if subscribers:
                await sio.emit('stockUpdate', {
                    'symbol': symbol,
                    'data': data,
                    'timestamp': datetime.now().isoformat()
                }, room=list(subscribers))
                
                logger.debug(f"Broadcast update for {symbol} to {len(subscribers)} subscribers")
        except Exception as e:
            logger.error(f"Error broadcasting stock update for {symbol}: {e}")

    async def broadcast_market_update(self, sio, data: Dict[str, Any]):
        """Broadcast market update to all market subscribers"""
        try:
            subscribers = self.get_market_subscribers()
            if subscribers:
                await sio.emit('marketUpdate', {
                    'data': data,
                    'timestamp': datetime.now().isoformat()
                }, room=list(subscribers))
                
                logger.debug(f"Broadcast market update to {len(subscribers)} subscribers")
        except Exception as e:
            logger.error(f"Error broadcasting market update: {e}")

    async def send_to_connection(self, sio, connection_id: str, event: str, data: Any):
        """Send data to a specific connection"""
        try:
            await sio.emit(event, data, room=connection_id)
            self._update_activity(connection_id)
        except Exception as e:
            logger.error(f"Error sending to connection {connection_id}: {e}")

# Global instance
socketio_manager = WebSocketManager()