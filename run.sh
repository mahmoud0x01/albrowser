#!/bin/bash
pkill -f "python3 main.py" || true
python3 main.py &
