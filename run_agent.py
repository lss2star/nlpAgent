"""One-command entry point. Keep API credentials out of command-line arguments."""
from pathlib import Path
import subprocess,sys
if __name__ == '__main__':
    root=Path(__file__).resolve().parent
    raise SystemExit(subprocess.call([sys.executable,str(root/'agent'/'agent.py'),*sys.argv[1:]]))
