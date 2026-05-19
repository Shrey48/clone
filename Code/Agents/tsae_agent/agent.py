from typing import Dict, Any
from ...Assets.Tools.io.runfs import RunFS
from ...Assets.Resources.Schemas.artifacts import (
    RawFrame, ModelConfig, TrainConfig, TrainedModel, PredictionsBatch, EvalReport, ExportPaths
)
from ...Assets.Tools.timeseries.load_csv import LoadCSV
from ...Assets.Tools.timeseries.select_columns import SelectColumns
from ...Assets.Tools.timeseries.impute_encode import ImputeAndEncode
from ...Assets.Tools.timeseries.build_targets import BuildTargets
from ...Assets.Tools.timeseries.split import TrainValidSplit
from ...Assets.Tools.timeseries.build_model import BuildMLP
from ...Assets.Tools.timeseries.train import TrainModel
from ...Assets.Tools.timeseries.infer import PredictOnValid
from ...Assets.Tools.timeseries.evaluate import EvaluatePredictions
from ...Assets.Tools.timeseries.export import ExportRunArtifacts

class TSAEAgent:
    def __init__(self, fs: RunFS): self.fs = fs
    def train(self, *, csv_path: str, feature_cols, label_col, model_cfg: Dict[str, Any], train_cfg: Dict[str, Any]) -> ExportPaths:
        raw = LoadCSV().run(RawFrame(), csv_path=csv_path)
        selected = SelectColumns().run(raw, feature_cols=feature_cols, label_col=label_col)
        encoded = ImputeAndEncode().run(selected)
        with_targets = BuildTargets().run(encoded)
        split = TrainValidSplit().run(with_targets, train_ratio=train_cfg.get("train_ratio",0.8), shuffle=train_cfg.get("shuffle",False), seed=train_cfg.get("seed",42))
        untrained = BuildMLP().run(ModelConfig(**model_cfg))
        trained = TrainModel().run(with_targets, split=split, untrained=untrained, train_config=TrainConfig(**{k:v for k,v in train_cfg.items() if k in {"epochs","batch_size","lr","seed","shuffle"}}))
        preds = PredictOnValid().run(with_targets, split=split, trained=trained)
        metrics = EvaluatePredictions().run(preds)
        export = ExportRunArtifacts().run(trained, fs=self.fs, preds=preds, metrics=metrics)
        return export
