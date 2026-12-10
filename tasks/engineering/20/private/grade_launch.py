"""Private evaluator bootstrap: isolated interpreter and fixed trusted imports."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
if not sys.flags.isolated or not sys.flags.no_site:raise RuntimeError('use absolute python3 -I -S')
sys.path.insert(0,str(Path(__file__).resolve().parent))
from evaluate import main
if __name__=='__main__':raise SystemExit(main())
