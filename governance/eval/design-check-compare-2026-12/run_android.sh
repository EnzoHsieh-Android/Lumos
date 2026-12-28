#!/bin/zsh
# 用法: run_android.sh <工作資料夾> <畫面程式資料夾> <證據輸出> <標準圖資料夾> <裁圖清單> <版本逗號分隔> <情境逗號分隔> <table|crop|both> [情境:按鈕]
# 一次只有一個建置(靠鎖排隊)。沒有設時限,由呼叫的人給;只在 macOS 跑過。
set -e
: ${JAVA_HOME:?請先指到 Java 17(試驗用的是 JBR 17.0.14)}
G=$(ls ~/.gradle/wrapper/dists/gradle-8.13-bin/*/gradle-8.13/bin/gradle)
cd $1/android
lockf -k /tmp/lab58.lock nice $G --offline --no-daemon --max-workers=2 -q :app:testDebugUnitTest --tests lab.CollectTest -PappDir=$2 -Pout=$3 -Pgolden=$4 -Pcrops=$5 -Pcases=$6 -Pstates=$7 -Pmode=$8 -Ptap=${9:-}
