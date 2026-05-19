# Imports 
from transformers import AutoModelForCausalLM, AutoTokenizer
import torch, re
import os
import json
import time
import psutil
import threading
from typing import Dict, Any, List

# ----- suppress all warnings -----
os.environ["TRANSFORMERS_VERBOSITY"] = "error"
import warnings
warnings.filterwarnings("ignore")

# ----- constants -----
MODEL_ID = "ibm-granite/granite-4.0-h-1b" # model identifier
ALLOWED = {"brn", "agg", "seq"} # allowed predicates for RDF triples (orchestration)
REGISTRY_PATH = "test_registry.json"

# ----- Task definition -----
TASK = (
  "TASK: Build InfoGuide — an intelligent assistant that can handle complex industrial queries. "
  "The system should accept inputs like user questions, time-series sensor data, and inspection images, "
  "and use available specialized agents to retrieve information from manuals, analyze sensor patterns, "
  "detect anomalies, and forecast potential issues. "
  "The goal is to generate an accurate and explainable final response that includes predictions, KPIs, "
  "and foresight insights about the detected conditions."
)


# ----- Metrics tracking class -----
class PerformanceMetrics:
    """Track performance metrics for model invocation."""
    def __init__(self):
        self.start_time = None
        self.end_time = None
        self.start_memory = None
        self.peak_memory = None
        self.cpu_samples = []
        self.memory_samples = []
        self.gpu_memory_allocated = None
        self.gpu_memory_reserved = None
        self.tokens_generated = 0
        self.inference_time = 0
        self.monitoring_thread = None
        self.monitoring_active = False
        
    def _monitor_system(self):
        """Background thread to monitor system metrics during inference."""
        import time as time_module
        process = psutil.Process()
        
        while self.monitoring_active:
            try:
                # CPU usage %
                cpu_percent = process.cpu_percent(interval=0.1)
                self.cpu_samples.append(cpu_percent)
                
                # Memory usage in MB
                memory_mb = process.memory_info().rss / (1024 ** 2)
                self.memory_samples.append(memory_mb)
                
                if memory_mb > self.peak_memory:
                    self.peak_memory = memory_mb
                    
                time_module.sleep(0.05)
            except:
                pass
        
    def start(self):
        """Start metrics collection."""
        self.start_time = time.time()
        self.start_memory = psutil.Process().memory_info().rss / (1024 ** 2)
        self.peak_memory = self.start_memory
        self.cpu_samples = []
        self.memory_samples = []
        
        # Start background monitoring
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(target=self._monitor_system, daemon=True)
        self.monitoring_thread.start()
        
    def end(self):
        """End metrics collection."""
        self.monitoring_active = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=1)
        self.end_time = time.time()
        self.inference_time = self.end_time - self.start_time
        
    def update_gpu_memory(self, device):
        """Update GPU memory for MPS."""
        if device == "mps":
            # For MPS, we can't directly query memory like CUDA
            # But we can estimate based on model size
            try:
                total_params = sum(p.numel() for p in model.parameters())
                # Rough estimate: 4 bytes per float32 parameter
                estimated_mb = (total_params * 4) / (1024 ** 2)
                self.gpu_memory_allocated = estimated_mb
            except:
                pass
            
    def get_memory_delta(self) -> float:
        """Get memory delta in MB."""
        return self.peak_memory - self.start_memory
    
    def get_avg_cpu(self) -> float:
        """Get average CPU usage %."""
        return round(sum(self.cpu_samples) / len(self.cpu_samples), 1) if self.cpu_samples else 0
    
    def get_max_cpu(self) -> float:
        """Get max CPU usage %."""
        return round(max(self.cpu_samples), 1) if self.cpu_samples else 0
    
    def get_report(self) -> Dict[str, Any]:
        """Generate performance report."""
        return {
            "inference_time_seconds": round(self.inference_time, 3),
            "tokens_generated": self.tokens_generated,
            "tokens_per_second": round(self.tokens_generated / self.inference_time, 2) if self.inference_time > 0 else 0,
            "memory_delta_mb": round(self.get_memory_delta(), 2),
            "peak_memory_mb": round(self.peak_memory, 2),
            "start_memory_mb": round(self.start_memory, 2),
            "avg_cpu_usage_percent": self.get_avg_cpu(),
            "max_cpu_usage_percent": self.get_max_cpu(),
            "estimated_gpu_memory_mb": round(self.gpu_memory_allocated, 2) if self.gpu_memory_allocated else "N/A (MPS)",
            "total_memory_samples": len(self.memory_samples),
            "total_cpu_samples": len(self.cpu_samples),
        }

# ----- load agent registry -----
def load_agent_registry(path):
    """Load agent registry from JSON file."""
    try:
        with open(path, 'r') as f:
            registry = json.load(f)
        print(f"✓ Loaded registry with {len(registry.get('agents', []))} agents")
        return registry
    except FileNotFoundError:
        print(f"⚠ Registry file not found at {path}")
        return {"agents": []}

agent_registry = load_agent_registry(REGISTRY_PATH)

# ----- build system prompt from registry -----
def build_system_prompt(registry):
    """Build system prompt from agent registry."""
    # system_prompt = (
    #     "You are an AI Orchestrator Agent. Your task is to analyze a workflow and produce RDF triples that describe:\n"
    #     "- How agents should be connected (workflows)\n"
    #     "- Data flow between agents\n"
    #     "- Use the id of the agent from the registry\n"
    #     "- Dependencies and sequencing\n\n"
    #     "Output ONLY RDF triples in this format: (subject, predicate, object)\n\n"
    #     "CRITICAL: PREDICATE DEFINITIONS (Agent Connection Types):\n"
    #     "- 'seq': Sequential connection (ONE-to-ONE, linear)\n"
    #     "    Format: (agent_1, seq, agent_2)\n"
    #     "    Meaning: agent_1 completes, then agent_2 starts (ONLY ONE next agent)\n"
    #     "    Example: (DataAgent, seq, AnalysisAgent) - NOT (DataAgent, seq, Agent2) AND (DataAgent, seq, Agent3)\n\n"
    #     "- 'brn': Branch connection (ONE-to-MANY, fan-out)\n"
    #     "    Format: (agent_1, brn, agent_2) AND (agent_1, brn, agent_3) AND (agent_1, brn, agent_4) etc.\n"
    #     "    Meaning: SAME agent_1 sends output to MULTIPLE agents in parallel/conditional paths\n"
    #     "    Example: (DataAgent, brn, ValidationAgent) AND (DataAgent, brn, ProcessingAgent) AND (DataAgent, brn, StorageAgent)\n"
    #     "    KEY: Same subject, multiple different objects\n\n"
    #     "- 'agg': Aggregation connection (MANY-to-ONE, fan-in)\n"
    #     "    Format: (agent_1, agg, agent_final) AND (agent_2, agg, agent_final) AND (agent_3, agg, agent_final) etc.\n"
    #     "    Meaning: MULTIPLE agents converge and send output to ONE agent\n"
    #     "    Example: (ValidationAgent, agg, FinalAgent) AND (ProcessingAgent, agg, FinalAgent)\n"
    #     "    KEY: Different subjects, same object\n\n"
    #     "IMPORTANT RULES:\n"
    #     "1. 'brn' = ONE source, MULTIPLE targets (fan-out from single agent to many agents)\n"
    #     "2. 'agg' = MULTIPLE sources, ONE target (fan-in from many agents to single agent)\n"
    #     "3. 'seq' = ONE source, ONE target (no branching, linear path)\n"
    #     "4. NEVER reverse the direction (e.g., (agent_2, brn, agent_1) is WRONG if agent_1 is the source)\n"
    #     "5. All complex workflows decompose into these three types ONLY\n\n"
    #     "Available Agents:\n"
    # )
    system_prompt = (
        "ROLE: You infer a minimal functional workflow from an agent registry JSON.\n"
        "TASK: Output only tuples showing agent connectivity using 3 relation types:\n"
        "  • seq → one→one\n"
        "  • branch → one→many\n"
        "  • aggregate → many→one (aggregator is the TARGET)\n"
        "FORMAT: (source_agent, relation, target_agent)\n"
        "DO NOT: explain, describe, or include unused agents.\n"
        "RULES:\n"
        "  1) Match output streams of one agent to input streams of another.\n"
        "  2) If one output matches several inputs → branch.\n"
        "  3) If several outputs feed one input → aggregate.\n"
        "  4) Keep only essential paths from entry to final output.\n"
        "  5) Use agent IDs exactly as in the JSON.\n"
        "HINT: Prefer edges that connect mandatory I/O first; optional only when needed.\n"
        "ORDER: top-down, functional data flow.\n"
        "OUTPUT: one tuple per line.\n"
        "EXAMPLES (structure only, not content):\n"
        "  (controller, branch, sensor-agent)\n"
        "  (controller, branch, command-agent)\n"
        "  (sensor-agent, aggregate, analyzer)\n"
        "  (command-agent, aggregate, analyzer)\n"
        "  (analyzer, seq, reporter)\n"
        "  (reporter, seq, controller)\n"
        "--- another pattern ---\n"
        "  (entry-agent, branch, text-module)\n"
        "  (entry-agent, branch, vision-module)\n"
        "  (text-module, aggregate, fusion-core)\n"
        "  (vision-module, aggregate, fusion-core)\n"
        "  (fusion-core, branch, analytics)\n"
        "  (analytics, aggregate, output-agent)\n"
        "NOW: Read the registry, ignore irrelevant agents, and output only the tuples."
    )
    system_prompt += "\nAvailable Agents:\n"
    
    for agent in registry.get("agents", []):
        system_prompt += f"- {agent['name']} (ID: {agent['id']}): {agent['description']}\n"
        system_prompt += f"  Capabilities: {', '.join(agent['capabilities'])}\n"
        system_prompt += f"  Mandatory Inputs: {', '.join(agent['input_data_streams']['mandatory'])}\n"
        system_prompt += f"  Optional Inputs: {', '.join(agent['input_data_streams']['optional'])}\n"
        system_prompt += f"  Mandatory Outputs: {', '.join(agent['output_data_streams']['mandatory'])}\n"
        system_prompt += f"  Optional Outputs: {', '.join(agent['output_data_streams']['optional'])}\n\n"
    
    return system_prompt

system_prompt = build_system_prompt(agent_registry)

# ----- GPU device activation -----
device = "mps" if torch.backends.mps.is_available() else "cpu"
if device == "mps":
    print("✓ Using Mac GPU (Metal Performance Shaders)")
else:
    print("⚠ Using CPU")

# ----- load model -----
print("[1/3] Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)

print("[2/3] Loading model...")
model = AutoModelForCausalLM.from_pretrained(
    MODEL_ID,
    dtype=torch.float32,  # FP32 often faster on MPS than FP16
).to(device)

# Enable inference mode (disables gradients)
model.eval()
torch.no_grad().__enter__()

print(f"[3/3] Model loaded on: {model.device}\n")

# ----- Orchestrator inference with metrics -----
def run_orchestrator_inference(task: str, metrics: PerformanceMetrics) -> str:
    """Run orchestrator inference and return RDF triples."""
    
    # Build messages with task
#     orchestrator_prompt = f"""
# You are analyzing this task and must generate RDF triples describing the agent workflow:

# TASK: {task}

# CRITICAL INSTRUCTIONS:
# 1. Generate RDF triples showing how agents connect
# 2. Use ONLY these three predicates:
#    - 'seq': ONE-to-ONE (linear path from one agent to exactly one next agent)
#    - 'brn': ONE-to-MANY (one agent branching to multiple agents)
#    - 'agg': MANY-to-ONE (multiple agents converging to one agent)
# 3. NEVER use symmetric/bidirectional connections
# 4. NEVER use 'brn' or 'agg' for single connections (use 'seq' instead)

# OUTPUT FORMAT: One triple per line: (subject, predicate, object)

# EXAMPLES:
# - Linear path: (Agent1, seq, Agent2) then (Agent2, seq, Agent3)
# - Branching: (Agent1, brn, Agent2) AND (Agent1, brn, Agent3) AND (Agent1, brn, Agent4)
# - Aggregation: (Agent1, agg, FinalAgent) AND (Agent2, agg, FinalAgent) AND (Agent3, agg, FinalAgent)

# Generate the workflow triples now:
# """
    orchestrator_prompt = (
    "You now have access to the full list of agents, their capabilities, and data streams.\n"
    "Using that information, execute the following TASK with precision.\n\n"
    f"{TASK}\n"
    "Remember:\n"
    "- Stay concise; output only the tuples.\n"
    "- Do not repeat the task or restate information.\n"
    "- Preserve order from upstream to downstream agents.\n"
    "- Ensure relations obey the seq/branch/aggregate semantics defined above.\n"
    "Begin now."
    )

    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": orchestrator_prompt},
    ]
    
    # Start metrics
    metrics.start()
    
    # Tokenize
    inputs = tokenizer.apply_chat_template(
        messages,
        add_generation_prompt=True,
        tokenize=True,
        return_dict=True,
        return_tensors="pt",
    ).to(model.device)
    
    # Generate
    outputs = model.generate(
        **inputs,
        max_new_tokens=1000,
        do_sample=True,
        temperature=0.7,
        top_p=0.95,
        use_cache=True,
    )
    
    # End metrics
    metrics.end()
    metrics.tokens_generated = outputs.shape[1] - inputs["input_ids"].shape[1]
    metrics.update_gpu_memory(device)
    
    # Decode output
    response = tokenizer.decode(outputs[0][inputs["input_ids"].shape[-1]:], skip_special_tokens=True)
    
    return response

# ----- Main execution -----
print("=" * 70)
print("ORCHESTRATOR AGENT - RDF TRIPLE GENERATOR")
print("=" * 70)
print(f"\nTask: {TASK}\n")

# Run inference with metrics
metrics = PerformanceMetrics()
rdf_output = run_orchestrator_inference(TASK, metrics)

# Display results
print("=" * 70)
print("RDF TRIPLES (Workflow Output):")
print("=" * 70)
print(rdf_output)
print("\n")

# Store RDF output to file
output_filename = f"rdf_output_{int(time.time())}.txt"
with open(output_filename, 'w') as f:
    f.write("=" * 70 + "\n")
    f.write("RDF TRIPLES (Workflow Output)\n")
    f.write("=" * 70 + "\n")
    f.write(f"Task: {TASK}\n")
    f.write(f"Model: {MODEL_ID}\n")
    f.write(f"Device: {device}\n\n")
    f.write(rdf_output)
    f.write("\n\n")
    f.write("=" * 70 + "\n")
    f.write("PERFORMANCE METRICS:\n")
    f.write("=" * 70 + "\n")
    report = metrics.get_report()
    for key, value in report.items():
        f.write(f"{key.replace('_', ' ').title()}: {value}\n")

print(f"✓ RDF output saved to: {output_filename}\n")

# Display metrics report
print("=" * 70)
print("PERFORMANCE METRICS:")
print("=" * 70)
report = metrics.get_report()
for key, value in report.items():
    print(f"{key.replace('_', ' ').title()}: {value}")
print("=" * 70)

