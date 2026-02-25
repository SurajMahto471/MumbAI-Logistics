# 🚢 MumbAI-Logistics: Agentic Supply Chain Optimizer

Autonomous, Mumbai-native supply chain intelligence for the JNPT & Mumbai Port ecosystem.  
MumbAI-Logistics predicts port congestion, respects Mumbai RTO rules, and dynamically reroutes trucking via high-speed corridors like Atal Setu (MTHL) — with a human-in-the-loop financial guardrail.

---

### How It Works

**High level flow**

1. **JNPT Mock Port API (`/mock-port`)**
   - Simulates live container and vessel status:
     - `container_id`, `vessel_status` (Moored / Waiting / Delayed),
     - `discharge_time`,
     - `current_congestion_level` (0.0–1.0).
   - A **Chaos Monkey** endpoint (`POST /mock-port/chaos`) injects events like “Port Strike” or “Monsoon Surge” and spikes congestion to stress-test the system.

2. **RTO Logic: Mumbai No-Entry Brain (`core/routing/mumbai_rto_logic.py`)**
   - Encodes **heavy vehicle no-entry windows** for:
     - Greater Mumbai (e.g. 07:00–11:00, 17:00–21:00),
     - South Mumbai (stricter daytime bans).
   - Exposes functions:
     - `is_heavy_vehicle_allowed(datetime, zone)`  
     - `next_allowed_entry_time(datetime, zone)`
   - The **Dispatcher Agent** uses this to:
     - Block departures during no-entry windows,
     - Shift departures to just after the window (e.g. 21:01).

3. **Atal Setu (MTHL) Routing Engine (`core/routing/engine.py`)**
   - Models three main corridors between JNPT and the hinterland:
     - **Primary**: Sion–Panvel Highway (cheap, congestion-prone).
     - **Alternative**: **Atal Setu (MTHL)** – high-speed, toll-heavy, resilient to traditional congestion.
     - **Secondary Arterials**: Eastern Freeway + local roads through South Mumbai.
   - For a given `origin, destination, current_time`:
     - Applies RTO rules to **block segments in restricted zones**.
     - Applies congestion multipliers to travel times (severe for Sion–Panvel, lighter for MTHL).
     - Chooses a route based on preference:
       - **Fastest**, **Cheapest**, or **Greenest** (shortest & least congested).
   - Under **“Mumbai Monsoon” conditions** (high congestion + rain), the engine tends to:
     - Avoid Sion–Panvel,
     - Prefer **Atal Setu (MTHL)** for faster traversal and lower idling.

4. **Predictive & Decision Agents**
   - **Predictor Agent**
     - Pulls JNPT state from the Mock Port API.
     - Combines:
       - Current congestion,
       - RTO window proximity,
       - Monsoon factor
     - Produces a **Delay Probability Score**.
   - **Dispatcher Agent**
     - If delay probability is high:
       - Requests an alternative departure time that passes RTO checks,
       - Typically schedules departures **just after** RTO windows (e.g. 21:01).
   - **Decision Agent**
     - Evaluates **Fastest / Cheapest / Greenest** routes.
     - Integrates **trucking fleet pricing**, tolls, and **carbon impact**.
     - Emits a structured `DecisionLog`:
       - Strategy chosen, cost, RTO-compliant route, CO₂ saved, and rationale.

5. **Live Dashboard (Next.js)**
   - WebSocket stream (`/ws/decisions`) broadcasts every `DecisionLog`.
   - Next.js dashboard shows:
     - **Map view** with JNPT → Warehouse route and Atal Setu highlighted.
     - **Decision feed** with strategies, delay % and CO₂ savings.
     - **Pending actions** list for high-cost shipments requiring human approval.

---

### Tech Stack

- **Backend**
  - **FastAPI** (Python, async) – core API, agents, and WebSocket streaming.
  - **PostgreSQL + pgvector (planned)** – historical congestion embeddings and agent memory.
  - **OSRM / OpenStreetMap (planned)** – real road-network routing beneath the heuristic engine.

- **Agentic Layer**
  - Designed for **LangGraph** or **CrewAI**-style orchestrations:
    - Predictor, Dispatcher, Decision, and Carbon agents as modular, type-safe components.

- **Frontend**
  - **Next.js 14** (App Router) – MumbAI-Logistics Control Tower.
  - **Tailwind CSS** – modern, responsive UI.
  - **shadcn/ui-style components** – Cards, Badges, Tables for the Decision Feed and Approvals.
  - **WebSockets** – live streaming of agent thoughts and decisions.

---

### Getting Started

#### 1. Backend (FastAPI + Agents)

Backend will be available at: `http://127.0.0.1:8000`

Useful endpoints:

- `GET /docs` – interactive OpenAPI docs.
- `GET /mock-port/containers` – JNPT mock port state.
- `POST /mock-port/chaos` – trigger Port Strike / Monsoon Surge scenarios.
- `POST /dispatch` – run Predictor + Dispatcher (RTO-aware scheduling).
- `POST /decide` – run Decision Agent and get a full `DecisionLog`.
- `GET /ws/decisions` – WebSocket streaming of decisions (used by dashboard).
- `POST /system/halt` – **kill switch** for autonomous bookings.
- `POST /system/resume` – resume autonomous bookings.

#### 2. Frontend (Next.js Dashboard)

In a separate terminal:

cd "web/mumbai-logistics-dash"

# Install frontend dependencies
npm install

# Start the Next.js dev server
npm run dev

# From project root
.\venv\Scripts\Activate
python -m tests.simulation_monsoon

