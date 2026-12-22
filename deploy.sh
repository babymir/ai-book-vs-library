#!/bin/bash
# 만든 화면(site/ 전체)을 gh-pages 브랜치에 올린다. main 브랜치에는 코드만 둔다.
set -euo pipefail
cd "$(dirname "$0")"
[ -f site/index.html ] || { echo "화면이 없습니다. python3 collect/build.py 를 먼저 돌리세요."; exit 1; }
git fetch -q origin gh-pages
index="$(mktemp -d)/index"                       # 작업 중인 git 상태를 건드리지 않게 따로 쓴다
export GIT_INDEX_FILE="$index"
git_dir="$(git rev-parse --absolute-git-dir)"
(cd site && git --git-dir="$git_dir" --work-tree=. add -A -f . ':!*.DS_Store')
tree="$(git write-tree)"
commit="$(git commit-tree "$tree" -p origin/gh-pages -m "chore: 화면 배포 $(date +%F)")"
git push -q origin "$commit:refs/heads/gh-pages"
echo "배포함: $commit"
