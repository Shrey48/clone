from ..core.stage import Stage
from ...Resources.Schemas.artifacts import ModelConfig, UntrainedModel
class BuildMLP(Stage[ModelConfig, UntrainedModel]):
    def __init__(self): super().__init__("build_model", ModelConfig, UntrainedModel)
    def run(self, inp: ModelConfig, **kwargs) -> UntrainedModel:
        return UntrainedModel(arch="mlp", params={"in_dim":inp.in_dim,"hidden":inp.hidden,"out_dim":inp.out_dim,"activation":inp.activation})
