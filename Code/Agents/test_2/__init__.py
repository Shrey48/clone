from ...Assets.Tools.topic_clusterer import run as cluster

def run(ingest_output: dict, max_topics: int = 5) -> dict:
    topics = cluster(ingest_output["chunks"], max_topics=max_topics)
    return {"doc_id": ingest_output["doc_id"], "topics": topics}
