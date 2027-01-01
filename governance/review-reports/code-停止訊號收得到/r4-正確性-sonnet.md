severity: major

上一輪的兩個問題,先回答有沒有修好:

- **①新考題改壞了照樣綠**:指名的部分修好了。我在臨時複本改壞 `reviewer.py`:沒讀成的原文取錯欄、空意見當成沒讀成、輪次倒置、輪次固定為 0、輪號少 1、整個不記沒讀成,六種都會紅。花費那一項仍然改壞了照樣綠,見 F3。
- **②`$PWD`、`$(pwd)`、層數寫錯**:列出來的寫法都抓得到了,但同一類的讀檔仍有寫法能過,見 F1、F2。

### F1 把 `-R 甲/乙` 一律刪掉,連帶放過 `cp -R`、`ls -R` 的相對路徑
severity: major
blocking: 是
引句:「for w in re.findall(r"[^\s\"'=<>();|&]+", re.sub(r" -R [\w-]+/[\w-]+ ", " ", code)):」
依據:file: `scripts/lumos_tests/test_cloud_run.py:939`。把 `bad()` 抽出來,在現有步驟後面多接一行執行:
```
'cp -R configs/ast-grep "$RUNNER_TEMP/rules"' -> []
'ls -R configs/ast-grep | head'              -> []
'cp configs/ast-grep/VERSION "$d/x"'         -> ['configs/ast-grep/VERSION']
```
失敗情境:之後有人在動作裡加一步,把規則資料夾整個複製到暫存夾,寫成相對路徑的 `cp -R configs/ast-grep ...`。考題照綠,雲端試跑因為專案在子資料夾而每台都失敗,正是這支考題要守的事故。只要專案路徑剛好是兩段就中。
建議:只在下載指令的那一行、或只對那幾個固定的「擁有者/專案」做剔除,不要對任何 `-R` 都剔除。並把 `cp -R configs/ast-grep` 加進反例清單。

### F2 沒有名字、名字不在第一個鍵、或跟後面步驟同名的步驟,根本沒被檢查
severity: major
blocking: 是
引句:「text = "\n".join(_ci_test_tools_steps()[1].values())」
依據:file: `scripts/lumos_tests/test_cloud_run.py:945`;切法在 `scripts/lumos_tests/test_056_drift_code.py` 的 `_ci_job_steps`,只收開頭是 `- name:` 的區塊,並用名字當字典的鍵。在記憶體裡改動作檔內容後跑 `bad()`:
```
無名步驟(- shell: bash / run: cat configs/ast-grep/VERSION) 最前、最後 -> (['configs/ast-grep/VERSION'], [])
id 寫在前(- id: x / name: … / run: cat LICENSE)          最前、最後 -> (['configs/ast-grep/VERSION'], [])
同名步驟(插在原步驟之前,run: cat LICENSE)                 最前       -> (['configs/ast-grep/VERSION'], [])
```
三種結果都跟現狀一樣,考題會綠。
失敗情境:加一步 `- shell: bash` 加 `run: cat configs/...`(GitHub 允許步驟沒有名字),雲端試跑整批沒結果,考題沒有反應。現在動作檔的五步都有名字且不重複,所以目前都有檢查到,洞在之後的改動。
建議:這支考題直接檢查 `steps:` 之後的整段原文,`bad()` 本來就會略過註解行。反例要改成插進動作檔原文,現在是接在抽出來的字串後面,測不到切步驟這一層。

### F3 花費加總改成「數場數」,考題照樣全綠
severity: major
blocking: 是
引句:「return {3: [], 6: None}.get(n, [n]), 1, f"第{n}場的原文"」
依據:在臨時複本把 `reviewer.py:106` 的 `sum(usd for _, usd, _ in got.values())` 改成 `len(got)`,跑 `selftest.py t_every_review_lands_in_its_own_cell`,結果 exit 0、「全部通過」。兩段假的 `ask` 每場都回花費 1。
失敗情境:這支考題的檢查名寫著「花費與沒讀成的也對」(`selftest.py:335`),但花費加總壞掉時抓不到,評測報表的花費會錯。影響範圍小,只在報表數字;這裡照「抓不住它宣稱守的錯」定級。
建議:讓 `numbered` 每場回不同的花費(例如回 `n`,預期總和 36)。

### 其他
- **仍看得到但較偏的漏網寫法**(不另列發現):`cat LICENS*`、`find "$PWD" -name VERSION -exec cat {} +` 都回空清單。考題說明只承認「交給別支程式去拼」那一種看不到。
- **合理寫法會被判有問題**:`>/dev/null`、`curl https://…`、`jq . 檔` 都會紅。前兩個符合「要用新寫法先改准許清單」的設計;`jq .` 是因為 `known` 現在含有 `.`。現有動作檔沒有誤判。
- **換執行緒池的做法**:`patched` 離開時會還原成真的 `ThreadPoolExecutor`,單跑那支考題通過,沒看到影響後面考題的路徑。我沒有跑整份 `selftest.py`。
- **無關改動與說明**:這次修補沒有看到夾帶。圖譜新增的那行說「其他一律判有問題」,在 F1、F2 修好前與實際不符。
- **角色卡**:be-api-compat、be-authz 對這次改動不適用,沒有對外 API 或端點。
- **沒做的事**:沒有跑 `takes_all` 的額外變形,這次修補沒改它。帶下載指令字樣的兩個反例被本席的指令守門擋下,沒有實跑;F1 用 `cp`、`ls` 已足以重現。

臨時目錄 `/tmp/lumos-seat-work/code-停止訊號收得到/正確性-sonnet` 已刪除,專案檔案沒有改動。
