# =============================================================================
# DATA LOADER
# =============================================================================
# This module loads initial data from CSV files into the database.
#
# Data loaded:
#   - Nodes (79 grid points from sample_data.csv)
#   - Restaurants (4 restaurants: Ramen, Curry, Pizza, Sushi)
#   - Blocked Edges (19 impassable paths from BlockedPaths.csv)
#   - Bots (5 delivery bots)
#
# This runs once on application startup. If data already exists,
# it skips loading to avoid duplicates.
# =============================================================================

import csv
import os
from sqlalchemy.orm import Session
from app.models import Node, Restaurant, Bot, BlockedEdge
from app.models.bot import BotStatus


# Path to data files (relative to the backend directory)
# In Docker, we mount the data folder at /app/data
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")


def load_nodes(db: Session) -> int:
    """
    Load nodes from sample_data.csv into the database.
    
    The CSV has columns: id, x, y, delivery_point, RAMEN, CURRY, PIZZA, SUSHI
    We load id, x, y, and delivery_point. The restaurant columns are used
    separately to identify restaurant locations.
    
    Args:
        db: Database session
        
    Returns:
        int: Number of nodes loaded
    """
    # Check if nodes already exist
    existing_count = db.query(Node).count()
    if existing_count > 0:
        print(f"   ⏭️  Nodes already loaded ({existing_count} nodes)")
        return 0
    
    csv_path = os.path.join(DATA_DIR, "sample_data.csv")
    
    if not os.path.exists(csv_path):
        print(f"   ❌ CSV file not found: {csv_path}")
        return 0
    
    nodes_loaded = 0
    
    # Read CSV file
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        
        for row in reader:
            # Create node from CSV row
            node = Node(
                id=int(row["id"]),
                x=int(row["x"]),
                y=int(row["y"]),
                is_delivery_point=row["delivery_point"].strip().upper() == "TRUE"
            )
            db.add(node)
            nodes_loaded += 1
    
    db.commit()
    print(f"   ✅ Loaded {nodes_loaded} nodes")
    return nodes_loaded


def load_restaurants(db: Session) -> int:
    """
    Load restaurants into the database.
    
    Restaurant locations are identified from sample_data.csv where
    the RAMEN, CURRY, PIZZA, or SUSHI column is TRUE.
    
    Args:
        db: Database session
        
    Returns:
        int: Number of restaurants loaded
    """
    # Check if restaurants already exist
    existing_count = db.query(Restaurant).count()
    if existing_count > 0:
        print(f"   ⏭️  Restaurants already loaded ({existing_count} restaurants)")
        return 0
    
    csv_path = os.path.join(DATA_DIR, "sample_data.csv")
    
    if not os.path.exists(csv_path):
        print(f"   ❌ CSV file not found: {csv_path}")
        return 0
    
    # Restaurant names and their CSV column names
    restaurant_columns = ["RAMEN", "CURRY", "PIZZA", "SUSHI"]
    restaurants_loaded = 0
    
    # Read CSV to find restaurant locations
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        
        for row in reader:
            node_id = int(row["id"])
            
            # Check each restaurant column
            for restaurant_name in restaurant_columns:
                if row[restaurant_name].strip().upper() == "TRUE":
                    # This node has a restaurant
                    restaurant = Restaurant(
                        name=restaurant_name,
                        node_id=node_id
                    )
                    db.add(restaurant)
                    restaurants_loaded += 1
                    print(f"      🍜 {restaurant_name} at node {node_id}")
    
    db.commit()
    print(f"   ✅ Loaded {restaurants_loaded} restaurants")
    return restaurants_loaded


def load_blocked_edges(db: Session) -> int:
    """
    Load blocked edges from BlockedPaths.csv into the database.
    
    The CSV has columns: from_id, to_id
    These represent paths that bots cannot traverse.
    
    Args:
        db: Database session
        
    Returns:
        int: Number of blocked edges loaded
    """
    # Check if blocked edges already exist
    existing_count = db.query(BlockedEdge).count()
    if existing_count > 0:
        print(f"   ⏭️  Blocked edges already loaded ({existing_count} edges)")
        return 0
    
    csv_path = os.path.join(DATA_DIR, "BlockedPaths.csv")
    
    if not os.path.exists(csv_path):
        print(f"   ❌ CSV file not found: {csv_path}")
        return 0
    
    edges_loaded = 0
    
    # Read CSV file
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        
        for row in reader:
            edge = BlockedEdge(
                from_node_id=int(row["from_id"]),
                to_node_id=int(row["to_id"])
            )
            db.add(edge)
            edges_loaded += 1
    
    db.commit()
    print(f"   ✅ Loaded {edges_loaded} blocked edges")
    return edges_loaded


def create_bots(db: Session, num_bots: int = 5) -> int:
    """
    Create delivery bots in the database.
    
    Bots start at a central location. We'll use node 29 (around center)
    as the starting position, or the first available node if not found.
    
    Args:
        db: Database session
        num_bots: Number of bots to create (default 5)
        
    Returns:
        int: Number of bots created
    """
    # Check if bots already exist
    existing_count = db.query(Bot).count()
    if existing_count > 0:
        print(f"   ⏭️  Bots already created ({existing_count} bots)")
        return 0
    
    # Find a starting node for bots (center of grid)
    # Try to find a node near the center
    center_node = db.query(Node).filter(Node.x == 4, Node.y == 4).first()
    
    # If not found, use any node
    if not center_node:
        center_node = db.query(Node).first()
    
    start_node_id = center_node.id if center_node else None
    
    bots_created = 0
    
    for i in range(1, num_bots + 1):
        bot = Bot(
            name=f"Bot-{i}",
            current_node_id=start_node_id,
            status=BotStatus.IDLE,
            max_capacity=3
        )
        db.add(bot)
        bots_created += 1
        print(f"      🤖 Created {bot.name} at node {start_node_id}")
    
    db.commit()
    print(f"   ✅ Created {bots_created} bots")
    return bots_created


def load_initial_data(db: Session) -> dict:
    """
    Load all initial data into the database.
    
    This is the main function called on application startup.
    It loads nodes, restaurants, blocked edges, and creates bots.
    
    Safe to call multiple times - skips loading if data already exists.
    
    Args:
        db: Database session
        
    Returns:
        dict: Summary of what was loaded
    """
    print("\n📦 Loading initial data...")
    print("-" * 40)
    
    # Load in order (nodes first, as others depend on them)
    print("   📍 Loading nodes...")
    nodes = load_nodes(db)
    
    print("   🍽️  Loading restaurants...")
    restaurants = load_restaurants(db)
    
    print("   🚫 Loading blocked edges...")
    blocked = load_blocked_edges(db)
    
    print("   🤖 Creating bots...")
    bots = create_bots(db)
    
    print("-" * 40)
    print("✅ Initial data loading complete!\n")
    
    return {
        "nodes_loaded": nodes,
        "restaurants_loaded": restaurants,
        "blocked_edges_loaded": blocked,
        "bots_created": bots
    }
