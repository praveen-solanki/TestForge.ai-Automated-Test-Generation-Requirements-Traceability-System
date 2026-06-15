#!/bin/bash

HOOK_DIR=".git/hooks"
HOOK_FILE="unified_kg/hooks/pre-commit"

if [ ! -d ".git" ]; then
    echo "Error: Not a git repository."
    exit 1
fi

cp "$HOOK_FILE" "$HOOK_DIR/pre-commit"
chmod +x "$HOOK_DIR/pre-commit"

echo "Unified KG pre-commit hook installed."
