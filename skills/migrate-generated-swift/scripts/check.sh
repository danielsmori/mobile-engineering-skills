#!/bin/bash
# Compare standalone generated Swift source under two language modes.
set -eu
if [[ $# -eq 0 ]]; then echo "Pass standalone Swift source files" >&2; exit 2; fi
for source in "$@"; do
  [[ "$source" != -* && "$source" == *.swift && -f "$source" ]] || exit 2
done
result=0
for mode in 5 6; do
  echo "Swift $mode"
  if xcrun swiftc -parse-as-library -typecheck -strict-concurrency=complete -swift-version "$mode" "$@"; then
    echo "PASS $mode"
  else
    echo "FAIL $mode"
    result=1
  fi
done
exit "$result"
