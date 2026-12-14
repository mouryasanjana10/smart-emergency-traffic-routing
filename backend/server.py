"""
backend/server.py - Zero-Dependency HTTP & REST API Server
Smart Emergency Traffic Routing — Dijkstra's Algorithm
DAA / DSA Hackathon
"""

import os
import sys
import json
import mimetypes
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

# Ensure UTF-8 output encoding for Windows consoles
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except AttributeError:
        pass

# Ensure backend package is in path
current_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.abspath(os.path.join(current_dir, ".."))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from backend.graph import (
    Graph,
    get_demo_1_basic_graph,
    get_demo_2_multiple_routes_graph,
    get_demo_3_traffic_congestion_graph,
    get_demo_4_unreachable_graph
)
from backend.dijkstra import dijkstra_step_trace


FRONTEND_DIR = os.path.join(root_dir, "frontend")


def build_graph_from_payload(data: dict) -> Graph:
    g = Graph()
    nodes = data.get("nodes", [])
    for n in nodes:
        if isinstance(n, dict):
            g.add_node(
                node_id=n["id"],
                name=n.get("name"),
                node_type=n.get("type", "junction"),
                icon=n.get("icon", "🚦"),
                x=n.get("x", 0),
                y=n.get("y", 0)
            )
        else:
            g.add_node(str(n))

    edges = data.get("edges", [])
    for e in edges:
        u = str(e["u"]).strip()
        v = str(e["v"]).strip()
        w = float(e["weight"])
        bidirectional = e.get("bidirectional", True)
        g.add_edge(u, v, w, bidirectional=bidirectional)
    return g


class SmartTrafficRequestHandler(BaseHTTPRequestHandler):

    def _set_headers(self, status=200, content_type="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.end_headers()

    def do_OPTIONS(self):
        self._set_headers(200)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/demos":
            self.handle_get_demos()
        elif path == "/api/health":
            self._set_headers(200)
            self.wfile.write(json.dumps({"status": "healthy", "service": "Smart Emergency Traffic Routing"}).encode("utf-8"))
        else:
            self.serve_static_file(path)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/run_dijkstra":
            self.handle_run_dijkstra()
        else:
            self._set_headers(404)
            self.wfile.write(json.dumps({"error": f"Endpoint '{path}' not found."}).encode("utf-8"))

    def handle_get_demos(self):
        try:
            g1, s1, t1, desc1 = get_demo_1_basic_graph()
            g2, s2, t2, desc2 = get_demo_2_multiple_routes_graph()
            g3_before, (g3_after, edge_name, new_w), s3, t3, desc3 = get_demo_3_traffic_congestion_graph()
            g4, s4, t4, desc4 = get_demo_4_unreachable_graph()

            demos = {
                "demo1": {
                    "id": 1,
                    "title": t1,
                    "badge": "🚑 Normal Emergency",
                    "source": s1,
                    "target_default": "E",
                    "description": desc1,
                    "graph": g1.to_dict()
                },
                "demo2": {
                    "id": 2,
                    "title": t2,
                    "badge": "🚨 Multi-Route Optimization",
                    "source": s2,
                    "target_default": "D",
                    "description": desc2,
                    "graph": g2.to_dict()
                },
                "demo3": {
                    "id": 3,
                    "title": t3,
                    "badge": "🚦 Congestion Incident",
                    "source": s3,
                    "target_default": "D",
                    "description": desc3,
                    "graph": g3_before.to_dict(),
                    "congested_graph": g3_after.to_dict(),
                    "congested_edge": edge_name,
                    "congested_weight": new_w
                },
                "demo4": {
                    "id": 4,
                    "title": t4,
                    "badge": "🏥 Isolated Facility",
                    "source": s4,
                    "target_default": "E",
                    "description": desc4,
                    "graph": g4.to_dict()
                }
            }
            self._set_headers(200)
            self.wfile.write(json.dumps(demos).encode("utf-8"))
        except Exception as e:
            self._set_headers(500)
            self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))

    def handle_run_dijkstra(self):
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode("utf-8")
            data = json.loads(body)

            source = data.get("source", "A")
            graph = build_graph_from_payload(data.get("graph", {}))

            # Run Dijkstra with step-by-step trace
            trace_result = dijkstra_step_trace(graph, source)
            trace_result["graph"] = graph.to_dict()

            self._set_headers(200)
            self.wfile.write(json.dumps(trace_result).encode("utf-8"))
        except ValueError as ve:
            self._set_headers(400)
            self.wfile.write(json.dumps({"error": str(ve)}).encode("utf-8"))
        except Exception as e:
            self._set_headers(500)
            self.wfile.write(json.dumps({"error": f"Internal error: {str(e)}"}).encode("utf-8"))

    def serve_static_file(self, path: str):
        if path == "/" or path == "":
            path = "/index.html"

        clean_path = os.path.normpath(path.lstrip("/"))
        file_path = os.path.join(FRONTEND_DIR, clean_path)

        if not os.path.exists(file_path) or os.path.isdir(file_path):
            self._set_headers(404, "text/plain")
            self.wfile.write(b"404 Not Found")
            return

        mime_type, _ = mimetypes.guess_type(file_path)
        if not mime_type:
            mime_type = "application/octet-stream"

        try:
            with open(file_path, "rb") as f:
                content = f.read()
            self._set_headers(200, mime_type)
            self.wfile.write(content)
        except Exception as e:
            self._set_headers(500, "text/plain")
            self.wfile.write(f"Error reading file: {str(e)}".encode("utf-8"))

    def log_message(self, format, *args):
        pass


def run_server(port: int = 5000, open_browser: bool = True):
    server_address = ("", port)
    httpd = ThreadingHTTPServer(server_address, SmartTrafficRequestHandler)
    url = f"http://localhost:{port}"
    print(f"\n=======================================================")
    print(f"🚦 Smart Emergency Traffic Routing Control Center Active!")
    print(f"🔗 URL: {url}")
    print(f"=======================================================\n")
    
    if open_browser:
        import webbrowser
        try:
            webbrowser.open(url)
        except Exception:
            pass

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        httpd.server_close()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 5000
    run_server(port=port)
