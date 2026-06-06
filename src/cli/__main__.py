"""Enable python -m src.cli invocation."""
import sys
from src.cli.app import main

sys.exit(main())
