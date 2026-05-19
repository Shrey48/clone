# /Workflow/Test_Workflow/pipeline.py
import os, sys
import pprint

# ----- Put project root on sys.path (works no matter where you run from) -----
THIS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(THIS_DIR, "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

def _debug_paths():
    print("\n[debug] PROJECT_ROOT:", PROJECT_ROOT)
    print("[debug] cwd:", os.getcwd())
    print("[debug] sys.path[0:3]:")
    pprint.pprint(sys.path[:3])
    print("[debug] contents of PROJECT_ROOT:")
    try:
        print(" ", os.listdir(PROJECT_ROOT))
        print("[debug] contents of Code/Agents:")
        print(" ", os.listdir(os.path.join(PROJECT_ROOT, "Code", "Agents")))
    except Exception as e:
        print("  (could not list) ->", e)

# ----- Imports that should succeed if packages are set up -----
try:
    import yaml
except ModuleNotFoundError:
    print("PyYAML not installed. Run:  pip install pyyaml")
    raise

try:
    from Workflow.Engine import seq, brn, agg
except Exception as e:
    print("\n[import-error] Could not import operators (seq/brn/agg) from Workflow.Engine")
    _debug_paths()
    print("Make sure these exist: Workflow/__init__.py, Workflow/Engine/__init__.py, Workflow/Engine/operators/__init__.py")
    raise

try:
    from Code.Agents.test_1 import run as A1   # ingest & preprocess
    from Code.Agents.test_2 import run as A2   # topical classify
    from Code.Agents.test_3 import run as A3   # sentence reconstruction
    from Code.Agents.test_4 import run as A4   # topic ranking
    from Code.Agents.test_5 import run as A5   # consolidation
except Exception as e:
    print("\n[import-error] Could not import one or more agent 'run' functions.")
    _debug_paths()
    print("Check that each folder has __init__.py exporting run(...):")
    print("  Code/Agents/test_1/__init__.py  (defines: run)")
    print("  Code/Agents/test_2/__init__.py  (defines: run)")
    print("  Code/Agents/test_3/__init__.py  (defines: run)")
    print("  Code/Agents/test_4/__init__.py  (defines: run)")
    print("  Code/Agents/test_5/__init__.py  (defines: run)")
    print("If your logic is in agent.py, then __init__.py should do:  from .agent import run")
    raise

CFG_PATH = "./Code/Assets/Resources/Configs/config.yaml"

def load_cfg(path=CFG_PATH):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def main():
    cfg = load_cfg()
    input_glob = cfg["INPUT_PATH"]
    output_dir = cfg["OUTPUT_DIR"]

    # --- seq: test_1 (one-one) ---
    out1 = seq("test_1: ingest & preprocess",
               A1,
               input_glob,
               max_chunk_sentences=cfg.get("MAX_CHUNK_SENTENCES", 3))
    print(f"  -> chunks: {len(out1['chunks'])}")

    # --- seq: test_2 (one-one) ---
    out2 = seq("test_2: topical classify + keywords",
               A2,
               out1,
               max_topics=cfg.get("MAX_TOPICS", 5))
    print(f"  -> topics: {len(out2['topics'])}")

    # --- brn: test_3 & test_4 (one-many) ---
    branches = [
        {
            "name": "test_3: sentence reconstruction",
            "fn": A3,
            "args": (out1, out2),
            "kwargs": {"sentences_per_topic": cfg.get("RECON_SENTENCES_PER_TOPIC", 2)}
        },
        {
            "name": "test_4: topic ranking",
            "fn": A4,
            "args": (out1, out2),
            "kwargs": {}
        }
    ]
    brn_outs = brn("test_2", branches)
    out3 = brn_outs["test_3: sentence reconstruction"]
    out4 = brn_outs["test_4: topic ranking"]
    recon_count = sum(len(x["sentences"]) for x in out3["reconstructions"])
    print(f"  -> reconstructed sentences: {recon_count}")
    print(f"  -> ranking entries: {len(out4['ranking'])}")

    # --- agg: test_5 (many-one) ---
    out5 = agg("test_5: consolidation",
               A5,
               inputs={
                   "ingest_output": out1,
                   "topics_output": out2,
                   "recon_output": out3,
                   "rank_output": out4
               },
               out_dir=output_dir)

    # Artifacts
    print("  -> wrote:", os.path.join(output_dir, "final_passage.txt"))
    print("  -> wrote:", os.path.join(output_dir, "trace.json"))

    # Console preview for class demo
    preview = out5["final_passage"][:220].replace("\n", " ")
    print("\n[preview]", preview + ("..." if len(out5['final_passage']) > 220 else ""))

if __name__ == "__main__":
    main()
