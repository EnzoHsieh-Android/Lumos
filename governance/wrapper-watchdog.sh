#!/bin/bash
# 每日治理 wrapper 的看門狗:讀它的健康狀態檔,逾期或有步驟失敗就出聲。
#
# ★為什麼要獨立一支★(2026-09-07 全 repo 審視 #18,設計審 r1 兩席判 blocker):
# 9/5 那次 wrapper 跑到第二步就死了、後三步全沒跑、整天沒人發現——因為
# ①它不管發生什麼都回 0 ②沒有任何東西在讀它印的東西。
# 而圖譜裡同一週剛好記過一條教訓:「監看的東西和被監看的東西同命」。
# 所以告警器不能住在 wrapper 裡,也不能只靠「有人跑健檢時順便看到」
# ——那正是這個 repo 前科事故失敗過的做法(一條軟提醒響了 46 天、18,283 次沒人發現)。
#
# 這支只做三件事:讀健康檔 → 判斷 → 有事說出去。不改任何東西。
set -uo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HEALTH="$DIR/.daily-governance-health.json"
STATE="$DIR/.wrapper-watchdog-state"      # 上次喊過什麼(邊緣觸發用;不進版控)
LOCK_STATE="$DIR/.wrapper-watchdog-lock-state"   # 自己的鎖上次喊過什麼(不跟上面那格共用,免得互相蓋掉;不進版控)
LOG="$DIR/logs/wrapper-watchdog.log"
ts() { date '+%Y-%m-%d %H:%M:%S'; }

# 逾期門檻:排程是每天一次,給到 36 小時(睡過一天還有機會補)。
STALE_SEC=$(( 36 * 3600 ))
# ★「機器醒著多久」要問「上次從睡眠醒來」,不是「開機多久」★
# (設計審 r2 通才席判 blocker,實測:這台閉蓋 Mac 開機 59 天沒重開過,
#  「開機超過兩小時」永遠成立,那個條件從第一天就是空的、而且不會有任何錯誤訊息)。
# 真實紀錄裡有過一次 129 小時的合法空窗(長假),這條就是為了不在那種時候誤報。
AWAKE_MIN_SEC=$(( 2 * 3600 ))

awake_sec() {
  # macOS:kern.waketime 給「上次真正從睡眠醒來」的時間。拿不到就失敗,呼叫端當「不確定」處理。
  # ★第一版用 sed 's/.*sec = \([0-9]*\).*/\1/' 剖,抓到的是 usec 不是 sec★
  #   ——`.*` 貪婪會吃到最後一個「sec = 」,而輸出長這樣:
  #     { sec = 1788609050, usec = 942190 } Sat Sep  5 19:50:50 2026
  #   真的用下去就是拿微秒當秒數,結果永遠判成「剛醒來」→ 這條防護永遠不喊,而且不會報錯。
  #   改用 python 明確抓第一個 `sec = `,不靠貪婪比對。
  local wt
  wt="$(python3 -c "
import subprocess,re,sys
o=subprocess.run(['sysctl','-n','kern.waketime'],capture_output=True,text=True).stdout
m=re.search(r'\bsec = (\d+)',o)
sys.stdout.write(m.group(1) if m else '')" 2>/dev/null || echo '')"
  [ -z "$wt" ] && return 1
  echo $(( $(date +%s) - wt ))
}

# ★話要講到有人聽得到的地方★(2026-09-07 代碼審 r1 外家否決席判 blocker,說得對):
# 第一版只 echo 一行 + 追加一個本機紀錄檔,而 launchd 又把 stdout 導進另一個檔案
# ——完整重現了它想防的那件事:「沒有任何東西在讀它印的東西」。
# 所以現在走三條:
#   ①桌面通知:不需要任何人記得去開檔案,狀態一變就跳出來。
#     是這三條裡唯一「不靠人主動查」的,也是這支存在的理由。
#   ②這支自己的紀錄檔:留時間序,事後要回頭查哪天開始壞的靠它。
#   ③健檢的 [A1] 段:那段直接讀同一份健康檔,`lumos doctor` 一跑就看得到,並且接得上治理帳。
# ★三條裡①②住在 launchd,③住在 Claude Code 的收工健檢——後者才是真正的獨立失敗域★
#   (第一版計劃寫「再開一支 launchd job 就是獨立失敗域」,那句話是錯的:
#    兩支 launchd job 共用同一個 launchd、同一個使用者 session、同一顆磁碟)。
# 通知走兩條,前面那條有就用前面那條:
#   ①`~/Library/Application Support/Lumos/LumosWatchdog.app`——安裝腳本建的最小 app,
#     有 Lumos 自己的圖示。★osascript 直接發的通知沒辦法指定圖片★,它顯示的是呼叫者
#     (從 launchd 跑就是 Script Editor 的圖示),要換圖只能包成 app。
#   ②沒建成 app 就退回 osascript 直接發:圖示是系統預設的,但話還是講得出去。
#     ★寧可醜也要發得出去★——這支的價值在「有人看得到」,不在好看。
# ★路徑從 $DIR 算,不寫死家目錄★(代碼審 r1 架構對齊席):產生物放 repo 樹內、
# .gitignore 蓋掉,跟 scripts/bin/ 那支下載二進位的做法同款。install-watchdog.sh 建它。
NOTIFIER_DIR="$DIR/.notifier"
NOTIFIER="$NOTIFIER_DIR/LumosWatchdog.app"
notify() {
  # 訊息走檔案不走參數:applet 的 handler 寫成 `on run argv` 時,用 open --args 啟動會
  # ★整個不執行★而 open 照樣回 0(實測)。所以寫成 `on run`,訊息從檔案讀。
  #
  # ★退路要靠 applet 自己留的印子,不能只看 open 的回傳碼★
  # (代碼審 r1 外家否決席判 blocker,查證後修正它的推論):
  #   它說「open 回 0 不代表通知送出去,所以退路是死碼」——前半對(故意 error 的 applet 實測 rc=0)。
  #   現在改成 applet 跑完自己摸一個印子,等不到就走 osascript 退路,退路真的走得到了。
  # ★但「跑到了」不等於「使用者看得到」★:通知權限被關掉時 display notification 不報錯,
  #   shell 這一層沒有辦法分辨。那個洞交給另外兩條不受通知權限影響的通道:
  #   這支自己的紀錄檔、健檢的 [A1] 段。
  if [ -x "$NOTIFIER/Contents/MacOS/applet" ] && command -v open >/dev/null 2>&1; then
    if printf '%s' "$1" > "$NOTIFIER_DIR/message.txt" 2>/dev/null; then
      rm -f "$NOTIFIER_DIR/.ran" 2>/dev/null || true
      if open -a "$NOTIFIER" >/dev/null 2>&1; then
        local i
        for i in 1 2 3 4 5 6 7 8 9 10; do
          [ -f "$NOTIFIER_DIR/.ran" ] && return 0
          python3 -c "import time;time.sleep(0.5)" 2>/dev/null || sleep 1
        done
      fi
    fi
  fi
  command -v osascript >/dev/null 2>&1 || return 0
  osascript -e 'on run argv
    display notification (item 1 of argv) with title "Lumos 治理看門狗"
  end run' "$1" >/dev/null 2>&1 || true
}
emit() {   # $1=kind  $2=一句話
  local kind="$1" msg="$2" note
  echo "[$(ts)] $msg"
  # 通知程式會常駐,不能讓它跟著握住這支的鎖。要在子殼裡真的關掉:寫成「notify … 7>&-」時
  # bash 會先把 7 號備份到 10 號,通知程式照樣繼承到(t_run_lock_watchdog_own_lock 抓到過)
  ( exec 7>&-; notify "$msg" )
  mkdir -p "$DIR/logs" 2>/dev/null || true
  # 訊息裡有照貼用的指令,引號與反斜線要照 JSON 的寫法跳脫,不能拿掉。不靠 python:它壞掉時這筆也要留得下來
  note="$(printf '%s' "$msg" | LC_ALL=C tr '\000-\037' ' ' | LC_ALL=C sed 's/[\\"]/\\&/g')"
  printf '{"ts":"%s","kind":"%s","note":"%s"}\n' \
    "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$kind" "$note" >> "$LOG" 2>/dev/null || true
}

# ── 這支自己也要一把整跑鎖(不然手動測試撞上排程時,兩份會各自判成「狀態改變」、重複寫帳)──
# 做法在 run-lock.sh,三支排程腳本共用。★自己的鎖壞掉時照樣把該看的看完★:監看器被一把鎖永久關掉,
# 比偶爾兩份同時講話嚴重得多。所以鎖出問題只是多講一件事、離開碼改成 3,不提早離開。
load_run_lock() {   # $1=共用上鎖程式;0=六個函式都在。三支腳本同一種寫法(t_run_lock_single_source 比對)
  # macOS 內建的 bash 3.2 在 set -e 下載入壞掉的檔會直接以 0 結束,接在後面的處理不會跑:
  # 所以先用同一個 bash 查語法,關掉 -e 才載入,載完還原成原本的樣子(有的腳本本來就沒開 -e)。
  local had_e="" f
  "$BASH" -n "$1" 2>/dev/null || return 1
  case $- in *e*) had_e=1; set +e ;; esac
  # shellcheck disable=SC1090
  . "$1"
  [ -z "$had_e" ] || set -e
  for f in run_lock_path run_lock_take run_lock_holder run_lock_holder_state run_lock_verify run_lock_finish; do
    declare -F "$f" >/dev/null || return 1
  done
}
finalize() {   # 收尾只有這一個,裝在取鎖之前;共用程式沒載進來時沒有鎖可收
  local rc=$?
  declare -F run_lock_finish >/dev/null || return 0
  run_lock_finish || [ "$rc" -ne 0 ] || exit 3
}
save_state() {   # $1=狀態檔 $2=內容(空的=清掉)。先寫暫存檔再改名,寫完讀回來對
  # ★狀態檔寫不進去要喊,不能默默吞掉★(代碼審 r1 邊界席實測:第一版寫
  # `> "$STATE" 2>/dev/null || true`,狀態檔變成目錄或唯讀時 ①bash 會在套用 2>/dev/null
  # 之前就把錯誤印到真的 stderr,吞不掉 ②邊緣觸發整個失效,故障期間每小時重複喊一次
  # ——正好是這支自己設計要避免的那件事)。位置是目錄時不改名:mv 會把檔搬進目錄裡、還回成功。
  local stmp="$1.tmp.$$"
  if [ ! -d "$1" ] && { printf '%s' "$2" > "$stmp"; } 2>/dev/null \
     && mv -f "$stmp" "$1" 2>/dev/null && [ "$(cat "$1" 2>/dev/null || echo '?')" = "$2" ]; then
    return 0
  fi
  rm -f "$stmp" 2>/dev/null || true
  emit "state-unwritable" "看門狗自己的狀態檔寫不進去($1)——它會開始每小時重複喊同一件事,先把那個路徑清掉。"
}
lock_trouble() {   # $1=哪一種 $2=一句話。同一天同一句只通知一次:同一種裡換了原因,人要做的事也不同,要再講
  local now; now="$1|$(date +%F)|$2"
  LOCK_RC=3
  if [ "$(cat "$LOCK_STATE" 2>/dev/null || true)" != "$now" ]; then
    emit "watchdog-lock" "看門狗自己的鎖出問題:$2。每日治理照樣有判,但這段時間可能會重複通知。"
    save_state "$LOCK_STATE" "$now"
  fi
}
lock_fine() {
  [ -n "$(cat "$LOCK_STATE" 2>/dev/null || true)" ] || return 0
  emit "watchdog-lock-recovered" "看門狗自己的鎖恢復正常。"
  save_state "$LOCK_STATE" ""
}

# 被監看那支現在是不是真的在跑:讀它鎖檔裡的名字。0=在跑(RUNNING_SEC 是跑了幾秒) 1=沒在跑 2=在跑但判不出多久 3=判不出是不是在跑
# ★不看鎖就會誤報★(代碼審 r1 併發席實測):自主迴圈那段可以跑三小時,只看 finished_at 的年齡,會在它正在跑的時候喊
# 「超過 36 小時沒跑完」——而那句話還會誘使人去 kill 一個其實正常的行程。
# 鎖檔跑完也不刪,裡面平常就留著上一次的名字,所以程序在、指令對之外,還要對得上啟動時刻才算。
# 不去試著上鎖:那一下會讓剛好要起跑的每日治理拿不到鎖。
RUNNING_SEC=""
wrapper_running() {
  local f st=0
  [ -n "$LIB_OK" ] && f="$(run_lock_path daily-governance "$DIR")" || return 3
  holder_running "$f" || st=$?
  [ "$st" -eq 1 ] || return "$st"
  holder_running "$(run_lock_path daily-governance "$DIR" old)"      # 更新前起跑的那份,名字在舊位置
}
holder_running() {   # $1=鎖檔;離開碼同上
  local who p s now st=0
  who="$(run_lock_holder "$1")"; p="${who% *}"; s="${who#* }"
  [ "$p" != - ] && kill -0 "$p" 2>/dev/null || return 1
  case "$(ps -p "$p" -o command= 2>/dev/null || true)" in *daily-governance*) ;; *) return 1 ;; esac
  run_lock_holder_state "$p" "$s" || st=$?
  [ "$st" -eq 0 ] || return "$st"
  now="$(date +%s)"
  RUNNING_SEC=$(( now - s ))
}

# ★健康檔不在時,要去問第二個來源再開口★(2026-09-08 真的講錯話之後補的)。
# 出過的事:健康檔不存在,這支就每天喊一次「這台機器上的 wrapper 從來沒跑完過」
# ——而 wrapper 自己的紀錄檔裡,前一天和當天都白紙黑字寫著「完成」。
# 原因是「寫健康檔」是後來才加進 wrapper 的,排程當時跑的還是舊版,舊版不寫那個檔。
# ★這支只有一個來源,而那個來源的沉默被它當成了「沒發生過」。★
# 現在的規矩:健康檔不在 → 去看 wrapper 自己的紀錄檔;它最近有跑完的話,
# 講的話要換成「有在跑但沒留下健康檔」,而不是「從來沒跑完過」。
# ★仍然要喊★:那個狀態代表這支看門狗是瞎的,值得知道一次;只是不能講假話。
# ★這個路徑是兩邊共同宣告的約定,不是這一側自己猜的★(架構對齊席 A1):
# 原本只有這個消費端寫死一條路徑,而真正的權威是 launchd 那份 plist 的 StandardOutPath
# ——那份 plist 住在家目錄、不進版控,兩邊各自漂移不會有人知道。
# 現在 daily-governance.sh 也宣告同一條路徑(守衛 t_wrapper_log_path_agrees 比對兩份)。
# ★誠實記:這只把「單邊猜測」變成「雙邊約定」,擋不住有人去改 plist★
# ——那份檔不在版控裡,這個 repo 沒有辦法看到它。真的被改掉時,
# 這裡會靜靜地退回原本的判斷(fail-safe:第二來源缺席不會讓警報消失,只是少一層交叉檢查)。
# REVISIT:2026-12-08 若 daily-governance 的排程改由安裝腳本產生,把 plist 一起納管,
# 那時這條路徑就能有單一來源。
# 檔不在就當問不出來,退回原本的判斷。
WRAPPER_LOG="$DIR/logs/daily-wrapper.log"
wrapper_log_last_finish() {   # 印出最後一次「完成」的時間(本地時間字串);問不出來印空字串
  [ -f "$WRAPPER_LOG" ] || { echo ''; return 0; }
  python3 - "$WRAPPER_LOG" <<'PY' 2>/dev/null || echo ''
import os, re, sys
# ★整行綁定,不是「這一行裡有出現那四個字」★(code-batch20 外家席 f4,我實跑重現)：
# 舊寫法用 `.*wrapper 完成`,我餵一行「⚠ …daily-governance wrapper 完成不了,要人來看」
# ——它判成「跑完了」。★方向是把真警報降級成沒事★,正是這支不能有的方向。
# 現在要求整行就是「[時間] daily-governance wrapper 完成」,尾巴不准有別的字。
PAT = re.compile(r"^\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\] daily-governance wrapper 完成\s*$")
# ★只讀尾端★(同席 f3)。它擔心的是「無上限掃描會把看門狗自己耗死」——
# 我量過:把紀錄檔養到 68 MB,整支只跑 0.9 秒,而這個檔每天大約長 1 KB,
# 也就是要一百多年才會到那個大小。★所以「會卡死」這句話目前量不出來★,
# 但「沒有上限」本身是真的,而加上限只要兩行,就加。
# 截到半行時把第一行丟掉(那一行必定不完整,留著只會是雜訊)。
TAIL = 1 << 20
last = ""
try:
    with open(sys.argv[1], "rb") as fh:
        size = os.fstat(fh.fileno()).st_size
        if size > TAIL:
            fh.seek(size - TAIL)
            fh.readline()
        for raw in fh:
            m = PAT.match(raw.decode("utf-8", "replace"))
            if m:
                last = m.group(1)
except OSError:
    pass
print(last)
PY
}
secs_since_local() {   # $1="YYYY-MM-DD HH:MM:SS"(本地);印出距今幾秒,算不出來印空字串
  # ★負數(時間戳在未來)一律當成算不出來★(外家席 f1 同規):時鐘被調過、
  # 檔被竄改、或有人手貼一行未來時間,都不該讓監看器把它當成「剛剛才跑完」。
  [ -n "$1" ] || { echo ''; return 0; }
  # ★時間一律換成帶時區的再比★(架構對齊席 A2,機械查證:全 repo 只有這一處用過
  # naive 的 strptime + datetime.now(),其他一路都是 fromisoformat + now(timezone.utc))。
  # 紀錄檔上的時間戳確實是本地字串,但 astimezone() 就能接回既有那一套,
  # 不需要在同一個檔案裡養第二種時間比較法。
  python3 -c "
import datetime,sys
d=datetime.datetime.strptime(sys.argv[1], '%Y-%m-%d %H:%M:%S').astimezone()
n=int((datetime.datetime.now(datetime.timezone.utc)-d).total_seconds())
print(n if n >= 0 else '')" "$1" 2>/dev/null || echo ''
}

# 健康檔一次讀出五件事,五行:finished_at / 哪些步驟非零 / total 跟 steps 對不對得上 / steps 讀不讀得到 /
# 只跑了一部分時的說明(原因、怎麼修、上次完整跑完;完整跑完的那種是空行)。說明接成一行,字照原樣:裡面有照貼用的指令。
# ★不能只讀 total★(代碼審 r1 邊界席):健檢的 [A1] 段讀的是 steps,這支第一版讀 total,
# 餵一份「五步全 0、只有 total 壞掉」的檔,兩邊會講出完全相反的結論——而我在健檢那段
# 的註解裡還寫了「兩條讀同一份健康檔,所以不會各說各話」,那句話當場被打臉。
# 現在兩邊都以 steps 為準,total 只當交叉檢查:對不上就是這份檔壞了,單獨喊一種狀態。
read_health() {
  python3 - "$HEALTH" <<'PY' 2>/dev/null || return 1
import json, sys
d = json.load(open(sys.argv[1]))
fin = d.get("finished_at")
fin = fin if isinstance(fin, str) else ""
steps = d.get("steps")
if isinstance(steps, dict):
    bad = ",".join(str(k) for k, v in steps.items() if v != 0)
    agg = 1 if bad else 0
    mismatch = "1" if d.get("total") != agg else "0"
    readable = "1"
else:
    bad, mismatch, readable = "", "0", "0"
note = ""
if d.get("mode") == "partial":
    note = "原因:%s。怎麼修:%s。上次完整跑完:%s。" % (d.get("why"), d.get("fix"), d.get("last_full") or "還沒有完整跑完過")
    if isinstance(steps, dict) and steps.get("doctor"):
        note += "那次健檢自己也失敗。"
    note = " ".join(x.strip() for x in note.splitlines())
print(fin); print(bad); print(mismatch); print(readable); print(note)
PY
}

main() {
  local lk=0; LIB_OK=""; LOCK_RC=0
  trap finalize EXIT
  if load_run_lock "$DIR/run-lock.sh"; then
    LIB_OK=1
    run_lock_take 7 wrapper-watchdog "$DIR" "$DIR/.wrapper-watchdog.lock" || lk=$?
    if [ "$lk" -eq 0 ]; then
      lock_fine
    elif [ "$lk" -eq 1 ]; then
      # 這支平常幾秒就跑完。另一份跑超過 10 分鐘就是卡住了,不能安靜跳過
      [ $(( $(date +%s) - RUN_LOCK_HOLDER_START )) -gt 600 ] || return 0
      lock_trouble blocked "另一份看門狗(程序 $RUN_LOCK_HOLDER_PID)已經跑超過 10 分鐘,多半卡住了"
    else
      lock_trouble "${RUN_LOCK_KIND:-unknown}" "${RUN_LOCK_WHY:-拿鎖回了看不懂的離開碼 $lk}"
    fi
  else
    lock_trouble library "共用上鎖程式載不進來($DIR/run-lock.sh 不見了、語法錯或少了函式)"
  fi

  # ★邊緣觸發★(設計審 r2 外家席):照字面每小時寫一筆,故障持續期間一天寫 24 筆同樣的東西
  # ——而這一案自己正在處理帳本膨脹。只在「第一次發現 / 狀態改變 / 換日 / 恢復」時寫。
  local prev=""; [ -f "$STATE" ] && prev="$(cat "$STATE" 2>/dev/null || echo '')"
  local today; today="$(date +%F)"
  local now_state="" msg=""

  local run=0 unsure=""
  wrapper_running || run=$?
  if [ "$run" -eq 3 ]; then unsure="(也判不出它是不是還在跑:$DIR/run-lock.sh 或 HOME 有問題。)"; fi
  if [ -e "$DIR/.daily-governance.lock" ]; then unsure="${unsure}(舊版的鎖目錄還在,可能是舊版還在跑,先確認再動手。)"; fi
  if [ "$run" -eq 2 ]; then
    # ★量不出跑多久 ≠ 沒事★(外家席 f2 實跑重現過:卡了 72 小時一聲不吭)。問不出來要講成看得見的未知狀態。
    now_state="lockage-unknown|$today"
    msg="每日治理 wrapper 看起來正在跑,但這支算不出它跑多久了(鎖檔裡的開始時間讀不懂,或問不到它的已執行時間)——所以「卡住了沒」現在判不出來。"
  elif [ "$run" -eq 0 ]; then
    if [ "$RUNNING_SEC" -gt "$STALE_SEC" ]; then
      now_state="hung|$today"
      msg="每日治理 wrapper 從 $(( RUNNING_SEC / 3600 )) 小時前就一直在跑、沒有結束——多半是卡住了。"
    else
      now_state="running|$today"   # 正在跑,沒事,不喊
    fi
  elif [ ! -f "$HEALTH" ]; then
    # ★檔案不存在 ≠ 死掉★(設計審 r1 外家席:第一版完全沒定義這個語意)。
    # 新機、重新 clone、清過紀錄都會這樣,訊息要跟「死掉了」分開講,而且不算逾期。
    # ★而且不存在也 ≠ 沒跑過★(2026-09-08):先問 wrapper 自己的紀錄檔。
    local lf ls_
    lf="$(wrapper_log_last_finish)"; ls_="$(secs_since_local "$lf")"
    if [ -n "$ls_" ] && [ "$ls_" -le "$STALE_SEC" ]; then
      now_state="nohealth|$today"
      msg="每日治理 wrapper 有在跑(它自己的紀錄檔:最後一次完成 $lf),但沒有留下健康狀態檔——這支看門狗因此看不到它的結果。多半是排程跑的還是舊版本,或者那個檔被清掉了。"
    else
      now_state="never|$today"
      msg="這台機器上的每日治理 wrapper 從來沒跑完過(沒有健康狀態檔,它自己的紀錄檔裡也找不到最近跑完的紀錄)。第一次跑過就會有。"
    fi
  else
    local hr fin bad mismatch readable partial age
    if ! hr="$(read_health)"; then
      now_state="unreadable|$today"
      msg="每日治理 wrapper 的健康狀態檔讀不動($HEALTH)——看不出它跑了沒。"
    else
      fin="$(printf '%s\n' "$hr" | sed -n 1p)"
      bad="$(printf '%s\n' "$hr" | sed -n 2p)"
      mismatch="$(printf '%s\n' "$hr" | sed -n 3p)"
      readable="$(printf '%s\n' "$hr" | sed -n 4p)"
      partial="$(printf '%s\n' "$hr" | sed -n 5p)"
      age=""
      [ -n "$fin" ] && age="$(python3 -c "
import datetime,sys
d=datetime.datetime.fromisoformat(sys.argv[1].replace('Z','+00:00'))
print(int((datetime.datetime.now(datetime.timezone.utc)-d).total_seconds()))" "$fin" 2>/dev/null || echo '')"
      # ★未來的完成時間要當成「這份檔不能用」★(外家席 f1,我實跑重現:
      # 餵一份 finished_at 在五小時後的健康檔、五步全 0 → 監看器★完全沒有輸出★。
      # 手動調時、時鐘錯、檔被竄改都會走到這裡,而它是「該喊沒喊」那個方向)。
      [ -n "$age" ] && [ "$age" -lt 0 ] && age=""
      if [ -z "$age" ] || [ "$readable" != "1" ]; then
        # ★時間讀不動就是讀不動,不能往下掉進「沒事」★(代碼審 r1 外家 finder 實測:
        # 第一版時間解析失敗只讓 age 變空字串,控制流直接落到下面比 total,total 剛好是 0
        # 就靜默判成正常——一份完全讀不懂的健康檔換來一個綠燈)。
        now_state="unreadable|$today"
        msg="每日治理 wrapper 的健康狀態檔內容不對($HEALTH:時間或 steps 欄讀不動)——看不出它跑了沒。"
      elif [ "$age" -gt "$STALE_SEC" ]; then
        local aw; aw="$(awake_sec || echo '')"
        if [ -n "$aw" ] && [ "$aw" -lt "$AWAKE_MIN_SEC" ]; then
          now_state="justwoke|$today"   # 剛醒來,排程還沒輪到——不喊(那 129 小時空窗的形態)
        else
          now_state="stale|$today"
          msg="每日治理 wrapper 超過 36 小時沒跑完(最後一次 $fin${partial:+,那次也只跑了健檢})——第 3-5 步可能整批沒跑,而它不會自己喊。$unsure$partial"
        fi
      elif [ -n "$partial" ]; then
        # 原因放進狀態裡:同一天換了原因要再講一次
        now_state="partial|$today|$partial"
        msg="每日治理 wrapper 最後一次只跑了健檢,其他步驟都沒跑,不算跑完。$partial"
      elif [ "$mismatch" = "1" ]; then
        now_state="inconsistent|$today"
        msg="每日治理 wrapper 的健康狀態檔自相矛盾($HEALTH 的 total 跟 steps 對不上)——這份檔不能拿來判斷。"
      elif [ -n "$bad" ]; then
        now_state="failed|$today"
        msg="每日治理 wrapper 最後一次跑完但這些步驟失敗:$bad(見 $HEALTH 的 steps 欄)。"
      else
        now_state="ok|$today"
      fi
    fi
  fi

  # 恢復也記一筆(不然帳上只看得到壞掉、看不到修好)
  case "${prev%%|*}" in
    ""|ok|running) ;;
    *) case "${now_state%%|*}" in
         ok|running) emit "recovered" "每日治理 wrapper 恢復正常(前一個狀態:${prev%%|*})。" ;;
       esac ;;
  esac
  if [ -n "$msg" ] && [ "$now_state" != "$prev" ]; then
    emit "${now_state%%|*}" "$msg"
  fi

  save_state "$STATE" "$now_state"
  if [ -n "$LIB_OK" ] && ! run_lock_verify; then lock_trouble "$RUN_LOCK_KIND" "$RUN_LOCK_WHY"; fi
  return "$LOCK_RC"
}

main "$@"; exit
