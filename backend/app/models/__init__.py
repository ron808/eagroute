# =============================================================================
# MODELS - SQLAlchemy Database Models
# =============================================================================
# This package contains all database models for EagRoute.
#
# Each model represents a table in the PostgreSQL database.
# SQLAlchemy ORM maps these Python classes to database tables.
#
# Models:
#   - Node: Points on the 9x9 grid (79 total)
#   - Restaurant: Food pickup locations (4 total)
#   - Bot: Delivery robots (5 total)
#   - Order: Customer orders
#   - BlockedEdge: Impassable paths between nodes
#   - OrderStatusHistory: Audit trail for order status changes
# =============================================================================

# Import all models so they can be accessed from app.models
from app.models.node import Node
from app.models.restaurant import Restaurant
from app.models.bot import Bot
from app.models.order import Order
from app.models.blocked_edge import BlockedEdge
from app.models.order_status_history import OrderStatusHistory

# List all models for easy access
__all__ = [
    "Node",
    "Restaurant", 
    "Bot",
    "Order",
    "BlockedEdge",
    "OrderStatusHistory",
]
