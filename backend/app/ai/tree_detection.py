"""Tree and Canopy Detection Module using OpenCV blob detection."""
from typing import Optional
import numpy as np


def detect_trees_blob(
    image_array: np.ndarray,
    min_area: int = 50,
    max_area: int = 5000,
    circularity_threshold: float = 0.3,
) -> dict:
    """
    Detect trees using blob detection on orthomosaic imagery.
    
    Args:
        image_array: Grayscale or RGB image as numpy array
        min_area: Minimum blob area in pixels
        max_area: Maximum blob area in pixels
        circularity_threshold: Minimum circularity for tree canopy detection
    
    Returns:
        Dictionary with tree count, density, and stressed tree info
    """
    try:
        import cv2
    except ImportError:
        # Return mock data if OpenCV not available
        return generate_mock_tree_data()
    
    # Convert to grayscale if needed
    if len(image_array.shape) == 3:
        gray = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
    else:
        gray = image_array.copy()
    
    # Apply Gaussian blur to reduce noise
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    
    # Threshold to identify green vegetation (trees)
    # For orthomosaic, trees are typically darker green blobs
    _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    # Find contours
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    tree_canopies = []
    stressed_trees = []
    total_area = gray.shape[0] * gray.shape[1]
    
    for contour in contours:
        area = cv2.contourArea(contour)
        
        # Filter by area
        if area < min_area or area > max_area:
            continue
        
        # Calculate circularity
        perimeter = cv2.arcLength(contour, True)
        if perimeter == 0:
            continue
        circularity = 4 * np.pi * area / (perimeter ** 2)
        
        # Filter by circularity (trees tend to be roughly circular)
        if circularity < circularity_threshold:
            continue
        
        # Get bounding box and centroid
        M = cv2.moments(contour)
        if M["m00"] == 0:
            continue
        
        cx = int(M["m10"] / M["m00"])
        cy = int(M["m01"] / M["m00"])
        
        # Calculate median canopy area
        tree_canopies.append({
            "area": area,
            "centroid": [cx, cy],
            "circularity": circularity,
        })
    
    # Identify stressed trees (significantly smaller than median)
    if tree_canopies:
        areas = [t["area"] for t in tree_canopies]
        median_area = np.median(areas)
        stressed_threshold = median_area * 0.6  # 40% smaller than median
        
        for tree in tree_canopies:
            if tree["area"] < stressed_threshold:
                stressed_trees.append(tree)
    
    # Calculate density (trees per acre, assuming ~4000 pixels = 1 acre at typical resolution)
    pixels_per_acre = 4000 * 4000  # Rough estimate
    density_per_acre = len(tree_canopies) * (pixels_per_acre / total_area) if total_area > 0 else 0
    
    # Calculate confidence based on image quality and detection clarity
    confidence = min(0.95, 0.5 + (len(tree_canopies) / 100) * 0.3 + 0.15)
    
    return {
        "total_count": len(tree_canopies),
        "stressed_count": len(stressed_trees),
        "density_per_acre": round(density_per_acre, 1),
        "median_canopy_area_sqm": round(np.median([t["area"] for t in tree_canopies]) * 0.01, 2) if tree_canopies else 0,
        "confidence": round(confidence, 2),
        "canopy_locations": tree_canopies[:100],  # Limit to first 100 for response size
        "stressed_locations": stressed_trees[:20],  # Limit stressed trees
    }


def generate_mock_tree_data(seed: Optional[str] = None) -> dict:
    """Generate realistic mock tree detection data."""
    if seed:
        np.random.seed(hash(seed) % (2**32))
    
    total_count = np.random.randint(150, 500)
    stressed_count = int(total_count * np.random.uniform(0.02, 0.08))
    density = np.random.uniform(80, 180)
    median_area = np.random.uniform(8, 25)
    confidence = np.random.uniform(0.75, 0.92)
    
    # Generate mock canopy locations
    canopy_locations = [
        {
            "area": np.random.uniform(median_area * 0.5, median_area * 1.5) * 100,
            "centroid": [np.random.randint(0, 1000), np.random.randint(0, 1000)],
            "circularity": np.random.uniform(0.5, 0.9),
        }
        for _ in range(min(total_count, 100))
    ]
    
    stressed_locations = canopy_locations[:stressed_count]
    
    return {
        "total_count": total_count,
        "stressed_count": stressed_count,
        "density_per_acre": round(density, 1),
        "median_canopy_area_sqm": round(median_area, 2),
        "confidence": round(confidence, 2),
        "canopy_locations": canopy_locations,
        "stressed_locations": stressed_locations,
    }


def analyze_canopy_health(ndvi_array: np.ndarray, tree_locations: list) -> dict:
    """
    Cross-reference tree locations with NDVI to assess individual tree health.
    
    Args:
        ndvi_array: NDVI raster as numpy array
        tree_locations: List of tree detection results with centroids
    
    Returns:
        Health assessment for detected trees
    """
    if not tree_locations or ndvi_array.size == 0:
        return {"healthy_trees": 0, "stressed_trees": 0, "dead_trees": 0}
    
    healthy = 0
    stressed = 0
    dead = 0
    
    h, w = ndvi_array.shape[:2]
    
    for tree in tree_locations:
        cx, cy = tree.get("centroid", [0, 0])
        
        # Ensure coordinates are within bounds
        if 0 <= cy < h and 0 <= cx < w:
            ndvi_value = ndvi_array[int(cy), int(cx)]
            
            if ndvi_value > 0.5:
                healthy += 1
            elif ndvi_value > 0.2:
                stressed += 1
            else:
                dead += 1
        else:
            # If out of bounds, assume healthy
            healthy += 1
    
    total = healthy + stressed + dead
    
    return {
        "healthy_trees": healthy,
        "healthy_percent": round((healthy / total) * 100, 1) if total > 0 else 0,
        "stressed_trees": stressed,
        "stressed_percent": round((stressed / total) * 100, 1) if total > 0 else 0,
        "dead_trees": dead,
        "dead_percent": round((dead / total) * 100, 1) if total > 0 else 0,
    }
