#!/bin/sh
# Upload only after the user signs in and selects the intended repository.
set -eu
if ! command -v gh >/dev/null 2>&1; then
  echo "GitHub CLI gh is required. Connect GitHub or install gh and run gh auth login."
  exit 1
fi
if [ "$#" -ne 1 ]; then
  echo "Usage: sh tools/publish_github.sh OWNER/REPOSITORY"
  exit 1
fi
gh auth status
git init
git add .
git commit -m "Add documented Lean meta-critique agent and experiment evidence"
# Do not create or change repository visibility implicitly.
gh repo view "$1" >/dev/null
git remote add origin "https://github.com/$1.git"
git push -u origin HEAD:main
echo "https://github.com/$1"
