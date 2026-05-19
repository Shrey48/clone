from dataclasses import dataclass
from typing import List, Dict, Optional
from ...Tools.core.artifact import Artifact
@dataclass
class RawFrame(Artifact):
    rows: List[Dict] = None
@dataclass
class FrameSelected(Artifact):
    X: List[List[float]] = None; y_raw: List[float] = None
@dataclass
class LabelMap(Artifact):
    to_int: Dict[str, int] = None; to_str: Dict[int, str] = None
@dataclass
class FrameEncoded(Artifact):
    X: List[List[float]] = None; y_num: List[float] = None; label_map: Optional[LabelMap] = None
@dataclass
class FrameWithTargets(Artifact):
    X: List[List[float]] = None; y_next: List[List[float]] = None
@dataclass
class TrainSplit(Artifact):
    train_idx: List[int] = None; valid_idx: List[int] = None
@dataclass
class ModelConfig(Artifact):
    in_dim: int = 3; hidden: int = 32; out_dim: int = 3; activation: str = "relu"
@dataclass
class TrainConfig(Artifact):
    epochs: int = 50; batch_size: int = 1; lr: float = 1e-3; seed: int = 42; shuffle: bool = False
@dataclass
class UntrainedModel(Artifact):
    arch: str = "mlp"; params: Dict = None
@dataclass
class TrainedModel(Artifact):
    arch: str = "mlp"; state_dict_path: Optional[str] = None; params: Dict = None
@dataclass
class PredictionsBatch(Artifact):
    y_true: List[List[float]] = None; y_pred: List[List[float]] = None; y_pred_state_int: List[int] = None
@dataclass
class EvalReport(Artifact):
    mse: Dict[str, float] = None; mae: Dict[str, float] = None; cls_report: Dict = None
@dataclass
class ExportPaths(Artifact):
    preds_csv: Optional[str] = None; weights_pth: Optional[str] = None; metrics_json: Optional[str] = None
