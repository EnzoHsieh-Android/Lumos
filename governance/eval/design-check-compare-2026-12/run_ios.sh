#!/bin/zsh
# 用法: run_ios.sh <iOS 工作資料夾> <模擬器編號> <證據輸出> <對照表> <版本逗號分隔> <情境逗號分隔> [情境:按鈕]
# 一個版本一段,每段之前負載高於 60 就等。沒跑成的留給 evaluate.py 擋,不在這裡重試。沒有設時限,由呼叫的人給;只在 macOS 跑過。
here=${0:a:h}
export TEST_RUNNER_LAB_OUT=$3 TEST_RUNNER_LAB_TABLE=$4 TEST_RUNNER_LAB_STATES=$6 TEST_RUNNER_LAB_TAP=${7:-}
X=$(ls $1/build/dd/Build/Products/*.xctestrun | head -1)
for c in ${(s:,:)5}; do
  while (( $(sysctl -n vm.loadavg | awk '{print $2}') > 60 )); do sleep 20; done
  a=$(date +%s); TEST_RUNNER_LAB_CASES=$c lockf -k /tmp/lab58.lock nice xcodebuild test-without-building -xctestrun $X -destination "id=$2" -parallel-testing-enabled NO > $3-$c.log 2>&1
  echo "$c rc $? $(( $(date +%s) - a )) 秒 負載 $(sysctl -n vm.loadavg | awk '{print $2}')"
done
