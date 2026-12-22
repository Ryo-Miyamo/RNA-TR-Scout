"""Replay primary-interval structure from an existing report or run the examples."""
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
    from rnatr_scout._measure.repeat_structure.structure import main
    main()
