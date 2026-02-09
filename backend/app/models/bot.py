# =============================================================================
# BOT MODEL
# =============================================================================
# Represents a delivery bot (autonomous electric robot).
#
# There are 5 bots in the system, each can carry up to 3 orders.
# Bots start at the bot station and move around the grid picking up
# and delivering orders.
#
# Bot States:
#   - IDLE: Waiting for orders at current location
#   - MOVING: Traveling to a pickup or delivery location
#   - PICKING_UP: At a restaurant, picking up orders
#   - DELIVERING: At a house, delivering orders
# =============================================================================

from sqlalchemy import Column, Integer, String, ForeignKey, Enum
from sqlalchemy.orm import relationship
import enum
from app.database import Base


class BotStatus(str, enum.Enum):
    """
    Possible states for a delivery bot.
    
    State transitions:
        IDLE -> MOVING (when assigned an order)
        MOVING -> PICKING_UP (when arriving at restaurant)
        PICKING_UP -> MOVING (after picking up, heading to delivery)
        MOVING -> DELIVERING (when arriving at delivery location)
        DELIVERING -> MOVING (more deliveries) or IDLE (no more orders)
    """
    IDLE = "IDLE"               # Waiting for orders
    MOVING = "MOVING"           # En route to destination
    PICKING_UP = "PICKING_UP"   # At restaurant, loading orders
    DELIVERING = "DELIVERING"   # At house, dropping off orders


class Bot(Base):
    """
    An autonomous delivery robot.
    
    Bots navigate the grid to pick up orders from restaurants and
    deliver them to customers. Each bot has a capacity limit and
    can only carry a certain number of orders at once.
    
    Attributes:
        id: Unique identifier
        name: Display name (e.g., "Bot-1", "Bot-2")
        current_node_id: The node where the bot currently is
        status: Current state (IDLE, MOVING, PICKING_UP, DELIVERING)
        max_capacity: Maximum orders this bot can carry (default 3)
        
    Relationships:
        current_node: The Node where this bot is located
        orders: Orders currently assigned to this bot
    
    Example:
        Bot(id=1, name="Bot-1", current_node_id=29, status=BotStatus.IDLE)
    """
    
    # Table name in the database
    __tablename__ = "bots"
    
    # -------------------------------------------------------------------------
    # Columns
    # -------------------------------------------------------------------------
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Display name for the bot
    name = Column(String(50), unique=True, nullable=False)
    
    # Current location on the grid
    current_node_id = Column(Integer, ForeignKey("nodes.id"), nullable=True)
    
    # Current status/state of the bot
    status = Column(
        Enum(BotStatus),
        default=BotStatus.IDLE,
        nullable=False
    )
    
    # Maximum number of orders this bot can carry at once
    max_capacity = Column(Integer, default=3, nullable=False)
    
    # -------------------------------------------------------------------------
    # Relationships
    # -------------------------------------------------------------------------
    
    # The node where this bot is currently located
    current_node = relationship("Node")
    
    # Orders currently assigned to this bot
    # Only includes orders that are ASSIGNED or PICKED_UP, not DELIVERED
    orders = relationship(
        "Order",
        back_populates="bot",
        foreign_keys="Order.bot_id"
    )
    
    # -------------------------------------------------------------------------
    # Properties
    # -------------------------------------------------------------------------
    
    @property
    def current_order_count(self) -> int:
        """
        Count of orders currently being handled by this bot.
        
        Only counts orders that are ASSIGNED or PICKED_UP.
        PENDING and DELIVERED orders don't count against capacity.
        """
        if not self.orders:
            return 0
        return len([
            o for o in self.orders 
            if o.status in ("ASSIGNED", "PICKED_UP")
        ])
    
    @property
    def available_capacity(self) -> int:
        """
        How many more orders this bot can accept.
        """
        return self.max_capacity - self.current_order_count
    
    @property
    def has_capacity(self) -> bool:
        """
        Whether this bot can accept more orders.
        """
        return self.available_capacity > 0
    
    @property
    def is_available(self) -> bool:
        """
        Whether this bot is available for new assignments.
        A bot is available if it has capacity and is either IDLE or already MOVING.
        """
        return self.has_capacity and self.status in (BotStatus.IDLE, BotStatus.MOVING)
    
    # -------------------------------------------------------------------------
    # Methods
    # -------------------------------------------------------------------------
    
    def __repr__(self):
        """String representation for debugging."""
        return f"<Bot(id={self.id}, name={self.name}, status={self.status}, node={self.current_node_id})>"
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status.value if self.status else None,
            "current_node_id": self.current_node_id,
            "location": {
                "x": self.current_node.x if self.current_node else None,
                "y": self.current_node.y if self.current_node else None,
            },
            "max_capacity": self.max_capacity,
            "current_order_count": self.current_order_count,
            "available_capacity": self.available_capacity,
        }
