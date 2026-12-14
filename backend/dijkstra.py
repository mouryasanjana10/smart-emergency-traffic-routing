"""
backend/dijkstra.py - Dijkstra's Shortest Path Algorithm & Execution Tracer
Smart Emergency Traffic Routing — DAA / DSA Hackathon

Algorithm Pipeline:
1. Initialize distances: Source = 0, all other locations = Infinity
2. Min-Priority Queue (Binary Min-Heap via heapq) stores (travel_time, node_id)
3. Greedy Extraction: Pop location with minimum known travel time in O(log V)
4. Outdated entry skipping (lazy deletion in O(1))
5. Edge Relaxation: If distance[u] + w < distance[v]:
     distance[v] = distance[u] + w
     previous[v] = u
     push (distance[v], v) to Min-Heap
6. Path Reconstruction in O(V) by backtracking predecessor pointers
"""

import heapq
from typing import Dict, List, Tuple, Optional, Any
from backend.graph import Graph


def dijkstra(graph: Graph, source: str) -> Tuple[Dict[str, float], Dict[str, Optional[str]]]:
    """
    Computes shortest travel times from source junction to all other junctions.
    Time Complexity: O((V + E) log V)
    Space Complexity: O(V + E)
    """
    all_nodes = graph.get_nodes()
    
    if source not in graph.adj_list:
        raise ValueError(f"Source location '{source}' not found in the city network.")

    # 1. Initialize distance map
    distances: Dict[str, float] = {node: float('inf') for node in all_nodes}
    distances[source] = 0.0

    # 2. Predecessor map for path reconstruction
    previous: Dict[str, Optional[str]] = {node: None for node in all_nodes}

    # 3. Min-Heap storing (travel_time, node_id)
    min_heap: List[Tuple[float, str]] = []
    heapq.heappush(min_heap, (0.0, source))

    # 4. Main Greedy Loop
    while min_heap:
        current_distance, current_node = heapq.heappop(min_heap)

        # Optimization: Skip stale/outdated heap entries in O(1)
        if current_distance > distances[current_node]:
            continue

        # 5. Edge Relaxation
        for neighbor, edge_weight in graph.get_neighbors(current_node):
            if edge_weight < 0:
                raise ValueError(
                    f"Negative travel time ({edge_weight} min) between '{current_node}' and '{neighbor}'. "
                    "Dijkstra requires non-negative edge weights."
                )

            tentative_distance = current_distance + edge_weight

            if tentative_distance < distances[neighbor]:
                distances[neighbor] = tentative_distance
                previous[neighbor] = current_node
                heapq.heappush(min_heap, (tentative_distance, neighbor))

    return distances, previous


def dijkstra_step_trace(graph: Graph, source: str) -> Dict[str, Any]:
    """
    Executes Dijkstra while recording every step for the Emergency Route Planning web application.
    """
    all_nodes = sorted(graph.get_nodes())
    if source not in graph.adj_list:
        raise ValueError(f"Source location '{source}' not found.")

    distances: Dict[str, float] = {node: float('inf') for node in all_nodes}
    distances[source] = 0.0
    previous: Dict[str, Optional[str]] = {node: None for node in all_nodes}
    
    min_heap: List[Tuple[float, str]] = []
    heapq.heappush(min_heap, (0.0, source))

    visited_nodes = []
    steps = []
    step_count = 0

    source_name = graph.get_node_name(source)

    # Initial Step 0 State
    steps.append({
        "step": 0,
        "type": "INITIALIZATION",
        "current_node": source,
        "current_name": source_name,
        "current_distance": 0.0,
        "heap": [{"dist": d, "node": n, "name": graph.get_node_name(n)} for d, n in sorted(min_heap)],
        "relaxed_edges": [],
        "processed_nodes": list(visited_nodes),
        "distances": {k: (v if v != float('inf') else "∞") for k, v in distances.items()},
        "previous": dict(previous),
        "description": f"Ambulance stationed at {source_name}. Initial travel time = 0 min; all other locations initialized to ∞."
    })

    while min_heap:
        current_distance, current_node = heapq.heappop(min_heap)
        node_name = graph.get_node_name(current_node)

        # Check for stale entries
        if current_distance > distances[current_node]:
            steps.append({
                "step": len(steps),
                "type": "SKIP_STALE",
                "current_node": current_node,
                "current_name": node_name,
                "current_distance": current_distance,
                "heap": [{"dist": d, "node": n, "name": graph.get_node_name(n)} for d, n in sorted(min_heap)],
                "relaxed_edges": [],
                "processed_nodes": list(visited_nodes),
                "distances": {k: (v if v != float('inf') else "∞") for k, v in distances.items()},
                "previous": dict(previous),
                "description": f"Popped stale entry ({current_distance} min, {node_name}). Skipped in O(1)."
            })
            continue

        step_count += 1
        if current_node not in visited_nodes:
            visited_nodes.append(current_node)

        relaxed_this_step = []

        for neighbor, edge_weight in graph.get_neighbors(current_node):
            if edge_weight < 0:
                raise ValueError("Negative travel time not allowed.")

            tentative_distance = current_distance + edge_weight
            is_relaxed = tentative_distance < distances[neighbor]

            if is_relaxed:
                old_dist = distances[neighbor]
                distances[neighbor] = tentative_distance
                previous[neighbor] = current_node
                heapq.heappush(min_heap, (tentative_distance, neighbor))

                relaxed_this_step.append({
                    "from": current_node,
                    "to": neighbor,
                    "from_name": node_name,
                    "to_name": graph.get_node_name(neighbor),
                    "weight": edge_weight,
                    "old_distance": old_dist if old_dist != float('inf') else "∞",
                    "new_distance": tentative_distance
                })

        relaxed_names = [f"{r['to_name']}" for r in relaxed_this_step]
        relaxed_str = ", ".join(relaxed_names) if relaxed_names else "None"

        steps.append({
            "step": len(steps),
            "step_number": step_count,
            "type": "RELAX_STEP",
            "current_node": current_node,
            "current_name": node_name,
            "current_distance": current_distance,
            "heap": [{"dist": d, "node": n, "name": graph.get_node_name(n)} for d, n in sorted(min_heap)],
            "relaxed_edges": relaxed_this_step,
            "relaxed_locations": relaxed_names,
            "processed_nodes": list(visited_nodes),
            "distances": {k: (v if v != float('inf') else "∞") for k, v in distances.items()},
            "previous": dict(previous),
            "description": f"Evaluated roads from {node_name}. Relaxed travel times to: {relaxed_str}."
        })

    # Final results table
    final_routes = []
    for dest in all_nodes:
        dist = distances[dest]
        dest_name = graph.get_node_name(dest)
        if dist == float('inf'):
            final_routes.append({
                "destination": dest,
                "dest_name": dest_name,
                "distance": "∞",
                "path": None,
                "path_names": None,
                "path_str": "UNREACHABLE",
                "reachable": False
            })
        else:
            path = reconstruct_path(previous, source, dest)
            path_names = [graph.get_node_name(nid) for nid in path] if path else []
            final_routes.append({
                "destination": dest,
                "dest_name": dest_name,
                "distance": int(dist) if dist.is_integer() else round(dist, 1),
                "path": path,
                "path_names": path_names,
                "path_str": " → ".join(path_names) if path_names else dest_name,
                "reachable": True
            })

    return {
        "source": source,
        "source_name": source_name,
        "total_steps": len(steps),
        "steps": steps,
        "final_routes": final_routes,
        "nodes": all_nodes,
        "complexity": {
            "time": "O((V + E) log V)",
            "space": "O(V + E)",
            "data_structures": [
                "Adjacency List: O(V + E)",
                "Min-Heap (Priority Queue): O(V + E)",
                "Distance Map: O(V)",
                "Parent Map: O(V)"
            ]
        }
    }


def reconstruct_path(previous: Dict[str, Optional[str]], source: str, destination: str) -> Optional[List[str]]:
    """Reconstructs the shortest path from source to destination in O(V)."""
    if source == destination:
        return [source]
    if previous.get(destination) is None:
        return None

    path: List[str] = []
    curr: Optional[str] = destination

    while curr is not None:
        path.append(curr)
        if curr == source:
            break
        curr = previous.get(curr)

    if path[-1] != source:
        return None

    path.reverse()
    return path


def format_path(path: Optional[List[str]], names: Optional[Dict[str, str]] = None) -> str:
    """Formats a path list into a human-readable arrow-separated string."""
    if path is None:
        return "UNREACHABLE"
    if names:
        return " → ".join(names.get(n, n) for n in path)
    return " → ".join(path)



def solve_all_routes(graph: Graph, source: str) -> List[Dict[str, Any]]:
    """Batch solver returning all shortest routes."""
    distances, previous = dijkstra(graph, source)
    results = []

    for dest in sorted(graph.get_nodes()):
        dist = distances[dest]
        dest_name = graph.get_node_name(dest)
        if dist == float('inf'):
            results.append({
                "destination": dest,
                "dest_name": dest_name,
                "distance": float('inf'),
                "path": None,
                "path_names": None,
                "path_str": "UNREACHABLE",
                "reachable": False
            })
        else:
            path = reconstruct_path(previous, source, dest)
            path_names = [graph.get_node_name(nid) for nid in path] if path else []
            results.append({
                "destination": dest,
                "dest_name": dest_name,
                "distance": dist,
                "path": path,
                "path_names": path_names,
                "path_str": " → ".join(path_names) if path_names else dest_name,
                "reachable": True
            })

    return results
