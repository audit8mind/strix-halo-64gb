#!/bin/sh
# Inside the build container. The full Gufo test configuration requires OpenSSL headers.
set -eu
. /work/env.sh
S=/work/gufo-src
B=/work/gufo-build
O=/work/constraint-test
mkdir -p "$O"
printf '#define GUFO_LLAMA_TOOL_GRAMMAR_GOLDENS "%s/tests/fixtures/llama_cpp_tool_grammar.json"\n#define GUFO_JSON_CONSTRAINT_GRAMMARS "%s/tests/fixtures/json_constraint_grammars.json"\n' "$S" "$S" > "$O/defs.hpp"
cd "$B"
"$CXX" -O1 -std=c++20 -I"$S" -I"$S/include" -I"$B" -I"$B/generated" -include "$O/defs.hpp" \
    -c "$S/tests/runtime/constraint/json_constraint_test.cpp" -o "$O/test.o"
# The pinned Ninja graph supplies dependency order and library paths.
libs=$("$NINJA" -C "$B" -t commands gufo | tail -1 | tr ' ' '\n' | \
    grep -E '^(-l|-L|-Wl,|.*\.a$|.*\.so[.0-9]*$|-fopenmp|-pthread)' | grep -v 'CMakeFiles')
"$(dirname "$HIPCC")/clang++" --hip-link "$O/test.o" $libs -o "$O/check"
"$O/check"
