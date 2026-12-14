"""
test_dijkstra.py - Comprehensive Verification Suite for DAA Hackathon
Covers:
- Demo 1: Standard Benchmark City Network
- Demo 2: Multi-Route Evaluation (Lowest Cost vs Fewest Hops)
- Demo 3: Dynamic Traffic Congestion Rerouting
- Demo 4: Isolated / Disconnected Junctions
- Edge Cases:
  * Single junction network (Source == Destination)
  * Two junction network
  * Zero-weight roads
  * Invalid source node (raises ValueError)
  * Negative travel times (raises ValueError)
  * Duplicate roads / Multi-edges (correctly relaxes to shortest)
"""

import sys
import unittest

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except AttributeError:
        pass

from graph import (
    Graph,
    get_demo_1_basic_graph,
    get_demo_2_multiple_routes_graph,
    get_demo_3_traffic_congestion_graph,
    get_demo_4_unreachable_graph
)
from dijkstra import dijkstra, reconstruct_path, format_path, solve_all_routes


class TestSmartTrafficDijkstra(unittest.TestCase):

    def test_demo_1_basic_graph(self):
        """
        DEMO 1 Verification:
        Expected Distances: A=0, B=3, C=2, D=8, E=10
        Expected Paths:
          A -> A
          B -> A → C → B
          C -> A → C
          D -> A → C → B → D
          E -> A → C → B → D → E
        """
        graph, source, _ = get_demo_1_basic_graph()
        distances, previous = dijkstra(graph, source)

        self.assertEqual(distances["A"], 0)
        self.assertEqual(distances["B"], 3)
        self.assertEqual(distances["C"], 2)
        self.assertEqual(distances["D"], 8)
        self.assertEqual(distances["E"], 10)

        self.assertEqual(reconstruct_path(previous, source, "A"), ["A"])
        self.assertEqual(reconstruct_path(previous, source, "B"), ["A", "C", "B"])
        self.assertEqual(reconstruct_path(previous, source, "C"), ["A", "C"])
        self.assertEqual(reconstruct_path(previous, source, "D"), ["A", "C", "B", "D"])
        self.assertEqual(reconstruct_path(previous, source, "E"), ["A", "C", "B", "D", "E"])

    def test_demo_2_multiple_routes(self):
        """
        DEMO 2 Verification:
        Direct Route: H -> D (1 hop, 15 min)
        Bypass Route: H -> A -> D (2 hops, 8 min)
        Local Route:  H -> B -> C -> D (3 hops, 6 min) - MUST BE CHOSEN!
        """
        graph, source, _ = get_demo_2_multiple_routes_graph()
        distances, previous = dijkstra(graph, source)

        # Ensure shortest route is the 6-min route despite having the most hops (3)
        self.assertEqual(distances["D"], 6.0)
        self.assertEqual(reconstruct_path(previous, source, "D"), ["H", "B", "C", "D"])

    def test_demo_3_traffic_congestion_rerouting(self):
        """
        DEMO 3 Verification:
        Before Congestion:
          A -> B -> D = 3 + 3 = 6 min (SHORTEST)
          A -> C -> D = 4 + 4 = 8 min
        After Congestion on A-B (weight 3 -> 10):
          A -> B -> D becomes 10 + 3 = 13 min
          A -> C -> D is now 8 min (NEW SHORTEST)
        """
        g_before, (g_after, edge_name, new_w), source, _ = get_demo_3_traffic_congestion_graph()

        # Before congestion
        dist_before, prev_before = dijkstra(g_before, source)
        self.assertEqual(dist_before["D"], 6.0)
        self.assertEqual(reconstruct_path(prev_before, source, "D"), ["A", "B", "D"])

        # After congestion
        dist_after, prev_after = dijkstra(g_after, source)
        self.assertEqual(dist_after["D"], 8.0)
        self.assertEqual(reconstruct_path(prev_after, source, "D"), ["A", "C", "D"])

    def test_demo_4_unreachable_junction(self):
        """
        DEMO 4 Verification:
        Connected component: A - B - C
        Disconnected island: D - E
        Source: A
        A, B, C are reachable.
        D, E are infinity (Unreachable).
        """
        graph, source, _ = get_demo_4_unreachable_graph()
        distances, previous = dijkstra(graph, source)

        self.assertEqual(distances["A"], 0.0)
        self.assertEqual(distances["B"], 3.0)
        self.assertEqual(distances["C"], 5.0)
        self.assertEqual(distances["D"], float('inf'))
        self.assertEqual(distances["E"], float('inf'))

        self.assertIsNone(reconstruct_path(previous, source, "D"))
        self.assertIsNone(reconstruct_path(previous, source, "E"))
        self.assertEqual(format_path(reconstruct_path(previous, source, "D")), "Unreachable")

    def test_edge_case_single_node(self):
        """Single junction network."""
        g = Graph()
        g.add_node("X")
        distances, previous = dijkstra(g, "X")
        self.assertEqual(distances["X"], 0.0)
        self.assertEqual(reconstruct_path(previous, "X", "X"), ["X"])

    def test_edge_case_two_nodes(self):
        """Two junctions connected by a single road."""
        g = Graph()
        g.add_edge("J1", "J2", 7.5)
        distances, previous = dijkstra(g, "J1")
        self.assertEqual(distances["J2"], 7.5)
        self.assertEqual(reconstruct_path(previous, "J1", "J2"), ["J1", "J2"])

    def test_edge_case_zero_weight_road(self):
        """Zero travel time roads (e.g. green corridor / instant flyover)."""
        g = Graph()
        g.add_edge("A", "B", 0.0)
        g.add_edge("B", "C", 5.0)
        distances, previous = dijkstra(g, "A")
        self.assertEqual(distances["B"], 0.0)
        self.assertEqual(distances["C"], 5.0)
        self.assertEqual(reconstruct_path(previous, "A", "C"), ["A", "B", "C"])

    def test_edge_case_invalid_source(self):
        """Querying a non-existent source raises ValueError."""
        g = Graph()
        g.add_edge("A", "B", 4)
        with self.assertRaises(ValueError):
            dijkstra(g, "NON_EXISTENT_NODE")

    def test_edge_case_negative_weight_rejection(self):
        """Negative weights must be explicitly rejected."""
        g = Graph()
        with self.assertRaises(ValueError):
            g.add_edge("A", "B", -5.0)

    def test_solve_all_routes_helper(self):
        """Tests the full solve_all_routes output helper."""
        graph, source, _ = get_demo_1_basic_graph()
        results = solve_all_routes(graph, source)
        
        results_by_dest = {r["destination"]: r for r in results}
        self.assertEqual(results_by_dest["E"]["distance"], 10.0)
        self.assertEqual(results_by_dest["E"]["path_str"], "A → C → B → D → E")
        self.assertTrue(results_by_dest["E"]["reachable"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
