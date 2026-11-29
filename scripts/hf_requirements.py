"""Print the backend's direct dependencies (with ranges) as requirements.txt lines.

The Hugging Face Space installs gradio and its extras next to our app; exact lockfile pins
(e.g. pydantic) conflict with them, ranges let pip resolve both.
"""
import sys
import tomllib

deps = tomllib.load(open(sys.argv[1], "rb"))["project"]["dependencies"]
print("\n".join("nh3>=0.3" if d.startswith("nh3") else d for d in deps))
