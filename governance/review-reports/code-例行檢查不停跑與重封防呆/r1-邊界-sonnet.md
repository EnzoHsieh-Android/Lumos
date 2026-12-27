severity: minor

逐段讀完審材，沒有找到我認為該判 major 或 blocker 的問題。下面 8 條都是極端輸入下的缺口；除 F6 的輸入是照程式推的，其餘在臨時目錄跑過。

### F1 照貼的 mv 修法會無聲蓋掉既有的 .old 檔
severity: minor
blocking: 否
引句:「mv $q $(_run_lock_quote "$1.old")"」
依據: repro: 假家目錄裡 `.lumos-run-locks` 與 `.lumos-run-locks.old` 都是一般檔，跑 `run_lock_take`，再照貼印出的 `mv`
```
貼完 rc=0; .old 內容:新的        (原本是「上次移開的重要內容」)
```
- 位置：`governance/run-lock.sh:60-61`。
- `.old` 是一般檔時，不論來源是一般檔還是捷徑，`mv` 都直接蓋掉它。捷徑那一例也實測過，`.old` 的內容變成了捷徑。
- `.old` 是指向資料夾的捷徑時（上次搬走的 stow 捷徑，之後又被重建一次），新捷徑會被搬進那個資料夾裡面。
- 訊息寫的是「把它移開」，使用者不會預期東西不見。
- 判 minor 是因為要兩個巧合同時成立。改用帶時間戳的目的名即可。

### F2 鎖資料夾權限 000 或 200 時，原因講錯，照貼的指令也修不好
severity: minor
blocking: 否
引句:「if [ -n "$(find "$1" -prune \( -perm -020 -o -perm -002 \) 2>/dev/null || echo '?')" ]; then」
依據: repro: `chmod 000 ~/.lumos-run-locks`（假家目錄）→ 跑 → 照貼 → 再跑
```
…/.lumos-run-locks 別人也寫得進去),拿不到鎖★——把別人的寫入權限拿掉:
  chmod go-w '…/.lumos-run-locks'
貼完: rc=2 kind=unusable
d---------  … .lumos-run-locks
```
- 位置：`governance/run-lock.sh:68-70`。
- macOS 的 `find` 對讀不到的資料夾回非零，落到 `echo '?'`，於是被報成「別人也寫得進去」。
- `chmod go-w` 什麼都沒改，每天重複同一句。200 同樣如此。
- 權限 100 或 500 會走「鎖檔打不開」那條，沒有可照貼的指令。
- 修法：先查擁有者的 `rwx`，缺了就給 `chmod u+rwx`。

### F3 看門狗把修法指令改壞（路徑含單引號、反斜線或連續空白）
severity: minor
blocking: 否
引句:「note = " ".join(note.replace('"', "").replace("\\", "").split())」
依據: repro: 抽出 `read_health`，餵一份 fix 裡的家目錄是 `/tmp/a  b/o'neil`（兩個空白加單引號）的 partial 紀錄
```
怎麼修:把它移開: mv '/tmp/a b/o'''neil/.lumos-run-locks' '/tmp/a b/o'''neil/.lumos-run-locks.old'。
```
- 位置：`governance/wrapper-watchdog.sh:260`。
- 單引號的跳脫 `'\''` 被拿掉反斜線後引號不成對，兩個空白被併成一個。
- 使用者從通知照貼，指令是語法錯或指到別的路徑。健檢那一側（`_out_clean`）保留引號與反斜線；它另外在 300 字截斷，家目錄極長時第二個路徑會被切掉。
- 中文與單一空白的路徑不受影響。
- 修法：JSON 紀錄用 `json.dumps` 寫出，就不必刪字元。

### F4 「保留題不准放在 repo 裡」的檢查，換個大小寫就繞過
severity: minor
blocking: 否
引句:「if any(folder.resolve().is_relative_to(t) for t in worktrees()):」
依據: repro: 臨時 repo 裡建 `repo/in`，分別用 `repo/in` 與 `REPO/in` 呼叫 `check_seal`
```
CaseError …/repo/in 在這個 repo 裡,保留題不能放這裡
放行 …/REPO/in 實際存在於 repo: True
```
- 位置：`governance/eval/route-benchmark/run.py:153`。
- macOS 預設不分大小寫，`resolve()` 不會把大小寫改正，字串比對就漏掉。這違反計劃範圍 6「不在這個 repo 的任何工作樹裡」。
- 判 minor 是因為要先打到 repo 裡的路徑、又剛好打錯大小寫。編排者若認定這條合約要嚴守，可升級。
- 修法：對 `folder` 與它的每一層父目錄用 `samefile` 比各工作樹。上鎖那邊已經用檔案編號處理同一類問題。

### F5 舊位置是資料夾時，印出的 rm 指令必定失敗
severity: minor
blocking: 否
引句:「rm $(_run_lock_quote "$old")" >&2」
依據: repro: 在舊鎖檔位置建一個資料夾，跑完照貼
```
rm: …/.local/state/lumos/run-locks/probe-….lock: is a directory
貼完 rc=1
```
- 位置：`governance/run-lock.sh:243`。
- 訊息說「把那個檔刪掉就不會再講」。這個情況下刪不掉，之後每次執行都再講一次。
- 測試 `t_run_lock_handover_from_old_place` 有造「是資料夾」的現場，但只查有沒有印「判不出」，沒有照貼。

### F6 平手時用清單長度挑「最差」，長度相同仍看檔案先後
severity: minor
blocking: 否
引句:「worst = max(worst, probs, key=len)」
依據: file: `scripts/lumos:11111`
- 位置：`scripts/lumos:12124`。
- 兩筆平手，A 得 `["backing_missing"]`（缺，rank 4），B 得 `["survived"]`（失敗，rank 0）。長度都是 1，`max` 取先出現的那筆，檔案裡 A 在前就報 missing，蓋掉「沒咬住」。
- 另一例：`["kill_recipe_unbound","kill_weak_only"]`（invalid）因為比較長，會勝過 `["survived"]`（failed）。
- 兩種情況都仍然擋下，只是判定詞與原因隨合併順序改變。同檔已有 `_SECEV_RANK`，照它取最小即可。

### F7 封存資料夾寫不進去或備份寫一半時，丟堆疊或永久卡住
severity: minor
blocking: 否
引句:「spare = target.with_name(f"{lang}-舊題-{hashlib.sha256(old).hexdigest()[:12]}.sealed")」
依據: repro: 資料夾設 0500，先跑 `check_seal` 再跑 `replace_file`
```
0500 事前檢查放行
寫入時: PermissionError
```
- 位置：`governance/eval/route-benchmark/run.py:170-190`。
- `check_seal` 不查能不能寫。整輪證明跑完後，`PermissionError` 沒被 `main` 接住（只接 `CaseError`、`StackError`），印出堆疊而不是「封存沒做完」。
- 照程式推、未實跑：`keep_old` 寫備份時磁碟滿會留下半個 `spare`。之後每次重封都停在「舊題備份不成…內容對不上」，訊息沒說要刪那個檔。

### F8 只跑健檢那次，健檢自己失敗不會被講出來
severity: minor
blocking: 否
引句:「note = "原因:%s。怎麼修:%s。上次完整跑完:%s。" % (d.get("why"), d.get("fix"), d.get("last_full") or "還沒有完整跑完過")」
依據: file: `governance/wrapper-watchdog.sh:355`
- partial 紀錄的 `steps.doctor` 是 5 時，看門狗的 partial 分支排在 `bad` 之前，訊息只有「只跑了健檢」加原因。
- `scripts/lumos` 的 doctor 端同樣讓 partial 分支排在 `_bad_steps` 之前。
- 結果是唯一跑了的那一步失敗，兩邊都不提。測試只驗了健康紀錄裡有記到 5，沒驗有沒有講出來。

### 查過沒問題的
- **家目錄形狀**：帶空白、中文、單引號時，終端印出的 `mv`、`chmod` 引號正確。`HOME=/` 與結尾多斜線算出的鎖路徑可用。
- **舊健康紀錄**：空檔、清單、`null`、`finished_at` 型別不對，`partial_health` 都落到 `last_full=""`。
- **題數與 `--replace`**：7 題停、8 題放行的邊界正確；`--replace` 給 0 或負數會因題數對不上停下。
- **治理帳寫入**：改走 `_ledger_write_once(heal=True)`，仍跟隨捷徑，新建檔權限同舊寫法。
- **證據包**：E066946fc2d0e、E008902253bf6、Ede33d44ac6e9 三處我看是誤報。
  - 誤報: E066946fc2d0e, E008902253bf6, Ede33d44ac6e9 理由:分別是短命子程序裡的讀檔、`with` 包住的寫檔、`finally` 有關閉的描述子。
- **固定席筆記**：清單上的合約（處置閘、guard kill 離開碼與 JSON、翻紅釘前置斷言）這份 diff 沒有動到。排程整跑鎖、看門狗、考題三篇對應的行為變動就是上面各條。
- **沒做的**：沒跑任何既有測試；F6 只讀碼推導。

臨時目錄已用指定的字面指令刪除；repo 內沒有寫任何檔。

最高等級:minor
