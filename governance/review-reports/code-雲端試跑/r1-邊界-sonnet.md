severity: major

## F1 — 以 `++ ` 開頭的新增行繞過本機路徑與 email 檢查
severity: major
blocking: 是
引句:「if ln.startswith("+++ "):」
依據: repro: 在臨時小專案把下面兩種行各自加進 `a.md`(`HOME` 是本機家目錄,git email 設 `someone@example.org`),再呼叫 `cloud_run.scan(root, base, tree, patch)`
```
# pa: "see $HOME/x someone@example.org"
# pb: "++ see $HOME/x someone@example.org"
pa 'see'
  scan STOP: a.md 新增的內容裡有本機家目錄的路徑,不送
pb '++ '
  scan: PASS(放行)
```
- **原因**:內容是 `++ …` 的新增行,在差異裡長成 `+++ …`。它被當成檔頭,只拿來更新 `now`,不做私密字串檢查。
- **後果**:本機路徑或 email 會被公開,違反 S9。實際會踩到的例子是測試資料或筆記裡貼了合併差異。
- **最小修法**:照 `published_text` 的做法記住是否已進入 `@@` 段。段內的 `+` 行一律檢查,只有段外的 `+++ ` 才當檔頭。補一個 `++ ` 開頭行的測試。

## F2 — 跑多久只估目標那一支,實際 `-k` 是子字串比對
severity: major
blocking: 是
引句:「need = max(sum(secs.get(s["unit"], 0.0) + START_SECS for s in steps) for steps in plan(req))」
依據: repro: `too_long(repo根, {"of":0,"units":["t_lint"],"repeat":20,"machines":1,"mode":"none"})`,再用 `governance/test-durations.json` 加總所有名字含 `t_lint` 的測試
```
too_long 放行,回傳 []
工具估計(分) 8.8
-k t_lint 實際(分) 365.7
```
- **原因**:雲端用 `-k <名>` 跑,執行器的條件是 `_args.keyword in t.__name__`。
- **實際規模**:`t_lint` 選中 130 支,`t_guard` 86 支,`t_guard_kill` 30 支,`t_codeloop_check` 24 支(一次多約 20 分)。
- **後果**:本該擋下的請求照送,雲端跑到 41 分停手,只拿到「判不出」,最多白佔 4 台。違反 S3「算起來跑不完時不送」。
- **附帶**:計劃寫「同名字串撈到的別支紅只註明」,但 `judge_row` 對單支測試只留目標那一支,別支的紅完全沒有註明。上面那組資料若讓別支紅 2 條,回傳是 `('過', '')`。
- **最小修法**:估時改成加總 `known_tests` 裡所有含該子字串的測試,`build` 手上本來就有 `known`。更徹底的做法是讓執行器支援完全比對。

## F3 — 改壞非 Python 檔時,常被誤判成「Python 檔編不過」
severity: minor
blocking: 否
引句:「python = [f for f in touched if req["mode"] == "break" and _compiles(f)]」
依據: repro: 用 `break_tree` 加 `make_patch`,再對乾淨複本呼叫 `_apply(..., mode="break")`
```
cfg.json   ({"limit": 20} 拿掉右括號)
  apply STOP: 改壞之後的 Python 檔編不過,測試會紅也不算抓到;換一種改法
flag.txt   (enabled 換成 not enabled at all)
  apply STOP: (同上)
v.toml     (limit = 20 改成 limit : = 20)
  apply STOP: (同上)
```
- **原因**:判斷「是不是 Python 檔」的方法是改之前能不能 `compile`。JSON、單字文字檔、只有 `#` 標題的 Markdown 都編得過。
- **後果**:這些檔的改壞驗證跑不了,訊息也指錯方向。計劃寫的是「別種語言的檔做不到這一步」,應該照跑。
- **最小修法**:只對副檔名 `.py`,或第一行是 python shebang 的檔做編譯檢查。

## F4 — 檔案改成符號連結(類型改變)時整趟送不出去
severity: minor
blocking: 否
引句:「if len(names) != len(texts):」
依據: repro: 已追蹤的 `a.txt` 刪掉後建成同名符號連結,再跑 `diff_tree`、`make_patch`、`scan`
```
  scan STOP: 要公開的檔跟差異對不起來,掃不了,不送
```
- **原因**:類型改變時 `diff-tree -p` 對同一個檔出兩段 `diff --git`(刪除加新增),`--name-only` 只列一次。
- **後果**:方向是擋下,沒有外洩風險,但合法改動送不了,訊息也看不出原因。
- **最小修法**:`published_text` 把檔頭相同的相鄰兩段併成一份,或改成照檔頭檔名分組。

## F5 — 中性檔名會被使用者的同名檔蓋掉,漏掃秘密
severity: minor
blocking: 否
引句:「for n in (name.encode("utf-8", "surrogateescape"), b"cloud-run-%d.txt" % i))」
依據: repro: `a/package-lock.json` 放一把假 gitlab token,同時新增根目錄的 `cloud-run-0.txt`(內容無害),再呼叫 `scan`
```
對照(只有 package-lock.json)
  scan STOP: 掃到像秘密的內容,不送:cloud-run-0.txt:6(gitlab-pat)
撞名(使用者檔排後)
  scan: PASS(放行)
```
- **原因**:第 1 支檔的原檔名 `cloud-run-0.txt` 在索引裡覆蓋了第 0 支檔的中性副本。第 0 支若是掃描工具會略過的檔名,就沒有任何一份被掃到。
- **情境**:很刻意,要剛好有這個檔名,所以列低。
- **最小修法**:中性副本放進原檔名不可能用到的目錄,例如先確認前綴不在 `names` 裡。

## 試過沒出問題的
- **送差異**:中文與帶空白檔名、刪除、只改權限、空檔、無結尾換行、CRLF、改名都能掃描並在乾淨複本套用成功。`eol=crlf`、`core.autocrlf`、`diff.noprefix`、`diff.suppressBlankEmpty`、子模組指標也是。
- **其他 git 狀況**:sparse checkout 與淺複製能正常算差異與掃描。
- **內容像差異標頭**:內容以 `diff --git`、`@@`、`--`、`++` 開頭時,`published_text` 切得對。
- **請求解析**:超深巢狀與超大數字都回「請求不合規」。

## 證據包
- **E2311b831ff0b、Ec276da665982(資源)**:誤報。兩處都用 `with` 開檔,父程序的把手會關。
- **E6a36cfcb7a7a、Ee3cb74f7dd90(效能)**:誤報。是有時限的輪詢間隔。
- **py-eventloop**:不適用,沒有 asyncio。
- **py-external**:`gh` 走主程式既有的包裝。本機 git 與掃描的子程序沒有另設逾時,我沒看到具體失敗情境。
- **py-hotpath、py-memory**:次數與台數有上限。`_tail`、`_how` 整份讀日誌,我沒實測大日誌。
- **py-parallel**:兩個分片各寫各的日誌與摘要檔,共用同一個 `TMPDIR`,我沒看到衝突。
- **秘密掃描來源**:證據包標「沒檢查(off)」,不代表乾淨。
- **固定席筆記**:這次沒有附,無可逐條回答。

## 沒查的
- **`--shard` 的跳過判定**:分片只要有任何一支跳過就判不出。正式分片在 ubuntu 上是否本來就有跳過,我沒能確認,因為審查席不能讀線上紀錄。建議作者合併前拿一趟正式檢查的 `skipped_names` 對一下;若有固定跳過,`--shard` 會永遠判不出。

實驗目錄 `/tmp/lumos-seat-work/code-雲端試跑/邊界-sonnet` 已刪除,我沒有改動 repo 裡的檔。

共 5 條,blocking 2 條
