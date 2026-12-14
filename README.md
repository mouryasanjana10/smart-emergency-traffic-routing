# 🚑 SMART EMERGENCY TRAFFIC ROUTING
### Emergency Vehicle Dispatch Optimization via Dijkstra's Algorithm
**DAA / DSA Hackathon Working Prototype & Control Center**

---

## 📌 1. Real-World Problem Statement & Scenario

In an active metropolitan area, an emergency ambulance (**AMBULANCE-01**) must navigate traffic to reach trauma centers, hospitals, fire stations, and incident locations in the minimum possible time.

Traffic congestion changes dynamically during rush hours, road incidents, or lane closures, drastically altering travel times across different road corridors.

**Objective:**
Given a city road network with dynamic travel times, compute the **minimum travel time** and **exact turn-by-turn emergency corridor** from the ambulance's current location to every critical medical and municipal facility in the city using **Dijkstra's Shortest Path Algorithm**.

```
    AMBULANCE-01 DISPATCH
              ↓
      CITY ROAD NETWORK
              ↓
  DYNAMIC TRAFFIC CONDITIONS
              ↓
    ROAD TRAVEL TIME WEIGHTS
              ↓
DIJKSTRA'S ALGORITHM (Min-Heap)
              ↓
   EDGE RELAXATION ($d[v]$)
              ↓
FASTEST EMERGENCY GREEN CORRIDOR
              ↓
   CRITICAL MEDICAL FACILITY
```

---

## 🧠 2. Real World $\rightarrow$ DSA Mapping

| Real-World Entity | Graph / DSA Abstraction | Implementation |
| :--- | :--- | :--- |
| **City Junction / Medical Facility** | **Vertex ($V$)** | Location Node (e.g. `City Hospital (E)`, `Central Junction (A)`) |
| **Road Segment** | **Edge ($E$)** | Graph Connection between two junctions |
| **Road Travel Time (in minutes)** | **Edge Weight ($w$)** | Non-negative weight: $w(u, v) \ge 0$ |
| **Ambulance Station** | **Source Vertex ($S$)** | Starting location in Dijkstra |
| **Fastest Emergency Route** | **Single-Source Shortest Path** | Backtracked sequence of predecessor pointers |
| **Traffic Congestion Incident** | **Dynamic Edge Weight Update** | Modifying edge weight in adjacency list in $O(1)$ |

---

## 🖥️ 3. Emergency Traffic Control Center UI

The application features a real-world **Emergency Traffic Control Center** interface:

```
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│ 🚑 SMART EMERGENCY TRAFFIC ROUTING                         ● ROUTING ENGINE ONLINE  [📽️ Presentation]│
├──────────────────────────────────────────────────────────────────────────────────────────────────┤
│ VEHICLE: AMBULANCE-01  │ ORIGIN: Central Junction (A)  │ TARGET: City Hospital (E)  │ TIME: 10 min       │
├────────────────────────┬───────────────────────────────────────────────┬─────────────────────────┤
│ 📋 SCENARIOS           │ 🗺️ CITY ROAD NETWORK MAP (Interactive Canvas)  │ 🚨 EMERGENCY DISPATCH   │
│                        │                                               │                         │
│ [1. Normal Response]   │                  [🏥 City Hospital (E)]       │ AMBULANCE-01            │
│ [2. Multi-Route Eval]  │                           ▲                   │ Origin: Central (A)     │
│ [3. Traffic Incident]  │                        2 min road             │ Target: Hospital (E)    │
│ [4. Isolated Facility] │                           │                   │ Time: 10 min            │
│                        │                [🚦 East Flyover (D)]          │ Route:                  │
│ Origin: [Central (A)▼] │                 /               \             │ Central → Trauma → ...  │
│ Target: [Hospital (E)▼]│             1 min road        5 min road      ├─────────────────────────┤
│ [▶ Calculate Route]    │               /                   \           │ 📊 ALL DESTINATIONS     │
│                        │    [🏥 Trauma Center (C)] ─── [🚦 Market (B)] │ Hospital (E): 10 min    │
│ 🚦 TRAFFIC SIMULATOR   │               \                   /           │ Market (B): 3 min       │
│ Road: [Market ↔ East ▼]│             2 min road        4 min road      │ Trauma (C): 2 min       │
│ [Normal] [Heavy] [Sev] │                 \               /             │ East (D): 8 min         │
│ [Apply & Recalculate]  │                [🚑 Central Junction (A)]      ├─────────────────────────┤
│                        ├───────────────────────────────────────────────┤ ⚙️ DIJKSTRA STATE       │
│ 🧠 REAL WORLD → DSA    │ ◀ Step Back   [▶ Auto Play]   Next Step ▶     │ Current: Trauma (C)     │
│ Junction = Vertex (V)  │ Step 3 / 8: Evaluated roads from Trauma Center│ Distance: 2 min         │
│ Road = Edge (E)        │ Relaxed: Market (B: 3m), East (D: 10m)        │ Min-Heap: [(3m, B)...]  │
└────────────────────────┴───────────────────────────────────────────────┴─────────────────────────┘
```

### Key Interactive Features:
1. **Realistic City Network (Screen Hero):** Real-world asphalt roads with lane striping, travel-time pill badges, medical/signal landmark cards (`🏥`, `🚦`, `🚒`, `🚨`), and a beaconing `🚑 AMBULANCE-01` marker.
2. **Instant Emergency Corridor Highlighting:** The selected shortest route illuminates into an unmistakable glowing green corridor.
3. **Traffic Congestion Simulator:** Select any road and test traffic conditions (Normal, Heavy, Severe) to trigger live route recalculations.
4. **Step-by-Step Execution Stepper:** Trace the inner workings of Dijkstra step-by-step with real-time updates to the Min-Heap queue and edge relaxation narration.
5. **Presentation Mode:** One-click toggle in the header maximizes the city network for displaying to judges on projectors or laptops.

---

## 🧪 4. Four Real-World Emergency Scenarios

### Scenario 1 — 🚑 Normal Emergency Response (Standard Benchmark)
- **Story:** Ambulance-01 is stationed at Central Junction (A) and must reach City Hospital (E).
- **Topology:** $A-B=4, A-C=2, B-C=1, B-D=5, C-D=8, C-E=10, D-E=2$.
- **Result:** Direct road $A \rightarrow B = 4\text{ min}$, but path $A \rightarrow C \rightarrow B = 2 + 1 = 3\text{ min}$.
  - **Fastest Route to City Hospital (E):** `Central Junction (A) → Trauma Center (C) → Market Junction (B) → East Flyover (D) → City Hospital (E)` (**10 min**).

---

### Scenario 2 — 🚨 Multiple Route Emergency (Least Time vs Fewest Roads)
- **Story:** Multiple roads connect Central Hospital (H) to a Crash Site (D).
- **Routes:**
  - Route 1 (Direct Highway): $H \rightarrow D$ (1 road, 15 min due to congestion & speed limit).
  - Route 2 (Bypass): $H \rightarrow A \rightarrow D$ (2 roads, 8 min).
  - Route 3 (Local Corridor): $H \rightarrow B \rightarrow C \rightarrow D$ (3 roads, 6 min).
- **Result:** Dijkstra selects **$H \rightarrow B \rightarrow C \rightarrow D$ (6 min)**, proving that it minimizes travel time rather than road count.

---

### Scenario 3 — 🚦 Traffic Congestion Incident (Dynamic Recalculation)
- **Normal Flow:** Route $A \rightarrow B \rightarrow D = 3 + 3 = 6\text{ min}$ (**Fastest**).
- **Incident:** Bottleneck on Business District $\leftrightarrow$ Trauma Unit ($3\text{ min} \rightarrow 20\text{ min}$).
- **Recalculated Route:** Dijkstra reroutes the ambulance via River Boulevard ($A \rightarrow C \rightarrow D = 4 + 4 = \mathbf{8\text{ min}}$), saving 15 minutes.

---

### Scenario 4 — 🚧 Isolated Emergency Facility (Disconnected Component)
- **Story:** Bridge failure cuts off Island Clinic (E).
- **Result:** Routes to North, East, and South sectors are computed accurately, while Island Clinic is safely reported as **UNREACHABLE ($\infty$)** without system crashes.

---

## ⚡ 5. Complexity Derivation

### Time Complexity: $O((V + E) \log V)$
1. **$V$ Heap Extractions:** Each vertex is popped from the min-heap at most once: $V \times O(\log V) = O(V \log V)$.
2. **$E$ Edge Relaxations:** Every road is traversed at most twice in undirected networks: $E \times O(\log V) = O(E \log V)$.
3. **Path Reconstruction:** Takes $O(V)$ backtracks for any destination.
4. **Total Time:**
$$\mathbf{O(V \log V + E \log V) = O((V + E) \log V)}$$

### Space Complexity: $O(V + E)$
- **Adjacency List:** Stores $V$ vertices and $2E$ directed edge entries $\rightarrow O(V + E)$.
- **Distances Map:** Stores shortest distance to each vertex $\rightarrow O(V)$.
- **Previous Map:** Stores predecessor pointers $\rightarrow O(V)$.
- **Min-Heap:** Holds at most $O(V + E)$ items.
- **Total Space:**
$$\mathbf{O(V + E)}$$

---

## 🚀 6. How to Run the Prototype

### 1. Launch Web UI (Emergency Control Center)
```powershell
python main.py
```
*Opens `http://localhost:5000` in your default browser automatically.*

### 2. Run in Terminal CLI Mode
```powershell
python main.py --cli
```

### 3. Run All 4 Scenarios in CLI
```powershell
python main.py --all
```

### 4. Run Automated Unit Test Suite
```powershell
python -m unittest tests/test_dijkstra.py -v
```

---

## 🎓 7. Viva & Judge Q&A Cheat Sheet

**Q1: Why is Dijkstra's algorithm preferred over BFS for this problem?**
> **Answer:** BFS only computes shortest paths in unweighted graphs (counting number of roads). In city traffic, a 1-road highway with congestion (15 min) is slower than a 3-road bypass (6 min). Dijkstra optimizes cumulative edge weights (travel time).

**Q2: Why can't Dijkstra work with negative edge weights?**
> **Answer:** Dijkstra is a greedy algorithm. Once a vertex is extracted from the min-heap, its shortest distance is finalized. Negative weights violate this greedy invariant. In city traffic, travel time cannot be negative ($w \ge 0$).

**Q3: How does your min-heap optimization improve performance?**
> **Answer:** A naive array-based scan takes $O(V)$ per vertex ($O(V^2)$ total). Using a binary min-heap (`heapq`), minimum extraction and distance updates take $O(\log V)$ time, reducing overall complexity to $O((V + E) \log V)$.

**Q4: How do you handle dynamic traffic changes?**
> **Answer:** When traffic conditions change on road $(u, v)$, we update the edge weight in the adjacency list in $O(1)$ time and re-run Dijkstra from the ambulance's current location in $O((V + E) \log V)$ time.
