from ..core.stage import Stage
from ...Resources.Schemas.artifacts import FrameWithTargets, TrainSplit, UntrainedModel, TrainConfig, TrainedModel
from typing import List
import torch, torch.nn as nn, torch.optim as optim
class _MLP(nn.Module):
    def __init__(self, in_dim:int, hidden:int, out_dim:int):
        super().__init__(); self.net=nn.Sequential(nn.Linear(in_dim,hidden), nn.ReLU(), nn.Linear(hidden,out_dim))
    def forward(self,x): return self.net(x)
class TrainModel(Stage[FrameWithTargets, TrainedModel]):
    def __init__(self): super().__init__("train_model", FrameWithTargets, TrainedModel)
    def run(self, inp: FrameWithTargets, **kwargs) -> TrainedModel:
        split: TrainSplit = kwargs.get("split")
        untrained: UntrainedModel = kwargs.get("untrained")
        tcfg: TrainConfig = kwargs.get("train_config", TrainConfig())
        if not split or not untrained: raise ValueError("split and untrained required")
        device=torch.device("cpu")
        X=torch.tensor(inp.X,dtype=torch.float32,device=device); Y=torch.tensor(inp.y_next,dtype=torch.float32,device=device)
        model=_MLP(int(untrained.params["in_dim"]), int(untrained.params["hidden"]), int(untrained.params["out_dim"])).to(device)
        crit=nn.MSELoss(); opt=optim.Adam(model.parameters(), lr=float(tcfg.lr))
        def loop(indices: List[int], train: bool)->float:
            total=0.0; cnt=0
            for i in indices:
                x=X[i:i+1]; y=Y[i:i+1]
                if train: opt.zero_grad()
                yhat=model(x); loss=crit(yhat,y)
                if train: loss.backward(); opt.step()
                total+=float(loss.item()); cnt+=1
            return total/max(cnt,1)
        best=float("inf"); curve=[]
        for _ in range(int(tcfg.epochs)):
            _=loop(split.train_idx,True); v=loop(split.valid_idx,False); curve.append(v); best=min(best,v)
        tm=TrainedModel(arch="mlp", params=untrained.params); tm._torch_model=model; tm._loss_curve=curve; tm._best_val=best
        return tm
