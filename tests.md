Tests
Step 0 — Start both servers

# Terminal 1 — Backend
cd /home/iairo-dgx1/Desktop/SAMVIT
pip install -r requirements-api.txt
uvicorn API.server:app --reload --port 8000

# Terminal 2 — Frontend
cd /home/iairo-dgx1/Desktop/SAMVIT/frontend/c3an-building
npm install   # if not done yet
npm run dev   # runs on http://localhost:5173
Test 1 — Health check (instant, no model needed)

curl -s http://localhost:8000/api/health | python3 -m json.tool
# Expected: { "status": "ok" }
Test 2 — Agent registry (instant, reads JSON file)

curl -s http://localhost:8000/api/registry | python3 -m json.tool
# Expected: JSON with "agents" array (8 agents: rag-agent, vision-agent, timeseries-agent, etc.)
Test 3 — Run pipeline with stub agents (instant, NO model loading)
This is the most important quick smoke test — it bypasses the 40s model load:


curl -s -N -X POST http://localhost:8000/api/run \
  -H "Content-Type: application/json" \
  -d '{
    "triples": [
      {"from": "rag-agent",  "op": "seq", "to": "fusion-agent"},
      {"from": "fusion-agent","op": "seq", "to": "response-agent"}
    ],
    "blocks": [
      {"id": "b1", "name": "rag-agent",      "agentId": "rag-agent"},
      {"id": "b2", "name": "fusion-agent",   "agentId": "fusion-agent"},
      {"id": "b3", "name": "response-agent", "agentId": "response-agent"}
    ]
  }'
Expected output (SSE stream, ~2 s total):


data: {"type": "pipeline_start", "total_steps": 3, "agents": [...]}

data: {"type": "step_start",    "step": 1, "agent": "rag-agent", ...}
data: {"type": "step_complete", "step": 1, "agent": "rag-agent", "output": {...}}

data: {"type": "step_start",    "step": 2, "agent": "fusion-agent", ...}
data: {"type": "step_complete", "step": 2, ...}

data: {"type": "step_start",    "step": 3, "agent": "response-agent", ...}
data: {"type": "step_complete", "step": 3, ...}

data: {"type": "pipeline_complete", "summary": {"total":3,"completed":3,"errored":0,...}}
Test 4 — Validation guardrails (should fail)

# 4a — empty triples (expect 422)
curl -s -X POST http://localhost:8000/api/run \
  -H "Content-Type: application/json" \
  -d '{"triples": []}' | python3 -m json.tool
# Expected: {"detail": "triples must not be empty"}

# 4b — empty task on orchestrate (expect 422)
curl -s -X POST http://localhost:8000/api/orchestrate \
  -H "Content-Type: application/json" \
  -d '{"task": "   ", "agents": []}' | python3 -m json.tool
# Expected: {"detail": "task must not be empty"}

# 4c — missing required field (expect 422)
curl -s -X POST http://localhost:8000/api/run \
  -H "Content-Type: application/json" \
  -d '{}' | python3 -m json.tool
# Expected: Pydantic validation error on "triples"
Test 5 — CORS preflight (simulates browser)

curl -s -I -X OPTIONS http://localhost:8000/api/run \
  -H "Origin: http://localhost:5173" \
  -H "Access-Control-Request-Method: POST"
# Expected: Access-Control-Allow-Origin: http://localhost:5173
Test 6 — Orchestrate with LLM (first call ~20–40s CPU warm-up)

curl -s -X POST http://localhost:8000/api/orchestrate \
  -H "Content-Type: application/json" \
  -d '{
    "task": "Analyze sensor time-series and generate a predictive maintenance report",
    "agents": [
      {"id":"timeseries-agent","name":"TimeSeriesAnalyzer","description":"Processes time-series","capabilities":["feature extraction"],"input_data_streams":{"mandatory":["time_series_data"],"optional":[]},"output_data_streams":{"mandatory":["ts_features"],"optional":[]}},
      {"id":"fusion-agent","name":"FusionModel","description":"Fuses modalities","capabilities":["data fusion"],"input_data_streams":{"mandatory":["ts_features"],"optional":[]},"output_data_streams":{"mandatory":["fused_representation"],"optional":[]}},
      {"id":"response-agent","name":"ResponseSynthesizer","description":"Writes report","capabilities":["answer generation"],"input_data_streams":{"mandatory":["fused_representation"],"optional":[]},"output_data_streams":{"mandatory":["final_answer"],"optional":[]}}
    ]
  }' | python3 -m json.tool
# Expected: {"triples": [...], "raw_output": "..."}
Test 7 — Frontend API check from browser console
Open http://localhost:5173, press F12 → Console, and paste:


// T7a: health
fetch('http://localhost:8000/api/health').then(r=>r.json()).then(console.log)
// → {status: "ok"}

// T7b: registry agent count
fetch('http://localhost:8000/api/registry')
  .then(r=>r.json())
  .then(d => console.log('Agents loaded:', d.agents.length))
// → Agents loaded: 8

// T7c: live SSE stream from console
const res = await fetch('http://localhost:8000/api/run', {
  method: 'POST',
  headers: {'Content-Type':'application/json'},
  body: JSON.stringify({triples:[{from:'rag-agent',op:'seq',to:'response-agent'}]})
});
const reader = res.body.getReader();
const dec = new TextDecoder();
while(true) {
  const {done, value} = await reader.read();
  if (done) break;
  console.log(dec.decode(value));
}

Visual Testing Guide
1. Home page
Navigate to http://localhost:5173/#home
Verify the landing page loads, navigation links exist
2. Workflow Editor — Agent view (default)
Go to http://localhost:5173 (no hash → editor)
Sidebar drag test: drag any agent from the left sidebar panel onto the dark canvas. A named block should appear.
Block details: click the ⓘ icon on a block → a modal opens showing inputs/outputs
Connect two blocks: hover a block edge until a handle dot appears → drag to another block. A line should draw between them.
Delete: select a block → press Delete / Backspace. It should disappear along with its connections.
3. Run panel (agent view, no LLM needed)
Add 2–3 agent blocks and connect them
Click Run (top toolbar) → the Run sliding panel opens on the right
Watch SSE events stream in: ▶ Pipeline started, ⟳ [1] rag-agent — entry, ✓ [1] rag-agent done, etc.
Verify the Complete badge and agent count in the footer
Click Stop mid-run → status badge changes to Idle
4. Plan view
Click Plan toggle in the sidebar (or the view toggle)
Loading screen should flash briefly, then plan canvas appears
Click Orchestrate in the toolbar → a modal dialog opens
Type a task (e.g., "Detect anomalies in sensor data and generate a report") → Submit
(First time: wait 20–40 s for model to load; subsequent calls are fast)
A plan node should appear on the plan canvas with the task as its label
5. Enter a plan workflow
In plan view, double-click a plan node → transitions to agent view inside that plan
A ← back button appears in the top-left; clicking it returns to plan view
6. Theme toggle
Sidebar → Settings panel → toggle Dark/Light
Canvas, panels, modals, and toolbar should all switch theme consistently
7. Import / Export
In agent view, build a small workflow (2–3 agents connected)
Sidebar → Import/Export panel → Download — a JSON file is saved
Click Reset to clear the canvas
Drag-drop the saved JSON file onto the canvas (or use Upload button) — workflow restores exactly
8. Evaluation & Planning pages
http://localhost:5173/#evaluation — metric library and stream mapping panels load
http://localhost:5173/#planning — planning canvas loads

Key Things to Watch For

#	What to check	Why
1	CPU usage spikes ~100% for 30–40s on first /api/orchestrate call	Granite model loading on CPU (no CUDA path)
2	DeprecationWarning: asyncio.get_event_loop() in server logs	API/orchestrate.py:210 — safe for now but worth fixing
3	localStorage fills up after many plan saves	Workspace is serialized on every render; large plans could hit the 5MB limit
4	No 404 page for unknown hash routes	Falls back to WorkflowEditorPage silently
5	Run panel stays open after reset	handleReset doesn't close showRunPanel