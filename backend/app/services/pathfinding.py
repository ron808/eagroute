# =============================================================================
# PATHFINDING SERVICE - A* Algorithm
# =============================================================================
# Finds the shortest path between two nodes on the grid,
# avoiding blocked edges.
#
# A* is a best-first search algorithm that uses a heuristic
# (Manhattan distance) to efficiently find the optimal path.
# =============================================================================

import heapq
from typing import Dict, List, Optional, Set, Tuple
from sqlalchemy.orm import Session

from app.models import Node, BlockedEdge


class PathfindingService:
    """
    Service for finding optimal paths on the grid.
    
    Uses A* algorithm with Manhattan distance heuristic.
    Caches the graph structure for performance.
    """
    
    def __init__(self, db: Session):
        """
        Initialize the pathfinding service.
        
        Args:
            db: Database session to load grid data
        """
        self.db = db
        self._nodes: Dict[int, Tuple[int, int]] = {}  # node_id -> (x, y)
        self._coord_to_node: Dict[Tuple[int, int], int] = {}  # (x, y) -> node_id
        self._blocked_edges: Set[Tuple[int, int]] = set()
        self._loaded = False
    
    def _load_grid(self):
        """Load grid data from database (lazy loading)."""
        if self._loaded:
            return
        
        # Load all nodes
        nodes = self.db.query(Node).all()
        for node in nodes:
            self._nodes[node.id] = (node.x, node.y)
            self._coord_to_node[(node.x, node.y)] = node.id
        
        # Load blocked edges (store both directions)
        blocked = self.db.query(BlockedEdge).all()
        for edge in blocked:
            self._blocked_edges.add((edge.from_node_id, edge.to_node_id))
            self._blocked_edges.add((edge.to_node_id, edge.from_node_id))
        
        self._loaded = True
    
    def _get_neighbors(self, node_id: int) -> List[int]:
        """
        Get valid neighboring nodes (not blocked).
        
        Neighbors are nodes that are exactly 1 step away
        (up, down, left, right) and not blocked.
        
        Args:
            node_id: The node to find neighbors for
            
        Returns:
            List of neighboring node IDs
        """
        if node_id not in self._nodes:
            return []
        
        x, y = self._nodes[node_id]
        neighbors = []
        
        # Check all 4 directions: up, down, left, right
        for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
            nx, ny = x + dx, y + dy
            
            # Check if there's a node at this position
            if (nx, ny) in self._coord_to_node:
                neighbor_id = self._coord_to_node[(nx, ny)]
                
                # Check if edge is blocked
                if (node_id, neighbor_id) not in self._blocked_edges:
                    neighbors.append(neighbor_id)
        
        return neighbors
    
    def _heuristic(self, node_id: int, goal_id: int) -> int:
        """
        Calculate Manhattan distance heuristic.
        
        Args:
            node_id: Current node
            goal_id: Goal node
            
        Returns:
            Estimated distance (Manhattan distance)
        """
        if node_id not in self._nodes or goal_id not in self._nodes:
            return float('inf')
        
        x1, y1 = self._nodes[node_id]
        x2, y2 = self._nodes[goal_id]
        
        return abs(x1 - x2) + abs(y1 - y2)
    
    def find_path(self, start_id: int, goal_id: int) -> Optional[List[int]]:
        """
        Find the shortest path between two nodes using A*.
        
        Args:
            start_id: Starting node ID
            goal_id: Goal node ID
            
        Returns:
            List of node IDs representing the path (including start and goal),
            or None if no path exists.
        """
        self._load_grid()
        
        # Validate nodes exist
        if start_id not in self._nodes or goal_id not in self._nodes:
            return None
        
        # Already at goal
        if start_id == goal_id:
            return [start_id]
        
        # A* algorithm
        # Priority queue: (f_score, node_id)
        open_set = [(0, start_id)]
        
        # Track where we came from to reconstruct path
        came_from: Dict[int, int] = {}
        
        # g_score: cost from start to this node
        g_score: Dict[int, float] = {start_id: 0}
        
        # f_score: g_score + heuristic
        f_score: Dict[int, float] = {start_id: self._heuristic(start_id, goal_id)}
        
        # Track visited nodes
        closed_set: Set[int] = set()
        
        while open_set:
            # Get node with lowest f_score
            _, current = heapq.heappop(open_set)
            
            # Found the goal!
            if current == goal_id:
                return self._reconstruct_path(came_from, current)
            
            # Skip if already processed
            if current in closed_set:
                continue
            closed_set.add(current)
            
            # Check all neighbors
            for neighbor in self._get_neighbors(current):
                if neighbor in closed_set:
                    continue
                
                # Calculate tentative g_score (each step costs 1)
                tentative_g = g_score[current] + 1
                
                # Is this a better path to the neighbor?
                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + self._heuristic(neighbor, goal_id)
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))
        
        # No path found
        return None
    
    def _reconstruct_path(self, came_from: Dict[int, int], current: int) -> List[int]:
        """
        Reconstruct the path from start to goal.
        
        Args:
            came_from: Dictionary mapping each node to its predecessor
            current: The goal node
            
        Returns:
            List of node IDs from start to goal
        """
        path = [current]
        while current in came_from:
            current = came_from[current]
            path.append(current)
        path.reverse()
        return path
    
    def get_path_length(self, start_id: int, goal_id: int) -> Optional[int]:
        """
        Get the length of the shortest path (number of steps).
        
        Args:
            start_id: Starting node ID
            goal_id: Goal node ID
            
        Returns:
            Number of steps, or None if no path exists
        """
        path = self.find_path(start_id, goal_id)
        if path is None:
            return None
        return len(path) - 1  # Steps = nodes - 1
    
    def get_node_coords(self, node_id: int) -> Optional[Tuple[int, int]]:
        """Get the (x, y) coordinates of a node."""
        self._load_grid()
        return self._nodes.get(node_id)
