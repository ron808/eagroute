# =============================================================================
# SIMULATION SERVICE - Bot Movement Engine
# =============================================================================
# This is the brain of the delivery system.
#
# Each "tick" of the simulation:
#   1. Assigns pending orders to available bots
#   2. Calculates routes for bots with orders
#   3. Moves each bot one step along its route
#   4. Handles pickups when bots reach restaurants
#   5. Handles deliveries when bots reach destinations
# =============================================================================

from typing import Dict, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from app.models import Bot, Order, Node, Restaurant
from app.models.bot import BotStatus
from app.models.order import OrderStatus
from app.services.pathfinding import PathfindingService


class SimulationService:
    """
    Service that runs the delivery simulation.
    
    Manages bot movement, order assignment, pickups and deliveries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize the simulation service.
        
        Args:
            db: Database session
        """
        self.db = db
        self.pathfinder = PathfindingService(db)
        
        # Cache bot routes: bot_id -> list of node_ids to visit
        self._bot_routes: Dict[int, List[int]] = {}
        
        # Cache bot targets: bot_id -> (target_node_id, action, order_id)
        # action is 'PICKUP' or 'DELIVER'
        self._bot_targets: Dict[int, tuple] = {}
    
    def tick(self) -> Dict:
        """
        Advance the simulation by one tick.
        
        Returns:
            Dict with tick results (orders delivered, bots moved, etc.)
        """
        results = {
            "orders_assigned": 0,
            "orders_picked_up": 0,
            "orders_delivered": 0,
            "bots_moved": 0,
        }
        
        # Step 1: Assign pending orders to available bots
        results["orders_assigned"] = self._assign_pending_orders()
        
        # Step 2: Calculate routes for bots that need them
        self._calculate_bot_routes()
        
        # Step 3: Move bots and handle pickups/deliveries
        move_results = self._move_bots()
        results["bots_moved"] = move_results["moved"]
        results["orders_picked_up"] = move_results["picked_up"]
        results["orders_delivered"] = move_results["delivered"]
        
        return results
    
    def _assign_pending_orders(self) -> int:
        """
        Assign pending orders to available bots.
        
        Strategy: Simple greedy assignment
        - Find bots with capacity
        - Assign orders to the closest available bot
        
        Returns:
            Number of orders assigned
        """
        assigned = 0

        pending_orders = self.db.query(Order).filter(
            Order.status == OrderStatus.PENDING
        ).all()

        for order in pending_orders:
            # Find ALL available bots
            available_bots = self.db.query(Bot).filter(
                Bot.status.in_([BotStatus.IDLE, BotStatus.MOVING])
            ).all()

            # Filter by capacity and find closest
            best_bot = None
            best_distance = float('inf')

            for bot in available_bots:
                current_orders = self.db.query(Order).filter(
                    Order.bot_id == bot.id,
                    Order.status.in_([OrderStatus.ASSIGNED, OrderStatus.PICKED_UP])
                ).count()

                if current_orders >= bot.max_capacity:
                    continue

                if bot.current_node_id:
                    distance = self.pathfinder.get_path_length(
                        bot.current_node_id,
                        order.pickup_node_id
                    )
                    # Pick bot with shortest distance
                    if distance is not None and distance < best_distance:
                        best_distance = distance
                        best_bot = bot

            if best_bot:
                order.bot_id = best_bot.id
                order.status = OrderStatus.ASSIGNED
                order.assigned_at = datetime.utcnow()

                if best_bot.status == BotStatus.IDLE:
                    best_bot.status = BotStatus.MOVING

                assigned += 1

        self.db.commit()
        return assigned

    def _calculate_bot_routes(self):
        """
        Calculate routes for bots that have orders but no route.
        
        Simple strategy:
        1. If bot has ASSIGNED orders, go to pickup first
        2. If bot has PICKED_UP orders, go to delivery
        """
        bots = self.db.query(Bot).filter(
            Bot.status.in_([BotStatus.MOVING, BotStatus.IDLE])
        ).all()
        
        for bot in bots:
            # Skip if bot already has a route
            if bot.id in self._bot_routes and self._bot_routes[bot.id]:
                continue
            
            # Get bot's active orders
            orders = self.db.query(Order).filter(
                Order.bot_id == bot.id,
                Order.status.in_([OrderStatus.ASSIGNED, OrderStatus.PICKED_UP])
            ).all()
            
            if not orders:
                # No orders, bot should be idle
                if bot.status != BotStatus.IDLE:
                    bot.status = BotStatus.IDLE
                continue
            
            # Prioritize: First pickup all ASSIGNED, then deliver all PICKED_UP
            assigned_orders = [o for o in orders if o.status == OrderStatus.ASSIGNED]
            picked_up_orders = [o for o in orders if o.status == OrderStatus.PICKED_UP]
            
            target_node = None
            action = None
            target_order = None
            
            if assigned_orders:
                # Go to pickup (find closest restaurant)
                closest_order = min(
                    assigned_orders,
                    key=lambda o: self.pathfinder.get_path_length(
                        bot.current_node_id, o.pickup_node_id
                    ) or float('inf')
                )
                target_node = closest_order.pickup_node_id
                action = "PICKUP"
                target_order = closest_order
            elif picked_up_orders:
                # Go to delivery (find closest delivery point)
                closest_order = min(
                    picked_up_orders,
                    key=lambda o: self.pathfinder.get_path_length(
                        bot.current_node_id, o.delivery_node_id
                    ) or float('inf')
                )
                target_node = closest_order.delivery_node_id
                action = "DELIVER"
                target_order = closest_order
            
            if target_node and bot.current_node_id:
                # Calculate path to target
                path = self.pathfinder.find_path(bot.current_node_id, target_node)
                if path:
                    # Remove current position from path
                    self._bot_routes[bot.id] = path[1:] if len(path) > 1 else []
                    self._bot_targets[bot.id] = (target_node, action, target_order.id if target_order else None)
        
        self.db.commit()
    
    def _move_bots(self) -> Dict:
        """
        Move each bot one step along its route.
        Handle pickups and deliveries when bots arrive at targets.
        
        Returns:
            Dict with movement results
        """
        results = {"moved": 0, "picked_up": 0, "delivered": 0}
        
        bots = self.db.query(Bot).filter(
            Bot.status == BotStatus.MOVING
        ).all()
        
        for bot in bots:
            route = self._bot_routes.get(bot.id, [])
            
            if not route:
                # No more steps, check if at target
                self._handle_arrival(bot, results)
                continue
            
            # Move one step
            next_node_id = route.pop(0)
            bot.current_node_id = next_node_id
            results["moved"] += 1
            
            # Update cached route
            self._bot_routes[bot.id] = route
            
            # Check if arrived at target
            if not route:
                self._handle_arrival(bot, results)
        
        self.db.commit()
        return results
    
    def _handle_arrival(self, bot: Bot, results: Dict):
        """
        Handle bot arriving at a target (pickup or delivery).
        
        Args:
            bot: The bot that arrived
            results: Results dict to update
        """
        target_info = self._bot_targets.get(bot.id)
        if not target_info:
            return
        
        target_node, action, order_id = target_info
        
        # Verify bot is at target
        if bot.current_node_id != target_node:
            return
        
        if action == "PICKUP":
            # Pick up ALL assigned orders at this restaurant
            orders = self.db.query(Order).filter(
                Order.bot_id == bot.id,
                Order.status == OrderStatus.ASSIGNED,
                Order.pickup_node_id == target_node
            ).all()
            
            for order in orders:
                order.status = OrderStatus.PICKED_UP
                order.picked_up_at = datetime.utcnow()
                results["picked_up"] += 1
            
            bot.status = BotStatus.PICKING_UP
            
        elif action == "DELIVER":
            # Deliver ALL picked up orders for this location
            orders = self.db.query(Order).filter(
                Order.bot_id == bot.id,
                Order.status == OrderStatus.PICKED_UP,
                Order.delivery_node_id == target_node
            ).all()
            
            for order in orders:
                order.status = OrderStatus.DELIVERED
                order.delivered_at = datetime.utcnow()
                results["delivered"] += 1
            
            bot.status = BotStatus.DELIVERING
        
        # Clear target, will recalculate on next tick
        del self._bot_targets[bot.id]
        self._bot_routes[bot.id] = []
        
        # Check if bot has more work
        remaining_orders = self.db.query(Order).filter(
            Order.bot_id == bot.id,
            Order.status.in_([OrderStatus.ASSIGNED, OrderStatus.PICKED_UP])
        ).count()
        
        if remaining_orders == 0:
            bot.status = BotStatus.IDLE
        else:
            bot.status = BotStatus.MOVING
    
    def get_bot_route(self, bot_id: int) -> List[int]:
        """Get the current route for a bot."""
        return self._bot_routes.get(bot_id, [])
    
    def get_bot_target(self, bot_id: int) -> Optional[tuple]:
        """Get the current target for a bot."""
        return self._bot_targets.get(bot_id)
