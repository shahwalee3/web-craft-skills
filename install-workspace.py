"""Link every skill in this repository into a skills folder as a folder link (Windows junction).

Usage:  python install-workspace.py <skills-folder>
Example: python install-workspace.py D:\\Workspace\\.claude\\skills

A link means the skill folder stays in this repository: `git pull` here updates the installed
skill too. Existing entries are left alone.
"""
import os
import subprocess
import sys

here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skills")
dest = sys.argv[1]
os.makedirs(dest, exist_ok=True)
for name in sorted(os.listdir(here)):
    src, dst = os.path.join(here, name), os.path.join(dest, name)
    if os.path.exists(dst):
        print("kept   ", dst)
        continue
    subprocess.run(["cmd", "/c", "mklink", "/J", dst, src], check=True, stdout=subprocess.DEVNULL)
    print("linked ", dst)
