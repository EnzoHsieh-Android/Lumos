severity: minor

## F1 掛鉤簽章衝突或還沒簽時,驗簽叫人去登記一支早就登記過的掛鉤
severity: minor
blocking: 否
依據: repro: 在 646ff807 的複本裡用 `_ts_repo()` 建臨時 repo,在 `governance/anchors/scripts/hooks/pre-push.json` 開頭塞一行 `<<<<<<< HEAD`,再跑 `anchor verify`
```
✗ anchor verify 失敗——驗證器(測試/檢查腳本)跟核可過的簽章對不上:
  簽章 governance/anchors/scripts/hooks/pre-push 讀不懂(可能還有合併衝突標記)
  scripts/hooks 底下多了 1 支沒登記的檔:scripts/hooks/pre-push
  掛鉤是自己加的 → 先寫進 scripts/lumos 的 ANCHOR_FILES 再核可
```
引句:「msgs += more + extra + (["掛鉤是自己加的 → 先寫進 scripts/lumos 的 ANCHOR_FILES 再核可"] if extra else []) + _anchor_layout_problems(root)」

file: `scripts/lumos:_anchor_split_problems`

- **原因**:`live` 只收「簽章讀得懂且有指紋」的檔。簽章有衝突標記、或掛鉤還沒簽,都會被當成「沒登記」。
- **後果**:`pre-push` 本來就在 `ANCHOR_FILES` 裡。兩條分支都改掛鉤、簽章撞在一起時,接手的人會照提示去改 `scripts/lumos`。正確做法只是再核可一次。
- **歸因**:有證據的修復回歸。同一個現場在 3f5c3539 只印「讀不懂」那一行,646ff807 多出上面後兩行。

## F2 推送掛鉤把 git 的警告當成「簽名檔改了沒提交」
severity: minor
blocking: 否
依據: repro: 用 `_ppc_repo()` 建臨時 repo 並提交一份簽章,補上 `skills/lumos-project-notes/`,建 `governance/anchors/locked/` 後 `chmod 0`,新舊兩版 `scripts/hooks/pre-push` 各跑一次
```
git status rc=0 stdout='' stderr="warning: could not open directory 'governance/anchors/locked/': Permission denied"
646ff807: rc=1「擋下:簽名檔改過了但沒提交,這樣推上去 CI 一定紅。」
3f5c3539: rc=0(沒有簽名檔那段,全套測試照跑)
```
引句:「if ! _BASELINE_DIRTY="$(git -C "$REPO_ROOT" status --porcelain --untracked-files=all -- $_BASELINE 2>&1)"; then」

file: `scripts/hooks/pre-push`(簽名檔有沒有提交那一段)

- **原因**:`2>&1` 把 git 成功時寫到標準錯誤的字也收進變數,只要非空就擋。
- **後果**:擋下訊息講「改過了但沒提交」,照印的 `git add` 與提交指令做也解不掉,而且看不到那句警告。觸發條件窄,要 git 成功又吐警告。
- **歸因**:有證據的修復回歸,兩版結果如上。

## F3 `scripts/lumos` 還有衝突標記時,`carry --check` 噴 traceback 並回 1
severity: minor
blocking: 否
依據: repro: 合併現場跑完 `carry` 後,把 `suite_split.py` 複製到一個放著含衝突標記 `lumos` 的資料夾,執行 `python3.14 <該處>/suite_split.py --root <臨時 repo> carry --check`
```
rc=1
  File ".../tool/lumos", line 2
    <<<<<<< HEAD
    ^^
SyntaxError: invalid syntax
```
引句:「"""工作目錄裡有哪些分檔:用主程式那份收檔規則,不另寫一份(有不認得的東西會丟 ValueError)。"""」

file: `scripts/suite_split.py:_part_rels`

- **原因**:`--check` 現在會執行工作目錄裡的 `scripts/lumos`,而 `main` 只接 `SplitError`、`OSError`、`ValueError`。
- **情境**:舊分支接主線時,`scripts/lumos` 也可能撞到。先解完測試檔就照手冊跑 `--check`,會拿到離開碼 1。
- **後果**:手冊把 1 解釋成「兩邊改到同一段」,接手的人會去找測試檔的衝突。
- **歸因**:有證據的修復回歸。同一步驟在 3f5c3539 回 0 並印「測試 4 支」。

## F4 入口輔助函式的字串裡有 `def t_…`,`carry` 一律擋,提示的解法也無效
severity: minor
blocking: 否
依據: repro: 用 `_ts_old_branch()`,讓分支在入口既有的 `mkvault` 裡加一段三引號字串,其中一行是 `def t_fixture():`,重新合併後先跑 `carry`,再跑 `carry --new-file mine`
```
(1, '✗ 測試 t_fixture 會落在入口,入口不放測試;重跑 carry 加 --new-file <主題>,把新加的收進自己的分檔(…)')
(1, 同一句)
```
引句:「names = lambda t: set(re.findall(r"(?m)^def (t_\w+)", t))      # noqa: E731」

file: `scripts/suite_split.py:_entry_strays`

- **原因**:這道檢查逐行比對原文,分不出字串。`--new-file` 只搬新名字的單位,改過的舊輔助函式留在入口,所以照提示重跑還是擋。讀程式可知 `--check` 也走同一道。
- **同類**:重演腳本與撞名守衛已因同一形狀改用語法樹。現成的 `test_names(units(...))` 可用。
- **歸因**:有證據的修復回歸。同一現場在 3f5c3539 回 0 並搬成功。

## 三問

**① 原問題的修復效果**
- 在 646ff807 單支跑了三支,全綠:`t_tsplit_carry_writes_checked`(8 過)、`t_tsplit_tamper_each_blocked`(35 過)、`t_tsplit_prepush_unsaved_signature`(5 過)。
- 這三支沒有拿去對修前程式跑,「修前紅、修後綠」未判定。
- `r1-fix.json` 列的其他案例沒跑,未判定。

**② 修補處的正常、錯誤與相鄰路徑**
- 正常路徑:646ff807 上 `anchor verify` 回 0,17 個檔一致;上面三支測試的正常情境成立。
- 錯誤與相鄰路徑:有 F1 到 F4 四處。
- 不寫整體無回歸保證。全套、CI、`merge_replay.py`、`_anchor_write_sig` 與 `_keys_suite_select` 的行為都沒有實跑。

**③ 同一案例修前、修後**:見各條的歸因。

## 從手冊走一遍的結果
- **新測試放哪**:`scripts/lumos_tests/` 現在不存在,`03-寫回圖譜.md` 已寫明照舊加在總檔,沒撞牆。
- **改完怎麼簽**:讀手冊與程式,指令一致。撞牆點只有 F1 的誤導提示。
- **舊分支怎麼接**:`carry` 的順序照抄可走。撞牆點是 F3、F4。
- **直接讀 `scripts/test_lumos.py` 的地方**:
  - `ci.yml` 的兩道編譯都含分檔。
  - `pre-push` 是執行入口或探旗標,分檔由入口載入。
  - `governance/eval/historical_*` 讀的是釘住的歷史提交。
  - 沒看到拆完後會安靜少看分檔的案例。
  - pre-commit 與 post-commit 的豁免清單沒列 `scripts/lumos_tests/`。那份清單是給消費專案用的,消費專案只裝單檔。

## 棧別效能表態
`py-eventloop`、`py-parallel`、`py-external`、`py-memory` 的不適用,以及 `py-hotpath` 的已滿足,我沒找到反例。`t_tsplit_big_file_in_pieces` 依差異內容有斷言每段解析行數上限;這支我沒有實跑。

## 固定席
- **`anchor-integrity`**:判模式多看分檔資料夾、補回掛鉤名單檢查、寫簽章前查路徑,方向都符合節點新增的 WHY 與 PITFALL。F1 是附帶的訊息問題,不放寬把關。
- **`code-loop守衛main-direct盲區`**:不影響。`pre-push` 這次只改簽名檔那兩段,沒動 code-loop 判定。
- **`lumos-cli-lifecycle`**:不影響 re-inject 合約,修補差異沒碰注入邏輯。
- **`測試執行器`**:修補只改 `_keys_suite_select` 的分檔收集,改用主程式同一份規則,沒看到影響。
- **`bound-tests-gate`**:不影響。修補沒改綁定測試的解析與執行。
- **`guard-kill`**:不影響 rc 優先序與 JSON 純度,修補沒碰。
- **`lumos-cli-read`**:不影響 search 的 superseded 過濾,修補沒碰。
- **`pitfalls-code-loop`**:不影響,修補沒改分級與審查閘。
- **其餘只列名的節點**:沒有逐篇打開;就修補差異的檔案看,沒看到觸及它們各自的機制。
- **新增殘留**:比對 `837ae934..646ff807`,`governance/residual-index.json` 沒有改動,`docs/.ledger` 的差異裡沒有 residual 字樣。所以沒有換編號或改字重問的問答,也沒有第二代理要核對。

本席的臨時目錄(含為跑修前版本重建的那一次)都已用指定的字面指令刪除。

總結:四條,最高為 minor。
