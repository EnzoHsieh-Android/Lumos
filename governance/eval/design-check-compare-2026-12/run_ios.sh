#!/bin/zsh
# 用法: run_ios.sh <iOS 工作資料夾> <模擬器編號> <證據輸出> <對照表> <版本逗號分隔> <情境逗號分隔> [情境:按鈕]
# 一個版本一段,每段之前負載高於 60 就等。有版本沒跑成就回失敗碼,不在這裡重試;缺的那幾格 evaluate.py 也會擋。沒有設時限,由呼叫的人給;只在 macOS 跑過。
here=${0:a:h}
export TEST_RUNNER_LAB_OUT=$3 TEST_RUNNER_LAB_TABLE=$4 TEST_RUNNER_LAB_STATES=$6 TEST_RUNNER_LAB_TAP=${7:-}
[[ "$(python3.14 $here/seal.py print $1/App $1/UITests)" == "$(cat $1/built.sha)" ]] || { echo "畫面程式改過還沒重新建置,先跑 build_ios.sh"; exit 1; }
python3.14 $here/seal.py same-input $3 $1/built.sha $4 "tap=${7:-}" || exit 1
bad=0
X=$(ls $1/build/dd/Build/Products/*.xctestrun | head -1)
for c in ${(s:,:)5}; do
  while (( $(sysctl -n vm.loadavg | awk '{print $2}') > 60 )); do sleep 20; done
  a=$(date +%s); TEST_RUNNER_LAB_CASES=$c lockf -k /tmp/lab58.lock nice xcodebuild test-without-building -xctestrun $X -destination "id=$2" -parallel-testing-enabled NO > $3-$c.log 2>&1
  r=$?; (( r )) && bad=1
  echo "$c rc $r $(( $(date +%s) - a )) 秒 負載 $(sysctl -n vm.loadavg | awk '{print $2}')"
done
exit $bad
