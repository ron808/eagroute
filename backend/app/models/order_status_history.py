# =============================================================================
# ORDER STATUS HISTORY MODEL
# =============================================================================
# Audit trail that tracks every status change for orders.
#
# This is the "advanced database concept" mentioned in the requirements.
# Every time an order's status changes, a record is automatically created
# in this table (via a database trigger).
#
# Benefits:
#   - Full history of what happened to each order
#   - Can debug delivery issues ("why did this take so long?")
#   - Can calculate metrics (average time in each state)
#   - Data integrity (can't accidentally lose status history)
# =============================================================================

from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base


class OrderStatusHistory(Base):
    """
    Audit trail record for order status changes.
    
    Every time an order's status changes (PENDING -> ASSIGNED, etc.),
    a new record is created in this table. This happens automatically
    via a database trigger, so the application code doesn't need to
    explicitly create these records.
    
    This provides:
    - Complete history of order lifecycle
    - Debugging capability ("what happened to order #42?")
    - Analytics data (average pickup time, delivery time, etc.)
    
    Attributes:
        id: Unique identifier
        order_id: The order this history belongs to
        old_status: Previous status (NULL for newly created orders)
        new_status: New status after the change
        changed_at: When the change occurred
        
    Relationships:
        order: The Order this history entry belongs to
    
    Example:
        OrderStatusHistory(
            order_id=42,
            old_status="PENDING",
            new_status="ASSIGNED",
            changed_at="2025-02-06 10:00:05"
        )
    """
    
    # Table name in the database
    __tablename__ = "order_status_history"
    
    # -------------------------------------------------------------------------
    # Columns
    # -------------------------------------------------------------------------
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Which order this history entry belongs to
    order_id = Column(
        Integer, 
        ForeignKey("orders.id", ondelete="CASCADE"), 
        nullable=False,
        index=True
    )
    
    # The status before this change (NULL for new orders)
    old_status = Column(String(20), nullable=True)
    
    # The status after this change
    new_status = Column(String(20), nullable=False)
    
    # When the status changed
    changed_at = Column(
        DateTime,
        default=func.now(),
        nullable=False,
        index=True
    )
    
    # -------------------------------------------------------------------------
    # Relationships
    # -------------------------------------------------------------------------
    
    # The order this history entry belongs to
    order = relationship("Order", back_populates="status_history")
    
    # -------------------------------------------------------------------------
    # Methods
    # -------------------------------------------------------------------------
    
    def __repr__(self):
        """String representation for debugging."""
        return f"<OrderStatusHistory(order={self.order_id}, {self.old_status} -> {self.new_status})>"
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "order_id": self.order_id,
            "old_status": self.old_status,
            "new_status": self.new_status,
            "changed_at": self.changed_at.isoformat() if self.changed_at else None,
        }


# =============================================================================
# DATABASE TRIGGER (PostgreSQL)
# =============================================================================
# This SQL creates a trigger that automatically logs status changes.
# We'll run this during database initialization.
#
# The trigger fires AFTER UPDATE on the orders table.
# If the status column changed, it inserts a record into order_status_history.

ORDER_STATUS_TRIGGER_SQL = """
-- Function that runs when order status changes
CREATE OR REPLACE FUNCTION log_order_status_change()
RETURNS TRIGGER AS $$
BEGIN
    -- Only log if status actually changed
    IF OLD.status IS DISTINCT FROM NEW.status THEN
        INSERT INTO order_status_history (order_id, old_status, new_status, changed_at)
        VALUES (NEW.id, OLD.status, NEW.status, NOW());
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Drop trigger if it exists (for idempotency)
DROP TRIGGER IF EXISTS order_status_change_trigger ON orders;

-- Create the trigger
CREATE TRIGGER order_status_change_trigger
AFTER UPDATE ON orders
FOR EACH ROW
EXECUTE FUNCTION log_order_status_change();
"""

# SQL to also log when orders are first created (INSERT)
ORDER_INSERT_TRIGGER_SQL = """
-- Function that runs when a new order is created
CREATE OR REPLACE FUNCTION log_order_creation()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO order_status_history (order_id, old_status, new_status, changed_at)
    VALUES (NEW.id, NULL, NEW.status, NOW());
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Drop trigger if it exists (for idempotency)
DROP TRIGGER IF EXISTS order_creation_trigger ON orders;

-- Create the trigger
CREATE TRIGGER order_creation_trigger
AFTER INSERT ON orders
FOR EACH ROW
EXECUTE FUNCTION log_order_creation();
"""
