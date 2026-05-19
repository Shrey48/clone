import os, sys, yaml
from pathlib import Path
repo_root = Path(__file__).resolve().parents[2]
if str(repo_root) not in sys.path: sys.path.insert(0, str(repo_root))
from Code.Assets.Tools.io.runfs import RunFS
from Code.Assets.Tools.io.logging_cfg import setup_logging
from Code.Agents.tsae_agent.agent import TSAEAgent
def main():
    setup_logging()
    fs = RunFS(str(repo_root))
    cfg_dir = repo_root / "Code" / "Assets" / "Resources" / "Configs"
    data_cfg = yaml.safe_load((cfg_dir / "data.yaml").read_text())
    model_cfg = yaml.safe_load((cfg_dir / "model.yaml").read_text())
    train_cfg = yaml.safe_load((cfg_dir / "training.yaml").read_text())
    agent = TSAEAgent(fs)
    export = agent.train(csv_path=data_cfg["csv_path"], feature_cols=data_cfg["feature_cols"], label_col=data_cfg["label_col"], model_cfg=model_cfg, train_cfg=train_cfg)
    print("Exported:", export)
if __name__ == "__main__": main()
