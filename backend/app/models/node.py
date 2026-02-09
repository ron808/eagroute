# =============================================================================
# NODE MODEL
# =============================================================================
# Represents a point on the 9x9 grid map.
#
# The grid has 79 traversable nodes (not all positions have nodes).
# Each node has x,y coordinates and flags indicating what's at that location.
#
# Nodes can be:
#   - Regular pathway nodes (just for travel)
#   - Delivery points (houses where orders are delivered)
#   - Restaurant locations (where bots pick up food)
#   - The bot station (where bots start/idle)
# =============================================================================

from sqlalchemy import Column, Integer, Boolean, Index
from sqlalchemy.orm import relationship
from app.database import Base


class Node(Base):
    """
    A point on the delivery grid map.
    
    The town is represented as a sparse 9x9 grid with 79 traversable nodes.
    Coordinates start at (0,0) in the top-left corner.
    
    Attributes:
        id: Unique identifier (matches the CSV data)
        x: X coordinate (0-9, left to right)
        y: Y coordinate (0-9, top to bottom)
        is_delivery_point: True if this is a house/delivery destination
    
    Example:
        Node(id=1, x=0, y=0, is_delivery_point=True)  # House at top-left
        Node(id=22, x=4, y=2, is_delivery_point=False)  # Ramen restaurant
    """
    
    # Table name in the database
    __tablename__ = "nodes"
    
    # -------------------------------------------------------------------------
    # Columns
    # -------------------------------------------------------------------------
    
    # Primary key - we use the ID from the CSV file
    id = Column(Integer, primary_key=True, index=True)
    
    # Grid coordinates
    # x: 0 is leftmost, 9 is rightmost
    # y: 0 is topmost, 9 is bottommost
    x = Column(Integer, nullable=False)
    y = Column(Integer, nullable=False)
    
    # Is this a valid delivery destination?
    # True for the 14 houses where customers can receive orders
    is_delivery_point = Column(Boolean, default=False, nullable=False)
    
    # -------------------------------------------------------------------------
    # Relationships
    # -------------------------------------------------------------------------
    
    # A node can have a restaurant at it (one-to-one, optional)
    restaurant = relationship("Restaurant", back_populates="node", uselist=False)
    
    # -------------------------------------------------------------------------
    # Indexes
    # -------------------------------------------------------------------------
    
    # Index for fast coordinate lookups
    # Useful when finding a node by its x,y position
    __table_args__ = (
        Index("idx_node_coordinates", "x", "y", unique=True),
    )
    
    # -------------------------------------------------------------------------
    # Methods
    # -------------------------------------------------------------------------
    
    def __repr__(self):
        """String representation for debugging."""
        return f"<Node(id={self.id}, x={self.x}, y={self.y}, delivery={self.is_delivery_point})>"
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "x": self.x,
            "y": self.y,
            "is_delivery_point": self.is_delivery_point,
        }
    
    def distance_to(self, other: "Node") -> int:
        """
        Calculate Manhattan distance to another node.
        
        Note: This is the straight-line grid distance, not accounting
        for blocked paths. Use the pathfinding service for actual routes.
        
        Args:
            other: Another Node to calculate distance to
            
        Returns:
            int: Manhattan distance (|x1-x2| + |y1-y2|)
        """
        return abs(self.x - other.x) + abs(self.y - other.y)
