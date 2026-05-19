# Workflow

This folder hosts runnable pipelines for the agentic framework.

## LLM-auditor demo

**Pipeline:** Resources → Tools → Agent → Data materialization  
**Data layout:** Primary (user inputs) / Secondary (external) / Tertiary (intermediate+final) / Logs / EDS (snapshot)

### Run

```bash
# optional: python -m venv .venv && source .venv/bin/activate
pip install -e .
python Workflow/run_demo.py
