n=$1; r=$2; d="$PWD/r/f${n}_$r"; rm -rf "$d"; mkdir -p "$d"; for i in 1 2 3 4 5 6; do echo "test $i" > "$d/old_$i.txt"; done
timeout 40 ./hands.exe "$(cygpath -w "$d")" "$(cygpath -w "$PWD/r/log${n}_$r.txt")" $n > "r/out${n}_$r.txt" 2>&1
echo "test $n run $r: $(grep -hE 'RESULT' r/log${n}_$r.txt | sed 's/.*RESULT [0-9]* *//') $(grep -h TIMEOUT r/out${n}_$r.txt) $(grep -h CRASH r/log${n}_$r.txt)" >> r/summary.txt
