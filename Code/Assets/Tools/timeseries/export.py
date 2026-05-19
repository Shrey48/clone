from ..core.stage import Stage
from ...Resources.Schemas.artifacts import PredictionsBatch, EvalReport, TrainedModel, ExportPaths
from ..io.runfs import RunFS
import csv, torch
class ExportRunArtifacts(Stage[TrainedModel, ExportPaths]):
    def __init__(self): super().__init__("export", TrainedModel, ExportPaths)
    def run(self, inp: TrainedModel, **kwargs) -> ExportPaths:
        fs: RunFS = kwargs.get("fs"); preds: PredictionsBatch = kwargs.get("preds"); metrics: EvalReport = kwargs.get("metrics")
        if fs is None: raise ValueError("RunFS (fs) is required")
        # Save model weights
        weights_pth = str((fs.tertiary / "tsae_model.pth").resolve())
        model = getattr(inp, "_torch_model", None)
        if model is not None: torch.save(model.state_dict(), weights_pth)
        # Save predictions
        preds_csv = str((fs.tertiary / "tsae_predictions.csv").resolve())
        with open(preds_csv,"w",newline="") as f:
            w=csv.writer(f); w.writerow(["y_true_load1","y_true_load2","y_true_state","y_pred_load1","y_pred_load2","y_pred_state_float","y_pred_state_int"])
            for t,p,s in zip(preds.y_true, preds.y_pred, preds.y_pred_state_int):
                w.writerow([t[0],t[1],int(round(t[2])),p[0],p[1],p[2],s])
        # Save metrics
        metrics_json = fs.write_json("tertiary","tsae_metrics", metrics.to_dict())
        return ExportPaths(preds_csv=preds_csv, weights_pth=weights_pth, metrics_json=metrics_json)
