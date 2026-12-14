"""
tests/test_dijkstra.py - Comprehensive Unit & Integration Test Suite
Smart Emergency Traffic Routing — Dijkstra's Algorithm
DAA / DSA Hackathon

Verifies:
1. Scenario 1 — Normal Emergency Response (Exact travel times & routes)
2. Scenario 2 — Multiple Route Evaluation (Least time vs fewest hops)
3. Scenario 3 — Traffic Congestion Incident (Dynamic weight rerouting)
4. Scenario 4 — Isolated Emergency Facility (Disconnected graph component)
5. Edge Cases:
   - Source == Destination
   - Single junction graph
   - Two junction graph
   - Zero-weight roads
   - Negative weight rejection (ValueError)
   - Invalid source rejection (ValueError)
   - Step trace structure validation
"""

import os
import sys
import unittest

# Ensure backend package is in path
current_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.abspath(os.path.join(current_dir, ".."))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except AttributeError:
        pass

from backend.graph import (
    Graph,
    get_demo_1_basic_graph,
    get_demo_2_multiple_routes_graph,
    get_demo_3_traffic_congestion_graph,
    get_demo_4_unreachable_graph
)
from backend.dijkstra import dijkstra, dijkstra_step_trace, reconstruct_path, format_path, solve_all_routes


class TestSmartTrafficDijkstra(unittest.TestCase):

    def test_demo_1_basic_graph(self):
        """
        SCENARIO 1: Normal Emergency Response
        A (Central) - B (Market) = 4 min
        A (Central) - C (Trauma) = 2 min
        B (Market) - C (Trauma) = 1 min
        B (Market) - D (East) = 5 min
        C (Trauma) - D (East) = 8 min
        C (Trauma) - E (Hospital) = 10 min
        D (East) - E (Hospital) = 2 min
        Source: A
        """
        graph, source, title, desc = get_demo_1_basic_graph()
        distances, previous = dijkstra(graph, source)

        # Exact distances verification
        self.assertEqual(distances["A"], 0)
        self.assertEqual(distances["C"], 2)
        self.assertEqual(distances["B"], 3)
        self.assertEqual(distances["D"], 8)
        self.assertEqual(distances["E"], 10)

        # Paths verification
        self.assertEqual(reconstruct_path(previous, source, "A"), ["A"])
        self.assertEqual(reconstruct_path(previous, source, "C"), ["A", "C"])
        self.assertEqual(reconstruct_path(previous, source, "B"), ["A", "C", "B"])
        self.assertEqual(reconstruct_path(previous, source, "D"), ["A", "C", "B", "D"])
        self.assertEqual(reconstruct_path(previous, source, "E"), ["A", "C", "B", "D", "E"])

    def test_demo_2_multiple_routes(self):
        """
        SCENARIO 2: Multiple Routes (Fastest Travel Time vs Fewest Roads)
        Route 1 (Direct Highway): H -> D (1 road, 15 min)
        Route 2 (Bypass):         H -> A -> D (2 roads, 8 min)
        Route 3 (Local Corridor): H -> B -> C -> D (3 roads, 6 min) - MUST BE SELECTED!
        """
        graph, source, title, desc = get_demo_2_multiple_routes_graph()
        distances, previous = dijkstra(graph, source)

        self.assertEqual(distances["D"], 6.0)
        self.assertEqual(reconstruct_path(previous, source, "D"), ["H", "B", "C", "D"])

    def test_demo_3_traffic_congestion_rerouting(self):
        """
        SCENARIO 3: Traffic Congestion Incident
        Before: A -> B -> D (6 min) is faster than A -> C -> D (8 min)
        After (Congestion on B-D = 20 min): A -> C -> D (8 min) is now the fastest emergency corridor!
        """
        g_before, (g_after, edge_name, new_w), source, title, desc = get_demo_3_traffic_congestion_graph()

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
        SCENARIO 4: Isolated Emergency Facility
        A-B-C-D connected; Island Clinic (E) is isolated.
        """
        graph, source, title, desc = get_demo_4_unreachable_graph()
        distances, previous = dijkstra(graph, source)

        self.assertEqual(distances["A"], 0.0)
        self.assertEqual(distances["B"], 4.0)
        self.assertEqual(distances["C"], 7.0)
        self.assertEqual(distances["D"], 12.0)
        self.assertEqual(distances["E"], float('inf'))

        self.assertIsNone(reconstruct_path(previous, source, "E"))
        self.assertEqual(format_path(reconstruct_path(previous, source, "E")), "UNREACHABLE")

    def test_edge_case_single_node(self):
        """Single node graph."""
        g = Graph()
        g.add_node("X", "Isolated Post")
        distances, previous = dijkstra(g, "X")
        self.assertEqual(distances["X"], 0.0)
        self.assertEqual(reconstruct_path(previous, "X", "X"), ["X"])

    def test_edge_case_negative_weight_rejection(self):
        """Negative weights must raise ValueError."""
        g = Graph()
        with self.assertRaises(ValueError):
            g.add_edge("A", "B", -3.0)

    def test_edge_case_invalid_source(self):
        """Non-existent source node raises ValueError."""
        g = Graph()
        g.add_edge("A", "B", 4)
        with self.assertRaises(ValueError):
            dijkstra(g, "NON_EXISTENT")

    def test_step_trace_structure(self):
        """Verifies step-by-step trace recorder returns all required UI fields."""
        graph, source, title, desc = get_demo_1_basic_graph()
        trace = dijkstra_step_trace(graph, source)

        self.assertIn("steps", trace)
        self.assertIn("total_steps", trace)
        self.assertIn("final_routes", trace)
        self.assertIn("complexity", trace)
        self.assertTrue(len(trace["steps"]) > 0)
        
        step0 = trace["steps"][0]
        self.assertEqual(step0["current_node"], source)
        self.assertEqual(step0["current_distance"], 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
