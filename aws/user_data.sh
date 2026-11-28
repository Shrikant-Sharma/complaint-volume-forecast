#!/bin/bash
# Runs once when the instance starts: one weekly run, printed to the console log, then power off.
# The instance is launched to terminate on shutdown, so nothing is left running.
set -x
REPO_URL="__REPO_URL__"
(
  set -e
  dnf -y install git python3.11 python3.11-pip
  cd /home/ec2-user
  git clone --depth 1 "$REPO_URL" project
  cd project
  python3.11 -m venv .venv
  .venv/bin/pip install --quiet -r requirements.txt
  echo "=== WEEKLY RUN START ==="
  .venv/bin/python 05_weekly_run.py
  echo "=== LATEST ==="
  cat results/latest.md
  echo "=== WEEKLY RUN END ==="
) || echo "=== WEEKLY RUN FAILED ==="
shutdown -h now
