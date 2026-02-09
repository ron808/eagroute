# =============================================================================
# ORDERS ROUTER - Order CRUD endpoints
# =============================================================================
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.models import Order, Restaurant, Node, Bot
from app.models.order import OrderStatus
from app.models.bot import BotStatus
from app.schemas import OrderCreate, OrderResponse, OrderStatusHistory

router = APIRouter()


@router.get("", response_model=List[OrderResponse])
def get_orders(
    status: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Get all orders, optionally filtered by status.
    
    Query params:
        status: Filter by order status (PENDING, ASSIGNED, PICKED_UP, DELIVERED, CANCELLED)
        limit: Maximum number of orders to return (default 100)
    """
    query = db.query(Order)
    
    if status:
        try:
            status_enum = OrderStatus(status.upper())
            query = query.filter(Order.status == status_enum)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid status: {status}")
    
    orders = query.order_by(Order.created_at.desc()).limit(limit).all()
    
    return [
        OrderResponse(
            id=o.id,
            restaurant_id=o.restaurant_id,
            restaurant_name=o.restaurant.name if o.restaurant else None,
            pickup_node_id=o.pickup_node_id,
            delivery_node_id=o.delivery_node_id,
            bot_id=o.bot_id,
            bot_name=o.bot.name if o.bot else None,
            status=o.status,
            created_at=o.created_at,
            assigned_at=o.assigned_at,
            picked_up_at=o.picked_up_at,
            delivered_at=o.delivered_at
        )
        for o in orders
    ]


@router.post("", response_model=OrderResponse, status_code=201)
def create_order(order_data: OrderCreate, db: Session = Depends(get_db)):
    """
    Create a new order.
    
    Request body:
        restaurant_id: ID of the restaurant to order from
        delivery_node_id: ID of the node to deliver to (must be a delivery point)
    """
    # Validate restaurant exists
    restaurant = db.query(Restaurant).filter(Restaurant.id == order_data.restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    
    # Validate delivery node exists and is a delivery point
    delivery_node = db.query(Node).filter(Node.id == order_data.delivery_node_id).first()
    if not delivery_node:
        raise HTTPException(status_code=404, detail="Delivery node not found")
    if not delivery_node.is_delivery_point:
        raise HTTPException(status_code=400, detail="Selected node is not a valid delivery point")
    
    # Create the order
    order = Order(
        restaurant_id=restaurant.id,
        pickup_node_id=restaurant.node_id,
        delivery_node_id=delivery_node.id,
        status=OrderStatus.PENDING
    )
    
    db.add(order)
    db.commit()
    db.refresh(order)
    
    # Try to assign to an available bot immediately
    assigned = try_assign_order(order, db)
    
    return OrderResponse(
        id=order.id,
        restaurant_id=order.restaurant_id,
        restaurant_name=restaurant.name,
        pickup_node_id=order.pickup_node_id,
        delivery_node_id=order.delivery_node_id,
        bot_id=order.bot_id,
        bot_name=order.bot.name if order.bot else None,
        status=order.status,
        created_at=order.created_at,
        assigned_at=order.assigned_at,
        picked_up_at=order.picked_up_at,
        delivered_at=order.delivered_at
    )


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(order_id: int, db: Session = Depends(get_db)):
    """Get a specific order by ID."""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    return OrderResponse(
        id=order.id,
        restaurant_id=order.restaurant_id,
        restaurant_name=order.restaurant.name if order.restaurant else None,
        pickup_node_id=order.pickup_node_id,
        delivery_node_id=order.delivery_node_id,
        bot_id=order.bot_id,
        bot_name=order.bot.name if order.bot else None,
        status=order.status,
        created_at=order.created_at,
        assigned_at=order.assigned_at,
        picked_up_at=order.picked_up_at,
        delivered_at=order.delivered_at
    )


@router.delete("/{order_id}", status_code=204)
def cancel_order(order_id: int, db: Session = Depends(get_db)):
    """
    Cancel an order.
    Only PENDING and ASSIGNED orders can be cancelled.
    """
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order.status not in [OrderStatus.PENDING, OrderStatus.ASSIGNED]:
        raise HTTPException(
            status_code=400, 
            detail=f"Cannot cancel order with status {order.status.value}"
        )
    
    # If assigned to a bot, free up the bot
    if order.bot_id:
        # Check if bot has other orders, if not set to IDLE
        other_orders = db.query(Order).filter(
            Order.bot_id == order.bot_id,
            Order.id != order.id,
            Order.status.in_([OrderStatus.ASSIGNED, OrderStatus.PICKED_UP])
        ).count()
        
        if other_orders == 0:
            bot = db.query(Bot).filter(Bot.id == order.bot_id).first()
            if bot:
                bot.status = BotStatus.IDLE
    
    order.status = OrderStatus.CANCELLED
    db.commit()
    
    return None


@router.get("/{order_id}/history", response_model=List[OrderStatusHistory])
def get_order_history(order_id: int, db: Session = Depends(get_db)):
    """Get the status history for an order (audit trail)."""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    from app.models import OrderStatusHistory as HistoryModel
    
    history = db.query(HistoryModel).filter(
        HistoryModel.order_id == order_id
    ).order_by(HistoryModel.changed_at.asc()).all()
    
    return [
        OrderStatusHistory(
            id=h.id,
            order_id=h.order_id,
            old_status=h.old_status,
            new_status=h.new_status,
            changed_at=h.changed_at
        )
        for h in history
    ]


# =============================================================================
# Helper Functions
# =============================================================================
def try_assign_order(order: Order, db: Session) -> bool:
    """
    Try to assign an order to an available bot.
    Returns True if assigned, False otherwise.
    """
    from datetime import datetime
    
    # Find available bots (IDLE or MOVING with capacity)
    bots = db.query(Bot).filter(
        Bot.status.in_([BotStatus.IDLE, BotStatus.MOVING])
    ).all()
    
    for bot in bots:
        # Count current orders for this bot
        current_orders = db.query(Order).filter(
            Order.bot_id == bot.id,
            Order.status.in_([OrderStatus.ASSIGNED, OrderStatus.PICKED_UP])
        ).count()
        
        if current_orders < bot.max_capacity:
            # Assign to this bot
            order.bot_id = bot.id
            order.status = OrderStatus.ASSIGNED
            order.assigned_at = datetime.utcnow()
            
            # Update bot status if it was IDLE
            if bot.status == BotStatus.IDLE:
                bot.status = BotStatus.MOVING
            
            db.commit()
            return True
    
    return False
