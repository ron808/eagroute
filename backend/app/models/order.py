# =============================================================================
# ORDER MODEL
# =============================================================================
# Represents a customer order for food delivery.
#
# Order Lifecycle:
#   1. PENDING: Order created, waiting for bot assignment
#   2. ASSIGNED: Bot assigned, bot is en route to restaurant
#   3. PICKED_UP: Bot has collected food from restaurant
#   4. DELIVERED: Order delivered to customer
#   5. CANCELLED: Order was cancelled (optional state)
#
# Each order has:
#   - A restaurant (pickup location)
#   - A delivery location (customer's house)
#   - An assigned bot (after assignment)
#   - Timestamps for each state transition
# =============================================================================

from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Enum, func
from sqlalchemy.orm import relationship
import enum
from datetime import datetime
from app.database import Base


class OrderStatus(str, enum.Enum):
    """
    Possible states for an order.
    
    State transitions:
        PENDING -> ASSIGNED (bot assigned to order)
        ASSIGNED -> PICKED_UP (bot arrives at restaurant)
        PICKED_UP -> DELIVERED (bot arrives at delivery location)
        
        Any state -> CANCELLED (order cancelled)
    """
    PENDING = "PENDING"         # Waiting for bot assignment
    ASSIGNED = "ASSIGNED"       # Bot assigned, en route to pickup
    PICKED_UP = "PICKED_UP"     # Bot has the food, en route to delivery
    DELIVERED = "DELIVERED"     # Order completed
    CANCELLED = "CANCELLED"     # Order was cancelled


class Order(Base):
    """
    A customer order for food delivery.
    
    Orders flow through the system from creation to delivery:
    1. Customer creates order (selects restaurant and delivery location)
    2. System assigns an available bot
    3. Bot picks up food from restaurant
    4. Bot delivers food to customer
    
    Attributes:
        id: Unique identifier
        restaurant_id: Which restaurant to pick up from
        pickup_node_id: Node where the restaurant is (denormalized for convenience)
        delivery_node_id: Node where the customer wants delivery
        bot_id: Assigned bot (NULL until assigned)
        status: Current state in the order lifecycle
        created_at: When the order was placed
        assigned_at: When a bot was assigned
        picked_up_at: When the bot picked up the food
        delivered_at: When the order was delivered
        
    Relationships:
        restaurant: The Restaurant object
        pickup_node: The Node where pickup happens
        delivery_node: The Node where delivery happens
        bot: The assigned Bot (if any)
    
    Example:
        Order(
            restaurant_id=1,  # RAMEN
            pickup_node_id=22,
            delivery_node_id=1,  # House at (0,0)
            status=OrderStatus.PENDING
        )
    """
    
    # Table name in the database
    __tablename__ = "orders"
    
    # -------------------------------------------------------------------------
    # Columns
    # -------------------------------------------------------------------------
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Which restaurant is this order from?
    restaurant_id = Column(
        Integer, 
        ForeignKey("restaurants.id"), 
        nullable=False,
        index=True
    )
    
    # Pickup location (the restaurant's node)
    # This is technically redundant (we could get it from restaurant.node_id)
    # but having it directly makes queries simpler and faster
    pickup_node_id = Column(
        Integer, 
        ForeignKey("nodes.id"), 
        nullable=False
    )
    
    # Delivery location (the customer's house)
    delivery_node_id = Column(
        Integer, 
        ForeignKey("nodes.id"), 
        nullable=False,
        index=True
    )
    
    # Assigned bot (NULL until a bot is assigned)
    bot_id = Column(
        Integer, 
        ForeignKey("bots.id"), 
        nullable=True,
        index=True
    )
    
    # Current status of the order
    status = Column(
        Enum(OrderStatus),
        default=OrderStatus.PENDING,
        nullable=False,
        index=True
    )
    
    # -------------------------------------------------------------------------
    # Timestamps
    # -------------------------------------------------------------------------
    
    # When the order was created
    created_at = Column(
        DateTime,
        default=func.now(),
        nullable=False
    )
    
    # When a bot was assigned to this order
    assigned_at = Column(DateTime, nullable=True)
    
    # When the bot picked up the food
    picked_up_at = Column(DateTime, nullable=True)
    
    # When the order was delivered
    delivered_at = Column(DateTime, nullable=True)
    
    # -------------------------------------------------------------------------
    # Relationships
    # -------------------------------------------------------------------------
    
    # The restaurant this order is from
    restaurant = relationship("Restaurant", back_populates="orders")
    
    # The pickup location node
    pickup_node = relationship("Node", foreign_keys=[pickup_node_id])
    
    # The delivery location node
    delivery_node = relationship("Node", foreign_keys=[delivery_node_id])
    
    # The bot assigned to this order (if any)
    bot = relationship("Bot", back_populates="orders")
    
    # Status history for audit trail
    status_history = relationship(
        "OrderStatusHistory",
        back_populates="order",
        order_by="OrderStatusHistory.changed_at"
    )
    
    # -------------------------------------------------------------------------
    # Methods
    # -------------------------------------------------------------------------
    
    def __repr__(self):
        """String representation for debugging."""
        return f"<Order(id={self.id}, restaurant={self.restaurant_id}, status={self.status}, bot={self.bot_id})>"
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "restaurant_id": self.restaurant_id,
            "restaurant_name": self.restaurant.name if self.restaurant else None,
            "pickup_node_id": self.pickup_node_id,
            "pickup_location": {
                "x": self.pickup_node.x if self.pickup_node else None,
                "y": self.pickup_node.y if self.pickup_node else None,
            },
            "delivery_node_id": self.delivery_node_id,
            "delivery_location": {
                "x": self.delivery_node.x if self.delivery_node else None,
                "y": self.delivery_node.y if self.delivery_node else None,
            },
            "bot_id": self.bot_id,
            "bot_name": self.bot.name if self.bot else None,
            "status": self.status.value if self.status else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "assigned_at": self.assigned_at.isoformat() if self.assigned_at else None,
            "picked_up_at": self.picked_up_at.isoformat() if self.picked_up_at else None,
            "delivered_at": self.delivered_at.isoformat() if self.delivered_at else None,
        }
    
    def assign_to_bot(self, bot_id: int) -> None:
        """
        Assign this order to a bot.
        
        Updates status to ASSIGNED and records the assignment time.
        
        Args:
            bot_id: The ID of the bot to assign
        """
        self.bot_id = bot_id
        self.status = OrderStatus.ASSIGNED
        self.assigned_at = datetime.utcnow()
    
    def mark_picked_up(self) -> None:
        """
        Mark this order as picked up by the bot.
        
        Called when the bot arrives at the restaurant.
        """
        self.status = OrderStatus.PICKED_UP
        self.picked_up_at = datetime.utcnow()
    
    def mark_delivered(self) -> None:
        """
        Mark this order as delivered.
        
        Called when the bot arrives at the delivery location.
        """
        self.status = OrderStatus.DELIVERED
        self.delivered_at = datetime.utcnow()
    
    def cancel(self) -> None:
        """
        Cancel this order.
        
        Can be called at any point before delivery.
        """
        self.status = OrderStatus.CANCELLED
