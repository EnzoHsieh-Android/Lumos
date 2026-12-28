#!/bin/zsh
# 用法: run_android.sh <工作資料夾> <畫面程式資料夾> <證據輸出> <標準圖資料夾> <裁圖清單> <版本逗號分隔> <情境逗號分隔> <table|crop|both> [情境:按鈕]
# 負載高於 60 就等;一次只有一個建置。
set -e
export JAVA_HOME=/Users/enzo/Library/Java/JavaVirtualMachines/jbr-17.0.14/Contents/Home
G=$(ls ~/.gradle/wrapper/dists/gradle-8.13-bin/*/gradle-8.13/bin/gradle)
while (( $(sysctl -n vm.loadavg | awk '{print $2}') > 60 )); do sleep 15; done
cd $1/android
lockf -k /tmp/lab58.lock nice $G --offline --no-daemon --max-workers=2 -q :app:testDebugUnitTest --tests lab.CollectTest -PappDir=$2 -Pout=$3 -Pgolden=$4 -Pcrops=$5 -Pcases=$6 -Pstates=$7 -Pmode=$8 -Ptap=${9:-}
