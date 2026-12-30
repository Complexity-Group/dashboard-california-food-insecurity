#!/bin/bash
# Download ACS 1-year B25070 inputs from www2.census.gov into raw/
set -u
B=https://www2.census.gov/programs-surveys/acs/summary_file; R=${1:-raw}; mkdir -p $R
g(){ [ -s "$R/$2" ] || curl -sf -m 300 --retry 3 -o "$R/$2" "$B/$1" || echo "FAIL $1"; }
g 2006/documentation/merge_5_6_final.xls lk2006.xls
g 2005/documentation/Chapter_5_tables_summary_list.xls lk2005.xls
g 2007/documentation/1_year/merge_5_6_final.xls lk2007.xls
g 2008/documentation/1_year/user_tools/merge_5_6.xls lk2008.xls
g 2009/documentation/1_year/user_tools/merge_5_6.xls lk2009.xls
for y in 2010 2011 2012; do g $y/documentation/1_year/user_tools/Sequence_Number_and_Table_Number_Lookup.txt lk$y.txt; done
for y in $(seq 2013 2019); do g $y/documentation/user_tools/ACS_1yr_Seq_Table_Number_Lookup.txt lk$y.txt; done
for y in 2021 2022 2023 2024 2025; do g $y/table-based-SF/data/1YRData/acsdt1y$y-b25070.dat t1_$y.dat; done
for y in 2021 2022 2023 2024; do g $y/table-based-SF/data/5YRData/acsdt5y$y-b25070.dat t5_$y.dat; done
# sequence-based years: B25070 sequence number per year (from the lookup files)
s(){ # year seq
 y=$1; q=$(printf %04d $2); for st in California:CA:ca UnitedStates:US:us; do IFS=: read L U l <<<"$st"
 case $y in
  2005) [ $l = us ] && d=2005/data/0UnitedStates || d=2005/data/California; f=${l}000$q.2005-1yr.zip;;
  2006) d=2006/data/$L; f=20061$l${q}000.zip;;
  2007|2008) d=$y/data/1_year/$L; f=${y}1$l${q}000.zip;;
  2009) d=2009/data/1_year_seq_by_state/$U; f=20091$l${q}000.zip;;
  *) d=$y/data/1_year_seq_by_state/$L; f=${y}1$l${q}000.zip;; esac
 g $d/$f seq_${y}_$l.zip
 [ $y -gt 2005 ] && g $d/g${y}1$l.txt geo_${y}_$l.txt || g $d/${l}geo.2005-1yr geo_2005_$l.txt
 done; }
s 2005 130; s 2006 129; s 2007 134; s 2008 138; s 2009 148; s 2010 148
for y in $(seq 2011 2019); do s $y $(grep -a -m1 -E ',"?B25070"?,' $R/lk$y.txt | tr -d '"' | cut -d, -f3 | sed 's/^0*//'); done
# non-overlapping 5-year windows for the small counties (2005-09, 2010-14, 2015-19; 2020-24 is t5_2024)
g 2009/documentation/5_year/user_tools/Sequence_Number_and_Table_Number_Lookup.txt lk5_2009.txt
for y in 2014 2019; do g $y/documentation/user_tools/ACS_5yr_Seq_Table_Number_Lookup.txt lk5_$y.txt; done
for y in 2009 2014 2019; do
 q=$(printf %04d $((10#$(grep -a -m1 -E ',"?B25070"?,' $R/lk5_$y.txt | tr -d '"' | cut -d, -f3 | tr -d ' ')))) 
 d=$y/data/5_year_seq_by_state/California/All_Geographies_Not_Tracts_Block_Groups
 g $d/${y}5ca${q}000.zip seq5_${y}_ca.zip; g $d/g${y}5ca.txt geo5_${y}_ca.txt
done
