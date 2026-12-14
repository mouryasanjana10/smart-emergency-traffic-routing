"""
graph.py - Realistic City Road Network & Data Model for Smart Traffic Signal Management
Smart Emergency Traffic Routing — Dijkstra's Algorithm
DAA / DSA Hackathon
"""

from typing import Dict, List, Tuple, Optional, Any


class NodeInfo:
    """Represents a city location vertex with human-readable name and coordinates."""
    def __init__(self, node_id: str, name: str, node_type: str = "junction", icon: str = "🚦", x: int = 0, y: int = 0):
        self.id = node_id
        self.name = name
        self.type = node_type  # junction, hospital, trauma, fire_station, emergency
        self.icon = icon
        self.x = x
        self.y = y

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "icon": self.icon,
            "x": self.x,
            "y": self.y
        }


class Graph:
    """
    Weighted Adjacency List graph representing a city road network.
    Guarantees strict separation between algorithm IDs (A, B, C...) and UI location names.
    """

    def __init__(self) -> None:
        self.adj_list: Dict[str, List[Tuple[str, float]]] = {}
        self.nodes_info: Dict[str, NodeInfo] = {}

    def add_node(self, node_id: str, name: Optional[str] = None, node_type: str = "junction", icon: str = "🚦", x: int = 0, y: int = 0) -> None:
        node_id = str(node_id).strip()
        if not node_id:
            raise ValueError("Junction ID cannot be empty.")
        if node_id not in self.adj_list:
            self.adj_list[node_id] = []
        
        display_name = name if name and str(name).strip() else f"Junction {node_id}"
        if node_id not in self.nodes_info:
            self.nodes_info[node_id] = NodeInfo(node_id, display_name, node_type, icon, x, y)
        else:
            if name and str(name).strip():
                self.nodes_info[node_id].name = display_name
            if node_type:
                self.nodes_info[node_id].type = node_type
            if icon:
                self.nodes_info[node_id].icon = icon
            if x != 0 or y != 0:
                self.nodes_info[node_id].x = x
                self.nodes_info[node_id].y = y

    def add_edge(self, u: str, v: str, weight: float, bidirectional: bool = True) -> None:
        u = str(u).strip()
        v = str(v).strip()
        if not u or not v:
            raise ValueError("Junction IDs cannot be empty.")
        if weight < 0:
            raise ValueError(f"Invalid travel time ({weight} min). Dijkstra requires non-negative weights.")

        self.add_node(u)
        self.add_node(v)

        self._insert_or_update(u, v, float(weight))
        if bidirectional:
            self._insert_or_update(v, u, float(weight))

    def _insert_or_update(self, u: str, v: str, weight: float) -> None:
        for i, (nbr, _) in enumerate(self.adj_list[u]):
            if nbr == v:
                self.adj_list[u][i] = (v, weight)
                return
        self.adj_list[u].append((v, weight))

    def update_edge_weight(self, u: str, v: str, new_weight: float, bidirectional: bool = True) -> bool:
        if new_weight < 0:
            raise ValueError("Travel time cannot be negative.")

        u = str(u).strip()
        v = str(v).strip()
        updated = False

        if u in self.adj_list:
            for i, (nbr, _) in enumerate(self.adj_list[u]):
                if nbr == v:
                    self.adj_list[u][i] = (v, float(new_weight))
                    updated = True
                    break

        if bidirectional and v in self.adj_list:
            for i, (nbr, _) in enumerate(self.adj_list[v]):
                if nbr == u:
                    self.adj_list[v][i] = (u, float(new_weight))
                    break

        return updated

    def remove_edge(self, u: str, v: str, bidirectional: bool = True) -> bool:
        """Removes a road (e.g. Road Closure feature) from the network."""
        u = str(u).strip()
        v = str(v).strip()
        removed = False

        if u in self.adj_list:
            orig_len = len(self.adj_list[u])
            self.adj_list[u] = [(nbr, w) for nbr, w in self.adj_list[u] if nbr != v]
            if len(self.adj_list[u]) < orig_len:
                removed = True

        if bidirectional and v in self.adj_list:
            self.adj_list[v] = [(nbr, w) for nbr, w in self.adj_list[v] if nbr != u]

        return removed

    def get_nodes(self) -> List[str]:
        return list(self.adj_list.keys())

    def get_neighbors(self, node: str) -> List[Tuple[str, float]]:
        return self.adj_list.get(node, [])

    def get_node_name(self, node_id: str) -> str:
        if node_id in self.nodes_info and self.nodes_info[node_id].name:
            return self.nodes_info[node_id].name
        return f"Junction {node_id}"

    def to_dict(self) -> Dict[str, Any]:
        edges = []
        seen = set()
        for u in self.adj_list:
            for v, w in self.adj_list[u]:
                edge_id = tuple(sorted([u, v]))
                if edge_id not in seen:
                    seen.add(edge_id)
                    edges.append({
                        "u": u,
                        "v": v,
                        "u_name": self.get_node_name(u),
                        "v_name": self.get_node_name(v),
                        "weight": w
                    })

        # Ensure all nodes in adj_list have metadata
        for nid in self.adj_list:
            if nid not in self.nodes_info:
                self.nodes_info[nid] = NodeInfo(nid, f"Junction {nid}", "junction", "🚦", 0, 0)

        return {
            "nodes": [self.nodes_info[nid].to_dict() for nid in sorted(self.nodes_info.keys())],
            "edges": edges,
            "adj_list": {
                u: [{"neighbor": v, "neighbor_name": self.get_node_name(v), "weight": w} for v, w in nbrs]
                for u, nbrs in self.adj_list.items()
            }
        }

    def display_graph(self) -> str:
        lines = []
        for node in sorted(self.adj_list.keys()):
            name = self.get_node_name(node)
            edges = [f"→ {self.get_node_name(nbr)} ({w:.1f} min)" for nbr, w in self.adj_list[node]]
            if edges:
                lines.append(f"  [{node}] {name}: " + ", ".join(edges))
            else:
                lines.append(f"  [{node}] {name}: (No outgoing roads)")
        return "\n".join(lines)


# =====================================================================
# 4 REAL-WORLD EMERGENCY SCENARIOS WITH EXPLICIT NAMES & COORDINATES
# =====================================================================

def get_demo_1_basic_graph() -> Tuple[Graph, str, str, str]:
    """
    SCENARIO 1 — Normal Emergency Response
    Ambulance at Central Junction (A) -> City Hospital (E)
    """
    g = Graph()
    g.add_node("A", "Central Junction", "junction", "🚦", 140, 260)
    g.add_node("B", "Market Junction", "junction", "🚦", 340, 120)
    g.add_node("C", "Trauma Center", "hospital", "🏥", 340, 400)
    g.add_node("D", "East Junction", "junction", "🚦", 600, 130)
    g.add_node("E", "City Hospital", "hospital", "🏥", 740, 290)

    g.add_edge("A", "B", 4)
    g.add_edge("A", "C", 2)
    g.add_edge("B", "C", 1)
    g.add_edge("B", "D", 5)
    g.add_edge("C", "D", 8)
    g.add_edge("C", "E", 10)
    g.add_edge("D", "E", 2)

    title = "Normal Emergency"
    desc = "Ambulance-01 is dispatched from Central Junction to City Hospital. Dijkstra calculates the fastest path: Central Junction → Trauma Center → Market Junction → East Junction → City Hospital (10 min)."
    return g, "A", title, desc


def get_demo_2_multiple_routes_graph() -> Tuple[Graph, str, str, str]:
    """
    SCENARIO 2 — Multiple Routes (Least Time vs Fewest Roads)
    Ambulance at Central Hospital (H) -> Crash Site (D)
    """
    g = Graph()
    g.add_node("H", "Central Hospital", "hospital", "🏥", 140, 260)
    g.add_node("A", "Highway Junction", "junction", "🚦", 440, 110)
    g.add_node("B", "Market Junction", "junction", "🚦", 300, 400)
    g.add_node("C", "East Junction", "junction", "🚦", 580, 400)
    g.add_node("D", "Crash Site", "emergency", "🚨", 740, 260)

    # Route 1: Direct Highway (1 road, 15 min)
    g.add_edge("H", "D", 15)
    # Route 2: Bypass (2 roads, 8 min)
    g.add_edge("H", "A", 4)
    g.add_edge("A", "D", 4)
    # Route 3: Local Corridor (3 roads, 6 min)
    g.add_edge("H", "B", 2)
    g.add_edge("B", "C", 2)
    g.add_edge("C", "D", 2)

    title = "Multiple Routes"
    desc = "Several roads connect to the Crash Site. Direct Highway takes 15 min. Dijkstra chooses the 3-road Local Corridor (Central Hospital → Market Junction → East Junction → Crash Site) at 6 min because it minimizes travel time, not hop count."
    return g, "H", title, desc


def get_demo_3_traffic_congestion_graph() -> Tuple[Graph, Tuple[Graph, str, float], str, str, str]:
    """
    SCENARIO 3 — Traffic Congestion Incident
    """
    g_before = Graph()
    g_before.add_node("A", "Central Junction", "junction", "🚦", 140, 260)
    g_before.add_node("B", "Market Junction", "junction", "🚦", 440, 120)
    g_before.add_node("C", "Trauma Center", "hospital", "🏥", 440, 400)
    g_before.add_node("D", "City Hospital", "hospital", "🏥", 740, 260)

    g_before.add_edge("A", "B", 3)
    g_before.add_edge("B", "D", 3)
    g_before.add_edge("A", "C", 4)
    g_before.add_edge("C", "D", 4)

    g_after = Graph()
    g_after.add_node("A", "Central Junction", "junction", "🚦", 140, 260)
    g_after.add_node("B", "Market Junction", "junction", "🚦", 440, 120)
    g_after.add_node("C", "Trauma Center", "hospital", "🏥", 440, 400)
    g_after.add_node("D", "City Hospital", "hospital", "🏥", 740, 260)

    g_after.add_edge("A", "B", 3)
    g_after.add_edge("B", "D", 20)  # Severe Congestion on Market -> Hospital
    g_after.add_edge("A", "C", 4)
    g_after.add_edge("C", "D", 4)

    title = "Traffic Congestion"
    desc = "Traffic bottleneck on Market Junction ↔ City Hospital spikes travel time (3 min → 20 min). Dijkstra dynamically recalculates and reroutes the ambulance via Trauma Center (8 min), saving 15 minutes."
    return g_before, (g_after, "B-D", 20.0), "A", title, desc


def get_demo_4_unreachable_graph() -> Tuple[Graph, str, str, str]:
    """
    SCENARIO 4 — Isolated Facility (Bridge Failure / Disaster)
    """
    g = Graph()
    g.add_node("A", "Central Junction", "junction", "🚦", 140, 260)
    g.add_node("B", "Market Junction", "junction", "🚦", 320, 130)
    g.add_node("C", "East Junction", "junction", "🚦", 500, 130)
    g.add_node("D", "City Hospital", "hospital", "🏥", 680, 260)
    g.add_node("E", "Island Clinic", "hospital", "🏥", 680, 410)  # Isolated!

    g.add_edge("A", "B", 4)
    g.add_edge("B", "C", 3)
    g.add_edge("C", "D", 5)

    title = "Isolated Facility"
    desc = "Bridge collapse isolates Island Clinic (E). Dijkstra routes to accessible hospitals while safely flagging Island Clinic as UNREACHABLE without crashing."
    return g, "A", title, desc
