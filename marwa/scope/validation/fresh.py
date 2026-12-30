"""Run the unchanged three-stage GPU procedure with the second sealed sheet."""
from pathlib import Path
from unittest.mock import patch

from .. import fresh

HERE = Path(__file__).parent
SEAL = "93c98550b8b4c36b6faea02c82c9d4c2faaf80dc3fafc6c7aa9652287f184ddf"


def main():
    with patch.object(fresh, "HERE", HERE), patch.object(fresh, "SEAL", SEAL):
        fresh.main()


if __name__ == "__main__":
    main()
