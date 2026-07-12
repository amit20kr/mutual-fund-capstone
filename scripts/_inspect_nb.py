import json, sys

nb = json.load(open(r"notebooks/04_performance_analytics.ipynb", encoding="utf-8"))
print(f"Cells: {len(nb['cells'])}")
for i, c in enumerate(nb["cells"]):
    src = "".join(c["source"]) if isinstance(c["source"], list) else c["source"]
    preview = src.replace("\n", " | ")[:150]
    print(f"  [{i:2d}] {c['cell_type']:8s}: {preview}")
