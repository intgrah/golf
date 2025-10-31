#!/usr/bin/env fish

function t --wraps='python -m testing.main'
    python -m testing.main $argv
end

function s --wraps='python -m show'
    python -m show $argv
end

function c --wraps='python -m cat'
    python -m cat $argv
end

function p --wraps='python -m push'
    python -m push $argv
end

function n --wraps='python name.py'
    python name.py $argv
end

echo "t -> python -m testing.main"
echo "s -> python -m show"
echo "c -> python -m cat"
echo "p -> git add solutions/task<task>.py; git commit -m 'Task <task>: <auto-counted bytes> bytes'; git push"
echo "n -> python name.py"

echo "uv venv -c"
uv venv -c
echo "source .venv/bin/activate.fish"
source .venv/bin/activate.fish
echo "uv sync"
uv sync
