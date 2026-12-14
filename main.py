"""
main.py - Smart Emergency Traffic Routing (Launcher & Real-World CLI)
DAA / DSA Hackathon Working Prototype
"""

import os
import sys
import io

# Ensure UTF-8 output encoding for Windows consoles
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except AttributeError:
        pass

# Ensure backend package is in path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from backend.graph import (
    Graph,
    get_demo_1_basic_graph,
    get_demo_2_multiple_routes_graph,
    get_demo_3_traffic_congestion_graph,
    get_demo_4_unreachable_graph
)
from backend.dijkstra import dijkstra, reconstruct_path, format_path, solve_all_routes
from backend.server import run_server


def print_banner() -> None:
    """Prints the application header banner."""
    print("=" * 70)
    print("   🚑 SMART EMERGENCY TRAFFIC ROUTING CONTROL SYSTEM 🚑")
    print("   Emergency Vehicle Dispatch Optimization via Dijkstra's Algorithm")
    print("=" * 70)


def display_results_table(graph: Graph, source: str, title_extra: str = "") -> None:
    """Renders formatted output table matching hackathon specification."""
    results = solve_all_routes(graph, source)
    src_name = graph.get_node_name(source)

    print("\n" + "-" * 70)
    print("EMERGENCY ROUTE ANALYZER" + (f" ({title_extra})" if title_extra else ""))
    print("-" * 70)
    print(f"Ambulance Origin: {src_name} (Node {source})\n")

    print(f"{'Destination (Vertex)':<28} | {'Min Time':<10} | {'Shortest Emergency Route'}")
    print("-" * 70)

    for r in results:
        dest_display = f"{r['dest_name']} ({r['destination']})"
        if r["reachable"]:
            time_str = f"{int(r['distance'])} min" if r["distance"].is_integer() else f"{r['distance']:.1f} min"
            route_str = r["path_str"]
        else:
            time_str = "∞ (Unreach.)"
            route_str = "UNREACHABLE"

        print(f"{dest_display:<28} | {time_str:<10} | {route_str}")

    print("-" * 70)
    print("\nALGORITHM & COMPLEXITY SPECIFICATIONS:")
    print("Algorithm:         Dijkstra's Shortest Path Algorithm")
    print("Graph:             Weighted Adjacency List (Sparse Network)")
    print("Priority Queue:    Binary Min-Heap (heapq)")
    print("Time Complexity:   O((V + E) log V)")
    print("Space Complexity:  O(V + E)")
    print("-" * 70 + "\n")


def run_demo_1() -> None:
    graph, source, title, desc = get_demo_1_basic_graph()
    print("\n" + "=" * 70)
    print(f"SCENARIO 1: {title}")
    print("=" * 70)
    print(f"Briefing: {desc}\n")
    print("City Road Network:")
    print(graph.display_graph())
    display_results_table(graph, source, "Scenario 1 - Normal Response")


def run_demo_2() -> None:
    graph, source, title, desc = get_demo_2_multiple_routes_graph()
    print("\n" + "=" * 70)
    print(f"SCENARIO 2: {title}")
    print("=" * 70)
    print(f"Briefing:\n{desc}\n")
    print("City Road Network:")
    print(graph.display_graph())
    display_results_table(graph, source, "Scenario 2 - Multi-Route Evaluation")


def run_demo_3() -> None:
    g_before, (g_after, edge_name, new_w), source, title, desc = get_demo_3_traffic_congestion_graph()
    print("\n" + "=" * 70)
    print(f"SCENARIO 3: {title}")
    print("=" * 70)
    print(f"Briefing:\n{desc}\n")

    print("[PHASE 1] NORMAL TRAFFIC FLOW:")
    print(g_before.display_graph())
    display_results_table(g_before, source, "Phase 1 - Free Flow")

    print("\n" + "!" * 70)
    print(f"⚠️  TRAFFIC INCIDENT DETECTED: Road [{edge_name}] Travel time increased to {new_w:.1f} min!")
    print("!" * 70 + "\n")

    print("[PHASE 2] CONGESTED TRAFFIC (RECALCULATED EMERGENCY ROUTES):")
    print(g_after.display_graph())
    display_results_table(g_after, source, "Phase 2 - Congestion Recalculation")


def run_demo_4() -> None:
    graph, source, title, desc = get_demo_4_unreachable_graph()
    print("\n" + "=" * 70)
    print(f"SCENARIO 4: {title}")
    print("=" * 70)
    print(f"Briefing:\n{desc}\n")
    print("City Road Network:")
    print(graph.display_graph())
    display_results_table(graph, source, "Scenario 4 - Isolated Disaster Facility")


def run_cli_menu() -> None:
    """Interactive CLI menu driver."""
    print_banner()

    while True:
        print("\n" + "=" * 50)
        print("           EMERGENCY ROUTING MENU")
        print("=" * 50)
        print("1. Launch Web UI (Control Center Visualizer)")
        print("2. Run Scenario 1 — Normal Emergency Response")
        print("3. Run Scenario 2 — Multiple Route Evaluation")
        print("4. Run Scenario 3 — Traffic Congestion Incident")
        print("5. Run Scenario 4 — Isolated Emergency Facility")
        print("6. Run ALL 4 Scenarios Sequentially")
        print("7. Run Automated Unit Test Suite")
        print("8. Exit")
        print("=" * 50)

        choice = input("Enter your choice (1-8): ").strip()

        if choice == "1":
            print("\nStarting Emergency Traffic Control Center...")
            run_server(port=5000, open_browser=True)
        elif choice == "2":
            run_demo_1()
        elif choice == "3":
            run_demo_2()
        elif choice == "4":
            run_demo_3()
        elif choice == "5":
            run_demo_4()
        elif choice == "6":
            run_demo_1()
            run_demo_2()
            run_demo_3()
            run_demo_4()
        elif choice == "7":
            import unittest
            import tests.test_dijkstra as test_mod
            suite = unittest.defaultTestLoader.loadTestsFromModule(test_mod)
            unittest.TextTestRunner(verbosity=2).run(suite)
        elif choice == "8":
            print("\nExiting Emergency Control Center. 🚑\n")
            sys.exit(0)
        else:
            print("❌ Invalid selection.")


def main() -> None:
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        if arg in ["--cli", "-c"]:
            run_cli_menu()
        elif arg in ["--demo1", "1"]:
            run_demo_1()
        elif arg in ["--demo2", "2"]:
            run_demo_2()
        elif arg in ["--demo3", "3"]:
            run_demo_3()
        elif arg in ["--demo4", "4"]:
            run_demo_4()
        elif arg in ["--all", "-a"]:
            run_demo_1()
            run_demo_2()
            run_demo_3()
            run_demo_4()
        elif arg in ["--test", "-t"]:
            import unittest
            import tests.test_dijkstra as test_mod
            suite = unittest.defaultTestLoader.loadTestsFromModule(test_mod)
            unittest.TextTestRunner(verbosity=2).run(suite)
        elif arg in ["--port", "-p"] and len(sys.argv) > 2 and sys.argv[2].isdigit():
            run_server(port=int(sys.argv[2]), open_browser=True)
        else:
            run_server(port=5000, open_browser=True)
    else:
        run_server(port=5000, open_browser=True)


if __name__ == "__main__":
    main()
