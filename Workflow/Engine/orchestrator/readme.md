# Orchestrator

## Overview

This directory contains the updated orchestration engine implementation that integrates with the agent registry system. The orchestrator currently functions as a **hybrid orchestrator** and will eventually be incorporated into the broader agent handler framework.

## Purpose

The orchestrator is responsible for:
- Retrieving agent configurations from the agent registry
- Coordinating agent execution and workflow orchestration
- Generating consolidated RDF (Resource Description Framework) triple outputs
- Managing timestamp-based logging of orchestration results

## Key Components

### Files

- **`hybrid.py`** - The main orchestrator implementation that executes the hybrid orchestration workflow
- **`test_registry.json`** - Example agent registry configuration file for testing and reference

### Outputs

The orchestrator generates timestamped RDF triple outputs that are consolidated and saved to text files for tracking and analysis.

## Future Development

This orchestrator is part of a larger agent handler system and will be further integrated as the architecture evolves.