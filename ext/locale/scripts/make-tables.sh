#!/bin/sh
# ext/locale/scripts/make-tables.sh <folder>
# Writes all data of the package anew, from the folder
# of fetch-cldr.sh. Run from the root. It needs
# Python and a C++ compiler, and takes ten seconds.
set -e
D=$(realpath "${1:?usage: make-tables.sh <folder>}")
P=ext/locale
S=$D/icu/source
g++ -std=c++17 -O1 -DU_I18N_IMPLEMENTATION \
  -I"$S/common" -I"$S/i18n" -o "$D/export" \
  $P/scripts/sorting_export.cpp \
  -L"$S/lib" -licui18n -licuuc -licudata
# the variants have an order of their own
LD_LIBRARY_PATH=$S/lib "$D/export" \
  "$S/data/in/coll/ucadata-implicithan.icu" \
  $(ls $P/data/languages | sed 's/\.txt$//') \
  fr-CA kk-Arab fa-AF de-AT bs-Cyrl zh-Hant sr-Latn \
  > "$D/export.txt"
python3 -I $P/scripts/sorting_tables.py "$D/export.txt"
python3 -I $P/scripts/case_tables.py "$S/data/unidata"
# last, since it names the files of the others
python3 -I $P/scripts/locale_tables.py "$D/json"
