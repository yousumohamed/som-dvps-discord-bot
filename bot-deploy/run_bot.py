import os
import sys

# Add current directory to path
sys.path.insert(0, os.getcwd())

from bot.main import main

if __name__ == "__main__":
    main()
