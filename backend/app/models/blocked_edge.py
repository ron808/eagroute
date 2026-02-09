# =============================================================================
# BLOCKED EDGE MODEL
# =============================================================================
# Represents a blocked/impassable path between two nodes.
#
# The grid has 19 blocked edges that bots cannot traverse.
# These create obstacles that make route optimization interesting.
#
# Blocked edges are bidirectional - if you can't go from A to B,
# you also can't go from B to A.
#
# Example blocked paths from the data:
#   - Node 4 (3,0) <-> Node 12 (3,1)
#   - Node 6 (5,0) <-> Node 14 (5,1)
#   etc.
# =============================================================================

from sqlalchemy import Column, Integer, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base


class BlockedEdge(Base):
    """
    A blocked path between two nodes that bots cannot traverse.
    
    The pathfinding algorithm must avoid these edges when calculating
    routes. Blocked edges are bidirectional - if (A,B) is blocked,
    then (B,A) is also blocked.
    
    Note: We only store each blocked edge once (from_node_id < to_node_id)
    to avoid duplicate entries. The pathfinding code checks both directions.
    
    Attributes:
        id: Unique identifier
        from_node_id: One end of the blocked path
        to_node_id: Other end of the blocked path
        
    Relationships:
        from_node: The Node at one end
        to_node: The Node at the other end
    
    Example:
        BlockedEdge(from_node_id=4, to_node_id=12)
        # Means you can't travel between node 4 and node 12
    """
    
    # Table name in the database
    __tablename__ = "blocked_edges"
    
    # -------------------------------------------------------------------------
    # Columns
    # -------------------------------------------------------------------------
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # The two nodes that have a blocked path between them
    from_node_id = Column(
        Integer, 
        ForeignKey("nodes.id"), 
        nullable=False,
        index=True
    )
    
    to_node_id = Column(
        Integer, 
        ForeignKey("nodes.id"), 
        nullable=False,
        index=True
    )
    
    # -------------------------------------------------------------------------
    # Relationships
    # -------------------------------------------------------------------------
    
    # The node at one end of the blocked edge
    from_node = relationship("Node", foreign_keys=[from_node_id])
    
    # The node at the other end of the blocked edge
    to_node = relationship("Node", foreign_keys=[to_node_id])
    
    # -------------------------------------------------------------------------
    # Constraints and Indexes
    # -------------------------------------------------------------------------
    
    __table_args__ = (
        # Ensure we don't have duplicate blocked edges
        UniqueConstraint('from_node_id', 'to_node_id', name='unique_blocked_edge'),
        
        # Index for fast lookup when checking if an edge is blocked
        Index('idx_blocked_edge_lookup', 'from_node_id', 'to_node_id'),
    )
    
    # -------------------------------------------------------------------------
    # Methods
    # -------------------------------------------------------------------------
    
    def __repr__(self):
        """String representation for debugging."""
        return f"<BlockedEdge(from={self.from_node_id}, to={self.to_node_id})>"
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "from_node_id": self.from_node_id,
            "to_node_id": self.to_node_id,
            "from_location": {
                "x": self.from_node.x if self.from_node else None,
                "y": self.from_node.y if self.from_node else None,
            },
            "to_location": {
                "x": self.to_node.x if self.to_node else None,
                "y": self.to_node.y if self.to_node else None,
            },
        }
    
    @staticmethod
    def is_blocked(from_id: int, to_id: int, blocked_set: set) -> bool:
        """
        Check if an edge is blocked.
        
        This is a utility method used by the pathfinding algorithm.
        It checks both directions since blocked edges are bidirectional.
        
        Args:
            from_id: Starting node ID
            to_id: Ending node ID
            blocked_set: Set of (from_id, to_id) tuples representing blocked edges
            
        Returns:
            bool: True if the edge is blocked, False otherwise
        """
        return (from_id, to_id) in blocked_set or (to_id, from_id) in blocked_set
