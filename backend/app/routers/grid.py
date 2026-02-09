# =============================================================================
# GRID ROUTER - Map data endpoints
# =============================================================================
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models import Node, Restaurant, BlockedEdge
from app.schemas import (
    NodeResponse, 
    RestaurantResponse, 
    BlockedEdgeResponse,
    GridResponse
)

router = APIRouter()


@router.get("", response_model=GridResponse)
def get_grid(db: Session = Depends(get_db)):
    """
    Get complete grid data for the map visualization.
    Returns all nodes, restaurants, blocked edges, and delivery points.
    """
    # Get all nodes
    nodes = db.query(Node).all()
    
    # Get all restaurants with their node coordinates
    restaurants = db.query(Restaurant).all()
    restaurant_responses = []
    for r in restaurants:
        restaurant_responses.append(RestaurantResponse(
            id=r.id,
            name=r.name,
            node_id=r.node_id,
            x=r.node.x if r.node else None,
            y=r.node.y if r.node else None
        ))
    
    # Get all blocked edges
    blocked_edges = db.query(BlockedEdge).all()
    
    # Get delivery points (nodes where is_delivery_point=True)
    delivery_points = db.query(Node).filter(Node.is_delivery_point == True).all()
    
    return GridResponse(
        nodes=[NodeResponse.model_validate(n) for n in nodes],
        restaurants=restaurant_responses,
        blocked_edges=[BlockedEdgeResponse.model_validate(e) for e in blocked_edges],
        delivery_points=[NodeResponse.model_validate(d) for d in delivery_points]
    )


@router.get("/nodes", response_model=List[NodeResponse])
def get_nodes(db: Session = Depends(get_db)):
    """Get all nodes in the grid."""
    nodes = db.query(Node).all()
    return [NodeResponse.model_validate(n) for n in nodes]


@router.get("/nodes/{node_id}", response_model=NodeResponse)
def get_node(node_id: int, db: Session = Depends(get_db)):
    """Get a specific node by ID."""
    node = db.query(Node).filter(Node.id == node_id).first()
    if not node:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Node not found")
    return NodeResponse.model_validate(node)


@router.get("/restaurants", response_model=List[RestaurantResponse])
def get_restaurants(db: Session = Depends(get_db)):
    """Get all restaurants."""
    restaurants = db.query(Restaurant).all()
    return [
        RestaurantResponse(
            id=r.id,
            name=r.name,
            node_id=r.node_id,
            x=r.node.x if r.node else None,
            y=r.node.y if r.node else None
        )
        for r in restaurants
    ]


@router.get("/delivery-points", response_model=List[NodeResponse])
def get_delivery_points(db: Session = Depends(get_db)):
    """Get all valid delivery locations (houses)."""
    delivery_points = db.query(Node).filter(Node.is_delivery_point == True).all()
    return [NodeResponse.model_validate(d) for d in delivery_points]


@router.get("/blocked-edges", response_model=List[BlockedEdgeResponse])
def get_blocked_edges(db: Session = Depends(get_db)):
    """Get all blocked edges (impassable paths)."""
    edges = db.query(BlockedEdge).all()
    return [BlockedEdgeResponse.model_validate(e) for e in edges]
