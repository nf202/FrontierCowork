"""Trusted isolated Python entrypoint; no site or candidate module discovery."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
if not sys.flags.isolated or not sys.flags.no_site:raise RuntimeError('launch with python3 -I -S')
sys.path.insert(0,str(Path(__file__).resolve().parent))
from runner import main
if __name__=='__main__':main()
