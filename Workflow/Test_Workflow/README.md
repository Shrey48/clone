# Test Workflow

This is an example workflow that operates both sequential and branch operations under one pipeline. 

This involves 5 agents test_1 to test_5 arranged as 1 --> 2 --> [3,4] --> 5 with seq between 1,2 ; brn between 2 and 3,4 and then agg between 3,4 and 5.

How to run


Put at least one .txt article in ./Data/Primary/.

Code/Assets/Resources/Configs/config.yaml is the path fixer for this input stream :

INPUT_PATH: "./Data/Primary/*.txt"

OUTPUT_DIR: "./Data/Outputs"

(Optional) Run contract tests:

python Workflow/Engine/tests/test_operators.py


Run the workflow:

python Workflow/Test_Workflow/pipeline.py


You’ll get Data/Outputs/final_passage.txt and Data/Outputs/trace.json, plus a console preview.