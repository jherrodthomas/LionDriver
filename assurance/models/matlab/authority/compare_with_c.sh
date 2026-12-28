#!/bin/bash
# Run in Ubuntu: compare_with_c.sh <LionDriver checkout> <output program>. Extra compiler flags in $EXTRA.
set -e
gcc -std=gnu11 -O1 -Wall -Wno-pointer-to-int-cast -Wno-parentheses -fsanitize=undefined -fno-sanitize-recover=undefined \
  -DALLOW_DEBUG -DLIONDRIVER_REFERENCE -I "$1/opendbc_repo" -I "$1/panda" "$(dirname "$0")/compare_with_c.c" -o "$2"
