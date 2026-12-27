#!/bin/bash
# 每日治理 wrapper:一個喚醒窗內「連續」跑 治理日報 → 自主迭代 loop → lint-watch 版本掃描。
#
# 為什麼合併:閉蓋(clamshell)的 Mac 幾乎一直在睡,launchd StartCalendarInterval
# 不會把機器叫醒、且只在 FullWake 補跑 GUI agent。解法是用 pmset 每天叫醒「一次」:
#   sudo pmset repeat wakeorpoweron MTWRFSU 09:28:00
# 那一次喚醒只夠跑「一段連續工作」——分成 09:30 / 10:10 兩支,機器會在中間又睡著、
# 第二支照樣漏。故把兩件事串成這一支,趁機器醒著一口氣跑完(腳本執行中系統不會 idle-sleep)。
#
# 由 launchd com.enzo.lumos.daily-governance(09:30)觸發。各子腳本仍各自寫自己的 log。
# 第 3 步 lint-watch-check:每日查 linter 新版 → 候選暫存 governance/lint-upgrades/ + LINE 通知。
set -uo pipefail   # 不用 -e:前一支失敗不擋後一支

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ts() { date '+%Y-%m-%d %H:%M:%S'; }

mkdir -p "$DIR/logs"

# ★主體包進 main()、結尾「main "$@"; exit」(2026-09-05 第四輪稽核+代碼審 r1):bash 是邊讀邊執行,腳本在跑的時候
# (自主迴圈那段可跑三小時)被人改檔,回來會從新檔的同一個 byte 位置接著讀,讀到半行就 syntax error 整支死掉——
# 今天 09:30 那次就這樣,lint-watch/doctor/testmap 全沒跑。
# 函式體要找到配對的 } 才會執行,所以主體是一口氣讀完的;上面 set/DIR/ts/mkdir 四行前奏仍是逐行讀(量過從啟動到進 main
# 約 36 毫秒,窗口存在但不是三小時那種)。結尾同一行接 exit 是必要的:沒有它,main 跑完 bash 會回頭從舊 byte 位置
# 續讀,檔案長度變了就讀到垃圾、甚至把整支再跑一遍(scratch 實驗實證:step1/step2 印了兩次)。守衛測試釘這三件。
main() {
  # ★所有東西都在 main() 體內★(守衛 t_daily_governance_wrapper_is_function_wrapped 釘死):
  # bash 是邊讀邊執行,main() 外面的任何一行——包含變數指派與函式定義——在檔案被截斷或
  # 邊跑邊改時都會先被執行。函式體要找到配對的 } 才算讀完,所以整包放進來才是真的安全。
  # 第一版把鎖與健康檔那幾支放在 main() 外面,守衛當場擋下,而它是對的。
  HEALTH="$DIR/.daily-governance-health.json"   # 不進版控:每台機器各自的事實
  # ★這支的 stdout 由 launchd 導到這裡★(那份 plist 的 StandardOutPath)。
  # wrapper-watchdog.sh 在健康檔不在時會讀它當第二個來源,所以這是兩邊共用的約定:
  # 改一邊要改另一邊,守衛 t_wrapper_log_path_agrees 會比對。
  # 這一側自己不寫它(是 launchd 寫的),宣告在這裡是為了讓約定看得見、grep 得到。
  WRAPPER_LOG="$DIR/logs/daily-wrapper.log"
  # ── 整跑鎖:做法在 run-lock.sh,三支排程腳本共用 ──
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
  finalize() {   # 收尾只有這一個,裝在取鎖之前;沒拿到鎖時收鎖是空操作
    local rc=$?
    run_lock_finish || [ "$rc" -ne 0 ] || exit 1   # 只在要改成失敗時才 exit:被訊號結束的那種照原樣結束
  }

  # ★原子寫入健康檔★:寫暫存 → 自驗讀得回來 → 換上 → ★再回頭確認真的落在那個路徑★。
  # 暫存檔跟目的檔★同一層★(跨檔案系統改名會失敗;這也是 scripts/lumos 既有寫檔的做法)。
  # 最後那一次回讀是代碼審 r1 邊界席逼出來的:$HEALTH 這個路徑如果意外變成一個「目錄」
  # (中斷殘留、備份工具建了同名資料夾),mv 會把暫存檔**搬進那個目錄**而不是回報失敗
  # ——於是 wrapper 天天印成功、健檢說「沒事」、看門狗說「從沒跑過」,三層同時失明且零訊號。
  write_health() {   # $1=產生內容的函式,其餘是它的參數
    if [ -e "$HEALTH" ] && [ ! -f "$HEALTH" ]; then
      echo "[$(ts)] ★健康檔的位置不是一個普通檔案($HEALTH)★——先把它清掉才寫得進去" >&2
      return 1
    fi
    local tmp="$HEALTH.tmp.$$"
    "$@" > "$tmp" 2>/dev/null || { rm -f "$tmp" 2>/dev/null; return 1; }
    python3 -c "import json,sys; json.load(open(sys.argv[1]))" "$tmp" 2>/dev/null || { rm -f "$tmp"; return 1; }
    mv -f "$tmp" "$HEALTH" 2>/dev/null || { rm -f "$tmp"; return 1; }
    python3 -c "import json,sys;sys.exit(0 if json.load(open(sys.argv[1])).get('run_id')==sys.argv[2] else 1)" \
      "$HEALTH" "$RUN_ID" 2>/dev/null || return 1
    return 0
  }
  full_health() {   # $1..$5 = 五步的 rc;$6 = 鎖檔中途被換掉過(1=是);$7 = 加總
    printf '{"started_at":"%s","finished_at":"%s","run_id":"%s","steps":{"governance":%s,"autonomous":%s,"lint_watch":%s,"doctor":%s,"testmap":%s,"lock":%s},"total":%s}\n' \
      "$STARTED_AT" "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$RUN_ID" "$1" "$2" "$3" "$4" "$5" "$6" "$7"
  }
  partial_health() {   # $1=健檢的 rc $2=原因 $3=怎麼修。只跑一部分的那種;上次完整跑完的時間從現在這份接過來
    python3 -I -c '
import json, sys
path, started, finished, run, rc, why, fix = sys.argv[1:]
try:
    old = json.load(open(path))
    last = old.get("last_full" if old.get("mode") == "partial" else "finished_at")
except (OSError, ValueError, AttributeError):
    last = ""
print(json.dumps({"mode": "partial", "started_at": started, "finished_at": finished, "run_id": run, "why": why, "fix": fix,
                  "last_full": last if isinstance(last, str) else "", "skipped": ["governance", "autonomous", "lint_watch", "testmap"],
                  "steps": {"doctor": int(rc), "lock": 3}, "total": 1}))' \
      "$HEALTH" "$STARTED_AT" "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$RUN_ID" "$1" "$2" "$3"
  }
  begin() {
    STARTED_AT="$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
    RUN_ID="$(date '+%Y%m%d-%H%M%S')-$$"
  }
  run_doctor() {
    ( cd "$DIR/.." && python3 scripts/lumos doctor --ci ) >> "$DIR/logs/doctor-daily.log" 2>&1  # --ci=治理事件入帳(回訪掃描 v3 接電條款:無此則 nags 14 天升級鏈斷路)
  }
  # 沒有鎖就不能保證只有一份在跑,所以只做跟別份並跑也安全的那一步:健檢(推送前本來就會跟別份同時跑,寫帳有鎖)。
  # 日報、自主迴圈、版本掃描會重複花錢、通知或寫帳;測試地圖兩份同時寫會互蓋暫存檔。離開碼一律 3:這不算跑完。
  run_partial() {   # $1=原因 $2=怎麼修
    local rc=0
    begin
    echo "[$(ts)] ★沒有鎖,這次只跑健檢★(run $RUN_ID);沒跑:治理日報、自主迴圈、版本掃描、測試地圖" >&2
    run_doctor || rc=$?
    echo "[$(ts)] doctor 段結束 rc=$rc"
    write_health partial_health "$rc" "$1" "$2" \
      || echo "[$(ts)] ★健康狀態檔寫不進去($HEALTH)★——看門狗會看不到這次的結果" >&2
    return 3
  }

  if ! load_run_lock "$DIR/run-lock.sh"; then
    echo "[$(ts)] ★共用上鎖程式載不進來($DIR/run-lock.sh 不見了、語法錯或少了函式)★——要人來看" >&2
    run_partial "共用上鎖程式載不進來($DIR/run-lock.sh)" "把那支檔還原成版控裡的樣子"
    return
  fi
  trap finalize EXIT
  # ★只認 0(拿到)與 1(別人正常在跑)★:其他一律當成有問題,不准偽裝成成功
  local lk=0
  run_lock_take 9 daily-governance "$DIR" "$DIR/.daily-governance.lock" || lk=$?
  [ "$lk" -eq 1 ] && return 0
  # 只有「鎖用不了」才退成只跑健檢;其他幾種可能還有別份在跑,寫健康檔會蓋掉那一份的結果
  if [ "$lk" -ne 0 ] && [ "$RUN_LOCK_KIND" = unusable ]; then run_partial "$RUN_LOCK_WHY" "$RUN_LOCK_FIX"; return; fi
  [ "$lk" -ne 0 ] && return 3
  begin
  echo "[$(ts)] daily-governance wrapper 開始(run $RUN_ID)"

  # ★每一步的結果要存進「自己的」變數,而且指令與賦值同一行★
  # (2026-09-07 全 repo 審視 #18,設計審 r1 通才席實測):
  # 原本第 1、2 步寫成 `cmd` 然後 `echo "... rc=$?"`——那個 $? 抓到的是 echo 裡
  # $(ts) 這個指令替換自己的結束碼(幾乎恆為 0),不是前面那支腳本的。
  # 實測:`bash -c 'false; echo "[$(date +%s)] rc=$?"'` 印出 rc=0。
  # 而且原本第 3-5 步共用同一個變數名 rc,互相覆蓋,只有最後一步留得下來。

  # 1) 治理日報(自設 PATH/token;log → governance.log)
  "$DIR/ai-governance-research.sh" >> "$DIR/logs/governance.log" 2>&1; rc1=$?
  echo "[$(ts)] 治理日報 段結束 rc=$rc1"

  # 2) 週期觀測 + 自主迭代 loop(log → autonomous.log)
  #    ★無條件呼叫★:暫停開關住在 autonomous-loop.sh 裡、只包住真正燒錢的派工段(2026-09-06
  #    全 repo 審視 #4 訂正)。前半的檢索考卷、情境探針、空轉提醒與 14 天升級鏈、回放週跑、
  #    backlog 每日衰減照跑——2026-09-05 那版把開關寫在這裡,等於連監看一起關掉。
  #    要臨時開回派工:LUMOS_AUTOLOOP_OFF=0。REVISIT 2026-10-05 決定給它真產出路徑或正式退場。
  "$DIR/autonomous-loop.sh" --dry-run 6 >> "$DIR/logs/autonomous.log" 2>&1; rc2=$?
  echo "[$(ts)] 週期觀測+自主 loop 段結束 rc=$rc2"

  # 3) lint-watch 版本掃描(fail-open;log → lint-watch.log)
  "$DIR/lint-watch-check.sh" >> "$DIR/logs/lint-watch.log" 2>&1; rc3=$?
  echo "[$(ts)] lint-watch 段結束 rc=$rc3"

  # 4) doctor 每日跑(fail-open;log → doctor-daily.log)
  # intake守衛 T4 排程線(2026-08-30 d1,外家 r3 唯一補件):T4 的滾動窗計數器住在 doctor 的
  # [I] 段;此前 doctor 只在 push/CI 跑——「doctor 每天跑」曾是未查證的假宣稱,這行讓它成真。
  run_doctor; rc4=$?
  echo "[$(ts)] doctor 段結束 rc=$rc4"

  # 5) testmap 每日重建(2026-09-05 第二輪審視 d5:建過一次後落後 614 個 commit 沒人重建;0.6 秒)
  ( cd "$DIR/.." && python3 scripts/lumos testmap build ) >> "$DIR/logs/testmap.log" 2>&1; rc5=$?
  echo "[$(ts)] testmap 重建 rc=$rc5"

  # ★「加總」是邏輯聚合,不是算術相加★(設計審 r2 通才席實測):
  # 退出碼只吃 0-255。兩步各回 128(被訊號中止的慣例編碼)算術相加是 256,取模變 0
  # ——兩個真實失敗會被壓成「全部成功」,跟原本「恆回 0」是同一種靜默失敗。
  # 鎖檔中途被刪或被換,這段時間可能有另一份同時跑:寫健康檔之前(鎖還在手上)先比對,跟著五步一起記下來
  local total=0 rcl=0
  run_lock_verify || rcl=1
  for _r in "$rc1" "$rc2" "$rc3" "$rc4" "$rc5" "$rcl"; do
    [ "$_r" -ne 0 ] && total=1
  done

  # ★寫不進健康檔 = 這一次算失敗★(代碼審 r1 外家 finder 實測:第一版只印一句提醒、
  # total 不動,五步全成功時整支照樣回 0——排程端看到「成功」,而看門狗那邊要等 36 小時
  # 才會從舊時間戳發現不對。既然這一批的核心賣點就是「死了要有人知道」,不能在自己的
  # 收尾這一步製造一個「回 0 但其實沒留下任何紀錄」的洞)。
  if ! write_health full_health "$rc1" "$rc2" "$rc3" "$rc4" "$rc5" "$rcl" "$total"; then
    echo "[$(ts)] ★健康狀態檔寫不進去($HEALTH)★——看門狗會把這次當成沒跑完,所以這一次整支算失敗" >&2
    total=1
  fi

  echo "[$(ts)] 五步 rc=$rc1/$rc2/$rc3/$rc4/$rc5,鎖 $rcl,加總 $total"
  echo "[$(ts)] daily-governance wrapper 完成"
  # ★函式最後一行要是真正的加總★:原本最後一條是無條件的收尾 echo,
  # 所以這支不管發生什麼都回 0(不是我原本以為的「回最後一步的結果」)。
  return "$total"
}

main "$@"; exit
