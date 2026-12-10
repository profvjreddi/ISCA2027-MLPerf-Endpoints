"""Write submission/abstract_hotcrp.txt from sections/abstract.tex, expanding \\val{key} from
artifact/numbers/numbers.tex, so the HotCRP abstract always matches the paper. Run from the paper folder."""
import re, pathlib
vals = {k: v.replace("{,}", ",") for k, v in re.findall(r"\\defval\{([^}]*)\}\{((?:[^{}]|\{[^{}]*\})*)\}", pathlib.Path("artifact/numbers/numbers.tex").read_text())}
src = pathlib.Path("sections/abstract.tex").read_text()
body = src[src.index("\\begin{abstract}") + len("\\begin{abstract}"):src.index("\\end{abstract}")]
body = "\n".join(l for l in body.splitlines() if not l.lstrip().startswith("%"))
body = re.sub(r"\\val\{([^}]*)\}", lambda m: vals[m.group(1)], body)
# Benchmark-name macros from main.tex print as plain text in the HotCRP abstract.
names = {"MLPerfInference": "MLPerf Inference", "MLPerfEndpoints": "MLPerf Endpoints", "Inference": "Inference", "Endpoints": "Endpoints"}
body = re.sub(r"\\(MLPerfInference|MLPerfEndpoints|Inference|Endpoints)(?![A-Za-z])(\{\})?", lambda m: names[m.group(1)], body)
body = body.replace("\\%", "%").replace("~", " ").replace("$\\times$", "x").replace("\\times", "x")
body = re.sub(r"\\[a-zA-Z]+\{([^}]*)\}", r"\1", body)
assert "\\" not in body, body[body.index("\\") - 40: body.index("\\") + 40]
out = re.sub(r"\s+", " ", body).strip()
pathlib.Path("submission/abstract_hotcrp.txt").write_text(out + "\n")
print(len(out.split()), "words")
