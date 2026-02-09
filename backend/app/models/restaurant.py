# =============================================================================
# RESTAURANT MODEL
# =============================================================================
# Represents a restaurant where bots pick up food orders.
#
# There are 4 restaurants in the system:
#   - RAMEN at node 22 (coordinates 4,2)
#   - CURRY at node 44 (coordinates 3,5)
#   - PIZZA at node 39 (coordinates 7,4)
#   - SUSHI at node 61 (coordinates 4,7)
#
# Business Rule: Each restaurant can produce 3 orders per 30 seconds.
# =============================================================================

from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class Restaurant(Base):
    """
    A restaurant where delivery bots pick up food.
    
    Restaurants are the origin points for all orders. When a customer
    places an order, the assigned bot must first travel to the restaurant
    to pick up the food before delivering it.
    
    Attributes:
        id: Unique identifier
        name: Restaurant name (RAMEN, CURRY, PIZZA, SUSHI)
        node_id: The grid node where this restaurant is located
        
    Relationships:
        node: The Node object where this restaurant is located
        orders: All orders placed at this restaurant
    
    Example:
        Restaurant(id=1, name="RAMEN", node_id=22)
    """
    
    # Table name in the database
    __tablename__ = "restaurants"
    
    # -------------------------------------------------------------------------
    # Columns
    # -------------------------------------------------------------------------
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Restaurant name - must be unique
    # Values: RAMEN, CURRY, PIZZA, SUSHI
    name = Column(String(50), unique=True, nullable=False, index=True)
    
    # Foreign key to the node where this restaurant is located
    node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False, unique=True)
    
    # -------------------------------------------------------------------------
    # Relationships
    # -------------------------------------------------------------------------
    
    # The node where this restaurant is located
    node = relationship("Node", back_populates="restaurant")
    
    # All orders placed at this restaurant
    orders = relationship("Order", back_populates="restaurant")
    
    # -------------------------------------------------------------------------
    # Methods
    # -------------------------------------------------------------------------
    
    def __repr__(self):
        """String representation for debugging."""
        return f"<Restaurant(id={self.id}, name={self.name}, node_id={self.node_id})>"
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "name": self.name,
            "node_id": self.node_id,
            "location": {
                "x": self.node.x if self.node else None,
                "y": self.node.y if self.node else None,
            }
        }
