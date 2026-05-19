TSAE (Time-Series AutoEncoder) — OrgStyle Implementation
========================================================
Mirrors your original next-step predictor: 3→hidden→3 MLP, MSE, rounded state.
Run:
  export PYTHONPATH=$PYTHONPATH:$(pwd)
  python run.py
Edit configs in Code/Assets/Resources/Configs/*.yaml
Outputs in Data/Tertiary/: ts ae_model.pth, ts ae_predictions.csv, ts ae_metrics.*.json
