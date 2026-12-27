# shellcheck shell=bash
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# 三支排程腳本(每日治理、自主迴圈、看門狗)共用的整跑鎖:同一份工作目錄裡,同一支腳本任何時刻最多一份在做事。
# 只給人載入,不單獨執行。設計與限制在 Projects/排程鎖換核心檔案鎖_計劃、Systems/排程整跑鎖。
#
# 做法:shell 開一個描述子指到鎖檔,對它上作業系統的檔案鎖(macOS 沒有 flock 指令,借 python 的 fcntl)。
# 鎖跟著「開著的描述子」走,不跟著檔案在不在走:主程序死了系統就放,不必判過期、不必搶;
# 但它生的子程序會跟著拿著這個描述子,子程序還在做事時鎖就還在——這是刻意的,那時候放下一份進場會兩份同時寫。
#
# 給人叫的六個:run_lock_path、run_lock_take、run_lock_holder、run_lock_holder_state、run_lock_verify、run_lock_finish。
# 底線開頭的是內部用。載入的腳本有的開 set -e、有的只開 set -u,也要能在 macOS 內建的 bash 3.2 上跑。

RUN_LOCK_FD=""; RUN_LOCK_FILE=""; RUN_LOCK_NAME=""; RUN_LOCK_DIR=""   # 手上這把;沒拿到時都是空的
RUN_LOCK_HOLDER_PID=""; RUN_LOCK_HOLDER_START=""                      # 讓行時:是誰、幾點開始(秒數)
RUN_LOCK_KIND=""; RUN_LOCK_WHY=""; RUN_LOCK_FIX=""                    # 出問題時:哪一種、一句話原因、人要做什麼
RUN_LOCK_SAID=""                                                      # 「鎖檔被換掉」講過了沒

_run_lock_say() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"; }
_run_lock_problem() {   # $1=哪一種 $2=原因 $3=人要做什麼
  RUN_LOCK_KIND="$1"; RUN_LOCK_WHY="$2"; RUN_LOCK_FIX="$3"
  _run_lock_say "★${2}★——${3}" >&2
}
_run_lock_num() {   # 是不是 1 以上、合理長度的十進位數
  case "$1" in ''|0*|*[!0-9]*) return 1 ;; esac
  [ "${#1}" -le 12 ]
}
_run_lock_when() {   # 秒數 → 看得懂的時間(先 macOS 的寫法,再 GNU 的)
  date -r "$1" '+%F %H:%M:%S' 2>/dev/null || date -d "@$1" '+%F %H:%M:%S' 2>/dev/null || echo "$1"
}
_run_lock_quote() {   # 單引號包起來,貼回 shell 指到同一條路徑;bash 3.2 的 printf %q 會把中文弄成壞掉的位元組
  printf "'%s'" "$(printf '%s' "$1" | LC_ALL=C sed "s/'/'\\\\''/g")"
}
_run_lock_etime() {   # ps 的「[[天-]時:]分:秒」→ 秒。補零要明講十進位,不然 08、09 會被當成壞掉的八進位
  local t="$1" d=0 h=0 m s
  case "$t" in *-*) d="${t%%-*}"; t="${t#*-}" ;; esac
  case "$t" in *:*:*) h="${t%%:*}"; t="${t#*:}" ;; *:*) ;; *) return 1 ;; esac
  m="${t%%:*}"; s="${t#*:}"
  case "$d$h$m$s" in *[!0-9]*) return 1 ;; esac
  [ -n "$d" ] && [ -n "$h" ] && [ -n "$m" ] && [ -n "$s" ] || return 1
  echo $(( 10#$d * 86400 + 10#$h * 3600 + 10#$m * 60 + 10#$s ))
}

run_lock_path() {   # $1=腳本名 $2=治理資料夾 $3=old 就印 2026-12-28 以前的位置(只拿來看,不在那裡上鎖);印出鎖檔路徑,算不出來回 1
  # 用資料夾自己的裝置編號加檔案編號,不用路徑字串:捷徑、大小寫不同的寫法都要算到同一把。
  # -L 不能省:治理資料夾自己是捷徑時,不加會問到捷徑的編號。不靠 python:python 壞掉時看門狗還讀得到持有者。
  local id at=.lumos-run-locks
  case "${HOME:-}" in /*) ;; *) return 1 ;; esac
  id="$(stat -L -c '%d-%i' "$2" 2>/dev/null || stat -L -f '%d-%i' "$2" 2>/dev/null || true)"
  case "$id" in ''|-*|*-|*-*-*|*[!0-9-]*) return 1 ;; esac
  [ "${3:-}" != old ] || at=.local/state/lumos/run-locks
  # 直接放家目錄底下、自己專用的一層:.local 常被設定檔工具做成捷徑,或照預設權限同組可寫,放在那底下會每天都不能跑。
  # 只能有這一個位置:「壞了才退到備用」會在使用者修好權限的那一刻讓兩份各拿一把(實測過)。
  echo "${HOME%/}/$at/$1-$id.lock"
}

_run_lock_away() {   # $1=要移開的東西;印一行照貼就能用的指令。目的名挑還沒人用的:mv 會不出聲蓋掉既有的檔,或搬進既有的資料夾裡
  local n=""
  while [ -e "$1.old$n" ] || [ -L "$1.old$n" ]; do n=$(( ${n:-1} + 1 )); done
  printf '  mv %s %s' "$(_run_lock_quote "$1")" "$(_run_lock_quote "$1.old$n")"
}

_run_lock_mkdir() {   # $1=放鎖檔的資料夾。要是真的資料夾、自己的、別人不可寫;不過就印兩段:第一行為什麼,其餘怎麼修
  # 判準跟 scripts/lumos 的 _mkdir_trusted_under_home 相同,另寫是因為看門狗的排程用系統內建的 python 3.9,載不起主程式;
  # 兩邊判得一不一樣由 t_run_lock_trust_matches_lumos 比對。
  local away own
  away="看過裡面沒有要留的東西,就把它移開,下次會自己重建:
$(_run_lock_away "$1")"
  own="改成只有自己能讀寫:
  chmod u+rwx,go-w $(_run_lock_quote "$1")"
  [ -e "$1" ] || [ -L "$1" ] || mkdir -m 700 "$1" 2>/dev/null || true
  if [ -L "$1" ]; then printf '%s\n' "$1 是捷徑" "$away"; return 1; fi
  if [ ! -e "$1" ]; then printf '%s\n' "$1 建不出來" "看家目錄能不能寫、磁碟滿了沒:
  ls -ld $(_run_lock_quote "$HOME")"; return 1; fi
  if [ ! -d "$1" ]; then printf '%s\n' "$1 不是資料夾" "$away"; return 1; fi
  if [ ! -O "$1" ]; then printf '%s\n' "$1 不是你的" "$away"; return 1; fi
  # 先查自己進不進得去:進不去時下面的 find 也會失敗,會誤報成別人寫得進
  if [ ! -r "$1" ] || [ ! -w "$1" ] || [ ! -x "$1" ]; then printf '%s\n' "$1 你自己讀寫不了" "$own"; return 1; fi
  if [ -n "$(find "$1" -prune \( -perm -020 -o -perm -002 \) 2>/dev/null || echo '?')" ]; then
    printf '%s\n' "$1 別人也寫得進去" "$own"; return 1
  fi
}

# 上鎖那一步。離開碼:0=拿到而且名字寫好了(有印字=舊位置判不出的原因) 11=別人握著 12=路徑上的檔已經不是手上這個
# 13=舊版鎖目錄冒出來了 14=有問題(印原因) 15=上一版還握著舊位置的鎖。
# 舊位置只問「有沒有人握著」,只讀、不建、不順著捷徑開。舊版自己在別人寫得進的資料夾上會拒絕起跑,所以判不出時照常進場、但要講。
# 三處 python 都帶 -I:不從目前目錄與環境變數找模組。不然那裡有一支同名的 fcntl.py,上鎖就變成空操作。
# 名字原地寫進手上的檔,不走本 repo 共用檔「寫暫存檔再改名」的慣例:改名會讓路徑指到一個沒上鎖的新檔。
_RUN_LOCK_TAKE_PY='
import fcntl, os, stat, sys, time
fd, path, legacy, pid, old = int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6]
def tell(why):      # 前後加記號:python 自己往錯誤輸出印的字會混在一起,shell 那邊靠記號挑出這一段
    sys.stdout.buffer.write(("@@%s@@" % why).encode("utf-8", "surrogateescape"))
def bad(why):
    tell(why)
    sys.exit(14)
def old_unsure():
    try:
        o = os.open(old, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except (FileNotFoundError, NotADirectoryError):
        return ""
    except OSError as e:
        return "打不開:%s" % e.strerror
    try:
        if not stat.S_ISREG(os.fstat(o).st_mode):
            return "那個位置不是一般檔"
        fcntl.flock(o, fcntl.LOCK_EX | fcntl.LOCK_NB)
        d = old
        for _ in range(4):
            d = os.path.dirname(d)
            if os.stat(d).st_mode & 0o022:
                return "%s 別人也寫得進去,看到的不一定是原本那把" % d
    except BlockingIOError:
        sys.exit(15)
    except OSError as e:
        return "問不到:%s" % e.strerror
    finally:
        os.close(o)
    return ""
st = os.fstat(fd)
if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o022:
    bad("鎖檔不是自己的一般檔,或別人也寫得進去")
try:
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    sys.exit(11)
except OSError as e:
    bad("這個檔案系統上不了鎖:%s" % e)
try:
    now = os.lstat(path)
except OSError:
    sys.exit(12)
if (now.st_dev, now.st_ino) != (st.st_dev, st.st_ino):
    sys.exit(12)
if os.path.lexists(legacy):
    sys.exit(13)
unsure = old_unsure()
try:
    os.ftruncate(fd, 0)
    os.lseek(fd, 0, os.SEEK_SET)
    os.write(fd, ("%s\n%d\n" % (pid, time.time())).encode())
except OSError as e:
    bad("鎖上了但名字寫不進去:%s" % e)
tell(unsure)
'
_RUN_LOCK_SAME_PY='
import os, sys
a = os.fstat(int(sys.argv[2]))
try:
    b = os.lstat(sys.argv[3])
except OSError:
    sys.exit(21)
sys.exit(0 if (a.st_dev, a.st_ino) == (b.st_dev, b.st_ino) else 21)
'

_run_lock_open() {   # $1=描述子 $2=鎖檔。先擋捷徑與非一般檔:<> 會順著懸空捷徑在別處建出檔
  # 用 <> 不用 >:開檔就清空會洗掉正在跑那份的名字。清空由上鎖那段 python 拿到鎖之後才做
  local mask rc=0
  [ ! -L "$2" ] || return 1
  [ ! -e "$2" ] || [ -f "$2" ] || return 1
  mask="$(umask)"; umask 077
  { eval "exec $1<>\"\$2\""; } 2>/dev/null || rc=1
  umask "$mask"
  return "$rc"
}

_run_lock_legacy() {   # $1=舊版鎖目錄
  local p state="讀不到"
  p="$(cat "$1/pid" 2>/dev/null || true)"
  if _run_lock_num "$p"; then
    if kill -0 "$p" 2>/dev/null; then state="$p 還在"; else state="$p 已經不在"; fi
  fi
  _run_lock_problem legacy "舊版的鎖目錄還在($1,裡面的程序編號:$state),這次不跑" \
    "可能是更新前的舊版還在跑;等它跑完會自己清掉。確認沒有舊版在跑之後才刪:
  rm -rf $(_run_lock_quote "$1")"
}

_RUN_LOCK_LIST_PY='
import subprocess, sys
p = subprocess.Popen(["lsof", "-nP", "--", sys.argv[2]], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
try:
    sys.stdout.buffer.write(p.communicate(timeout=10)[0])
except subprocess.TimeoutExpired:
    p.kill()        # 不等它收尾:卡在核心裡的 lsof 殺了也不會馬上走
'
_run_lock_held() {   # $1=鎖檔 $2=持有者的判定(1=不在 2=判不出);叫之前要先關掉自己的描述子,不然會列到自己
  local p="讀不懂" s="讀不懂" list
  if _run_lock_num "$RUN_LOCK_HOLDER_PID"; then p="$RUN_LOCK_HOLDER_PID"; fi
  if _run_lock_num "$RUN_LOCK_HOLDER_START"; then s="$(_run_lock_when "$RUN_LOCK_HOLDER_START")"; fi
  if [ "$2" -eq 1 ]; then
    _run_lock_problem orphan "原本那份(程序 $p,$s 開始)已經不在,但它留下的程序還握著鎖,這次不跑" "$(_run_lock_ask "$1")"
  else
    _run_lock_problem unsure "有程序握著鎖,但判不出是不是正常在跑的那份(鎖檔寫的程序編號:$p,開始時間:$s),這次不跑" "$(_run_lock_ask "$1")"
  fi
  # 原因先講完才去列名單,名單有時間上限:lsof 會查整台機器的掛載點,遇到沒回應的網路磁碟會一直等
  list="$(python3 -I -c "$_RUN_LOCK_LIST_PY" run-lock-list "$1" 2>/dev/null || true)"
  printf '%s\n' "${list:-  (這次列不出來,請自己跑上面那行)}${list:+
  (同時在等這把鎖的其他份也可能列在上面)}" >&2
}
_run_lock_ask() {   # $1=鎖檔;人要做什麼
  printf '%s\n  lsof -- %s' "查是誰握著、它做完或結束後就會恢復(機器時鐘剛被調過也會這樣講):" "$(_run_lock_quote "$1")"
}

run_lock_holder() {   # $1=鎖檔;印「程序編號 開始秒數」,讀不懂的那格印 -
  local p="" s=""
  if [ -f "$1" ] && [ ! -L "$1" ]; then
    { IFS= read -r p; IFS= read -r s; } 2>/dev/null < "$1" || true
  fi
  _run_lock_num "$p" || p=-
  _run_lock_num "$s" || s=-
  echo "$p $s"
}

run_lock_holder_state() {   # $1=程序編號 $2=開始秒數;0=還在 1=不在(或編號被別人用走了) 2=判不出
  local e up now
  _run_lock_num "$1" && _run_lock_num "$2" || return 2
  kill -0 "$1" 2>/dev/null || return 1
  e="$(ps -o etime= -p "$1" 2>/dev/null | tr -d ' ' || true)"
  if ! up="$(_run_lock_etime "$e")"; then
    kill -0 "$1" 2>/dev/null || return 1
    return 2
  fi
  # 60 秒是校時與取整的誤差。寫下的時刻比現在還晚,是時鐘往回調過或內容壞掉,拿來比沒有意義
  now="$(date +%s)"
  [ "$2" -le $(( now + 60 )) ] || return 2
  # 啟動得比「寫下名字的時刻」還晚,就是同一個編號的別人
  [ $(( now - up )) -le $(( $2 + 60 )) ] || return 1
}

run_lock_take() {   # $1=描述子 $2=腳本名 $3=治理資料夾 $4=舊版鎖目錄;0=拿到 1=別人正常在跑 2=有問題要人看
  # 分類只決定「讓行」還是「有問題」,兩種都不進場;判錯不會雙開。
  local fd="$1" name="$2" dir="$3" legacy="$4" file old why rc st i=0
  RUN_LOCK_HOLDER_PID=""; RUN_LOCK_HOLDER_START=""; RUN_LOCK_KIND=""; RUN_LOCK_WHY=""; RUN_LOCK_FIX=""
  if [ -e "$legacy" ] || [ -L "$legacy" ]; then _run_lock_legacy "$legacy"; return 2; fi
  if ! file="$(run_lock_path "$name" "$dir")"; then
    _run_lock_problem unusable "算不出鎖檔要放哪,拿不到鎖" "家目錄變數 HOME 要是絕對路徑(現在是「${HOME:-}」),而且要問得到 $dir 的檔案編號"
    return 2
  fi
  if ! why="$(_run_lock_mkdir "${file%/*}")"; then
    _run_lock_problem unusable "放鎖檔的資料夾用不了(${why%%$'\n'*}),拿不到鎖" "${why#*$'\n'}"
    return 2
  fi
  old="$(run_lock_path "$name" "$dir" old)"
  while :; do
    if ! _run_lock_open "$fd" "$file"; then
      _run_lock_problem unusable "鎖檔打不開,或那個位置不是一般檔($file),拿不到鎖" "看那個位置是什麼,清掉或修好權限"
      return 2
    fi
    rc=0
    why="$(python3 -I -c "$_RUN_LOCK_TAKE_PY" run-lock-take "$fd" "$file" "$legacy" "$$" "$old" 2>&1)" || rc=$?
    case "$rc" in 0|14) why="${why#*@@}"; why="${why%%@@*}" ;; esac
    if [ "$rc" -eq 0 ]; then
      [ -z "$why" ] || _run_lock_say "★判不出上一版的 $name 是不是還在跑($old:$why),這次照常跑★——確認沒有舊版在跑之後,把它移開就不會再講:
$(_run_lock_away "$old")" >&2
      RUN_LOCK_FD="$fd"; RUN_LOCK_FILE="$file"; RUN_LOCK_NAME="$name"; RUN_LOCK_DIR="$dir"; RUN_LOCK_SAID=""
      return 0
    fi
    eval "exec $fd>&-"
    case "$rc" in
      11)
        why="$(run_lock_holder "$file")"
        RUN_LOCK_HOLDER_PID="${why% *}"; RUN_LOCK_HOLDER_START="${why#* }"
        st=0; run_lock_holder_state "$RUN_LOCK_HOLDER_PID" "$RUN_LOCK_HOLDER_START" || st=$?
        if [ "$st" -eq 0 ]; then
          _run_lock_say "另一份 $name 正在跑(程序 $RUN_LOCK_HOLDER_PID,$(_run_lock_when "$RUN_LOCK_HOLDER_START") 開始),本次退出——不搶寫紀錄"
          return 1
        fi ;;
      12) ;;     # 開檔到上鎖之間檔被刪掉或換掉:重開一次
      13) _run_lock_legacy "$legacy"; return 2 ;;
      15)
        why="$(run_lock_holder "$old")"
        _run_lock_problem handover "上一版的 $name 還握著舊位置的鎖($old,程序 ${why% *}),這次不跑" "$(_run_lock_ask "$old")"
        return 2 ;;
      14)
        _run_lock_problem unusable "$why($file),拿不到鎖" "看那個檔的權限、磁碟空間與檔案系統"
        return 2 ;;
      *)
        _run_lock_problem unusable "上鎖用的 python3 跑不起來(離開碼 $rc),拿不到鎖($file)" "看 python3 能不能用:${why:-沒有訊息}"
        return 2 ;;
    esac
    # 剛拿到鎖的那份還沒寫下名字也會走到這裡,等它一下(最多 2 秒)再下結論
    i=$((i + 1))
    if [ "$i" -gt 20 ]; then
      if [ "$rc" -eq 12 ]; then
        _run_lock_problem unusable "鎖檔一直被換掉($file),拿不到鎖" "查是誰在刪那個資料夾裡的檔"
      else
        _run_lock_held "$file" "$st"
      fi
      return 2
    fi
    sleep 0.1
  done
}

run_lock_verify() {   # 手上的鎖還是不是大家會去搶的那一把:0=是(或手上沒鎖) 1=不是或判不出。可重複叫,只講一次
  local rc=0
  [ -n "$RUN_LOCK_FD" ] || return 0
  [ -z "$RUN_LOCK_SAID" ] || return 1
  if [ "$(run_lock_path "$RUN_LOCK_NAME" "$RUN_LOCK_DIR" || true)" = "$RUN_LOCK_FILE" ]; then
    python3 -I -c "$_RUN_LOCK_SAME_PY" run-lock-same "$RUN_LOCK_FD" "$RUN_LOCK_FILE" 2>/dev/null || rc=$?
  else
    rc=21       # 治理資料夾整個被換掉,別人算到的已經是另一把
  fi
  case "$rc" in
    0) return 0 ;;
    21) _run_lock_problem replaced "執行中鎖檔被刪掉或換掉了($RUN_LOCK_FILE),這段時間可能有另一份同時跑" "看這段時間的紀錄有沒有兩份交錯,再查是誰動那個檔" ;;
    *) _run_lock_problem replaced "判不出鎖檔有沒有被換過($RUN_LOCK_FILE),當成出事" "看 python3 能不能用(離開碼 $rc)" ;;
  esac
  RUN_LOCK_SAID=1
  return 1
}

run_lock_finish() {   # 收尾:再比對一次,關掉自己的描述子。沒拿到鎖時是空操作
  # 不主動解鎖、也不清名字:子程序還在做事時鎖要留著,後到的那份才講得出原本是誰。
  local rc=0
  [ -n "$RUN_LOCK_FD" ] || return 0
  run_lock_verify || rc=1
  eval "exec $RUN_LOCK_FD>&-"
  RUN_LOCK_FD=""
  return "$rc"
}
