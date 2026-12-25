severity: major

以下重現指令都是我實際跑過的腳本節錄。開頭共用這一段,跑在自己的臨時目錄:

```
W=Path("/tmp/lumos-seat-work/code-雲端試跑/通才-sonnet")
spec=importlib.util.spec_from_file_location("cr","/Users/enzo/orca/workspaces/lumos-toolchain/cloud-run-exec/scripts/cloud_run.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
```

## F1 — 接近上限的請求送得出去,之後永遠接不回、也判不了
severity: major
blocking: 是
引句:「        req = check_request((store / f"{rid}.json").read_text(encoding="utf-8"))」
依據: repro: `python3.14 r.py`(建一個單行長度貼近 65000 的差異請求,經 `m._write_json` 落地後再 `m.check_request`)

```
送出的字數 64999
送出端檢查:收下
落地檔字數 65017
接回: 請求不合規:超過 65000 字
```

- **原因**:送出端檢查的是單行 `json.dumps(req)`。`_write_json` 落地時用 `indent=1`,檔案會多出換行與縮排。`finish` 再拿這個較長的原文去套同一個字數上限。
- **後果**:差異大到請求落在上限前幾十字內時,GitHub 照跑、內容照樣公開,但 `send` 尾端的 `finish` 和之後的 `wait` 都回「擋下」,結果永遠拿不到,違反 S6。
- **查證**:讀 `_write_json`、`cmd_send`、`finish`,再跑上面的重現。
- **最小修法**:落地檔寫送出的那個原字串;或讀回後先 `json.loads`,再用 `json.dumps` 轉回緊湊形式才檢查。

## F2 — 耗時估計只算那一支,實際 `-k` 會跑所有名字含它的測試
severity: major
blocking: 是
引句:「        secs = {u: float(table[u]) for u in req["units"] if u in table}」
依據: rule:Projects/雲端試跑_計劃#S3

```
too_long 放行: []
估: 9.7 分;-k 實際撈到 29 支,約 90 分;上限 38
```

- **輸入**:`--test t_guard_kill --repeat 8 --machines 1`。
- **原因**:雲端用 `-k t_guard_kill` 跑,這是子字串比對,會撈到 29 支。估計只用同名那一支的 62 秒。
- **後果**:本該「算起來跑不完時不送」,實際送出,跑到 41 分鐘時限被砍,整趟判不出,白佔機器。
- **查證**:直接叫 `m.too_long`,再從 `governance/test-durations.json` 加總所有名字含該字串的項目。
- **最小修法**:每個單位的秒數改成加總表上所有 `u in name` 的項目。

## F3 — 改壞非 Python 檔時,只要原檔剛好編得過 Python,就被誤判「編不過」
severity: major
blocking: 是
引句:「    python = [f for f in touched if req["mode"] == "break" and _compiles(f)]」
依據: repro: `m.break_tree(repo, base, "cfg.json", '"block"', '"block",,')`,接著 `m._apply(repo, rq)`;`cfg.json` 內容是 `{"gate": "block"}`

```
改壞 cfg.json: 改壞之後的 Python 檔編不過,測試會紅也不算抓到;換一種改法
```

- **原因**:判斷「是不是 Python 檔」用的是「改之前能不能 `compile`」。JSON 物件是合法的 Python 運算式,很多單行的 `key: value` YAML 也是合法的標註敘述。
- **後果**:改壞設定檔或流程檔來驗測試時,改壞的那幾次一次都不跑,回判不出,訊息還說它是 Python 檔。
- **與計劃不符**:計劃寫的是只編譯改到的 Python 檔,別種語言做不到這一步。
- **最小修法**:只挑副檔名是 `.py`,或第一行 shebang 含 `python` 的檔,再要求改完仍編得過。

## F4 — 「一條斷言都沒有」的紅被當成斷言失敗,改壞驗證會說「抓得到」
severity: major
blocking: 是
引句:「    return "逾時" if f"✗ TIMEOUT {unit}:" in text else "例外" if f"✗ {unit} EXCEPTION:" in text else "斷言"」
依據: rule:Projects/雲端試跑_計劃#S7

`m._how(log, "t_add")`,log 內含執行器真正會印的 `✗ t_add: 跑完了但一條斷言都沒有(沒驗過≠通過)`:

```
零斷言的紅被認成: 斷言
```

- **輸入**:改壞讓被測函式回空清單,測試的迴圈一次都沒進,一條 `check` 都沒跑。
- **走到哪裡**:`test_lumos.py` 記成紅 1。`_how` 認不得這一行,落到預設的「斷言」。
- **後果**:`judge` 回「抓得到」,但沒有任何斷言抓到它。S7 要求改壞後全部因斷言失敗而紅。
- **最小修法**:反過來認。log 裡有 `✗ FAILED {unit}(` 才算斷言,其他一律算非斷言。

## F5 — 新增行的內容以 `++ ` 開頭時,跳過家目錄與 email 檢查
severity: major
blocking: 是
引句:「        if ln.startswith("+++ "):」
依據: rule:Projects/雲端試跑_計劃#S9

把 `_scan_commit`、`judge_scan`、秘密掃描子程序換成假的,只驗私人字串這一段。差異裡的新增行內容是 `++ <家目錄>/secret-dir`:

```
++ 開頭那行帶家目錄:放行
```

- **原因**:內容以 `++ ` 開頭的新增行,在差異裡長成 `+++ ...`,被當成檔頭,只拿來更新 `now`,不做檢查。
- **後果**:帶本機路徑或 email 的行會公開,收不回來。觸發面窄,例如提交內嵌的差異片段。
- **最小修法**:跟 `published_text` 一樣追蹤是否已進入 `@@` 段。`+++ ` 只在段外才當檔頭。

## F6 — 掃到秘密時可能指向不存在的中性檔名,使用者找不到是哪支檔
severity: minor
blocking: 否
引句:「        rows += b"".join(b"100644 %s\t%s\0" % (blob, n) for n in (name.encode("utf-8", "surrogateescape"), b"cloud-run-%d.txt" % i))」
依據: repro: 在臨時 repo 的 `package-lock.json` 放假權杖,跑 `m.diff_tree` 後叫真的 `m.scan`

```
掃到像秘密的內容,不送:cloud-run-0.txt:6(github-pat)
```

- **後果**:鎖定檔、svg 這類只有中性那份命中的檔,訊息完全沒有真檔名。行號也是合成文字的行號,不是原檔的。同時改很多檔時,無從下手。
- **最小修法**:`_scan_commit` 一併回傳「中性名 → 原檔名」的對照,`judge_scan` 印訊息前換回原檔名,並註明行號是送出片段內的行號。

## F7 — 計劃範圍 7 的技能推送指令表沒有更新
severity: minor
blocking: 否
引句:「python3.14 scripts/cloud_run.py send --test t_某支測試 --repeat 27 --machines 3」
依據: file: `docs/lumos-toolchain-knowledge/Projects/雲端試跑_計劃.md:62`

- **問題**:範圍 7 列了「技能的推送指令表」。在 `skills/` 底下搜 `cloud_run` 和「雲端試跑」是 0 筆。
- **後果**:只靠技能查指令的會談不知道有這條路。
- **最小修法**:在 lumos-project-notes 的推送指令表補一行。如果決定不補,就改計劃。

派工詞尾端這次沒有附固定席筆記或證據包,沒有要逐條回答的項目。它提到的 `.warming` 鎖檔目前不存在,我沒有動任何東西。

我沒有跑 `test_lumos.py` 的任何測試。曾有一次指令被席位掛鉤擋下(查本機 GitHub 命令列版本),我沒有重試,改讀上游原始碼確認結果檔下載的資料夾形狀,那一點沒有問題。自己的臨時目錄已照指定指令刪除。

共 7 條,blocking 5 條
