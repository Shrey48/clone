from ...Assets.Tools.graph_builder import run as build_graph
from ...Assets.Tools.rank_scorer import run as score

def run(ingest_output: dict, topics_output: dict) -> dict:
    graph = build_graph(ingest_output["chunks"], topics_output["topics"])
    ranking = score(graph, topics_output["topics"])
    return {"doc_id": ingest_output["doc_id"], "ranking": ranking}
