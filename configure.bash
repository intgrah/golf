#!/usr/bin/env bash

alias t='python -m testing.main'
alias s='python -m show'
alias c='python -m cat'
alias p='python -m push'
alias n='python name.py'

echo "t -> python -m testing.main"
echo "s -> python -m show"
echo "c -> python -m cat"
echo "p -> git add solutions/task<task>.py; git commit -m 'Task <task>: <auto-counted bytes> bytes'; git push"
echo "n -> python name.py"

echo "uv venv -c"
uv venv -c
echo "source .venv/bin/activate"
source .venv/bin/activate
echo "uv sync"
uv sync
