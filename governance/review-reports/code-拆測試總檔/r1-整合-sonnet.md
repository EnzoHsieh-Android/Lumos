severity: major

## F1 切檔之後,跨檔同名變數的守衛一定變紅(全是誤報),第二個合併請求過不了

severity: major
blocking: 是
依據: repro: `git clone --shared` 到臨時目錄 → `python3.14 scripts/suite_split.py split` → `python3.14 scripts/test_lumos.py -k t_tsplit_module_names_once`

```
切成 142 個分檔,測試 5253 支
✓ 8401 個頂層單位的原文與語法樹都相同,測試 5253 支、先後相同,分在 142 個分檔
  ✗ 沒有變數在兩個檔各賦值一次  CTL:test_134_swift_module.py 與 test_135_guard_kill.py、CTL:test_134_swift_module.py 與 test_136_situation_rule.py、_inf:test_105_choice_kill.py 與 test_135_guard_kill.py、a:test_014_android_native.py 與 test_017_android_e2e.py、a:test_014_android_native.py 與 test_054_guard_settle.py、…
  ✗ FAILED t_tsplit_module_names_once(1 條斷言)
0 passed, 1 failed
```

引句:「# 只解析行首的賦值那一行的名字,不整份解析(整套 17MB 要半分鐘)」

- **原因**:`t_tsplit_module_names_once`(現在在 `scripts/test_lumos.py:238380`,切完在 `test_142_secgap_diff.py`)逐行看行首有沒有 `名字 =`,分不出那一行是不是在三引號字串裡。
- **數量**:用同一套判法在切好的樹上重算,有 51 個名字被判撞名。抽查 6 處(`_E2E_FAKE_ADB`、`_MS_FAKE_ADB`、`_FC_RUNNER`、`_CKP_APPEND`、`_MC_RUNNER`、`_MCB_RUNNER`),全在假腳本字串裡。改用語法樹比對最外層賦值,只剩 `i`、`n` 兩個名字,看起來是推導式的迴圈變數(這點是推斷)。
- **為什麼現在看不到**:還沒切時只有一個檔,這支永遠綠,而且沒有任何造假資料的正反案例。
- **反方向也會漏**:`X: dict = {}` 這種帶型別註記的寫法,以及縮在 `if` 裡的賦值,都不會被抓。
- **後果**:第二個合併請求只跑切檔程式就會紅。驗證筆記寫「因為搬移而紅的有 0 支」,那次只跑到一半多,這支排在最後面的分檔。
- **其他拆檔測試**:同一棵切好的樹上,其餘 `t_tsplit_*` 逐支跑都綠。

## F2 照手冊現在就開主題分檔,測試變紅,切檔程式與舊分支接法也都拒絕

severity: major
blocking: 是
依據: repro: 在 3f5c3539 的複本照手冊建 `scripts/lumos_tests/test_newtopic.py`(一支 `t_zz_newtopic`),再跑下面兩條

```
$ python3.14 scripts/test_lumos.py -k t_tsplit_growth_reminders
  ✗ S15 有分檔時入口不放測試  t_canary_findings、t_canary_negative_findings_rejected、t_loop_gate、…
3 passed, 1 failed
$ python3.14 scripts/suite_split.py split
擋下:scripts/lumos_tests 已經存在;要重切先把總檔還原成主線那版並移走這個資料夾   (rc=2)
```

引句:「**新功能的測試開一個主題分檔 `scripts/lumos_tests/test_<主題>.py`**(小寫英數與底線、不帶編號);改既有行為就改原本那個分檔。」

- **時間差**:這段手冊(`commands/03-寫回圖譜.md` 第 62–63 行)跟第一個合併請求一起上主線,但測試要到第二個才搬。中間任何分支照著做,就會碰到上面兩個擋。
- **切檔卡住**:只要有一條這種分支先合進主線,第二個合併請求的 `split` 就跑不了。
- **舊分支接不了**:那條分支如果同時改了總檔裡的既有測試,之後接主線時 `carry` 會回「這條分支已經有分檔了,照一般衝突解就好」(`suite_split.py:245`),只能手解整份總檔。這一點是讀程式得出,沒有實跑。
- **同段的範例指令**:`test-quality scan scripts/test_lumos.py scripts/lumos_tests` 在現在這版回 rc=2(資料夾不存在;總檔另外超過 10 MiB 上限)。切完後分檔都掃得到。
- **修法方向**:手冊的〈新測試放哪〉改到第二個合併請求才放,或寫明搬移前不要開分檔。

## F3 主線拆完後,歷史合併重演程式會把入口的內容算到別的分檔頭上

severity: minor
blocking: 否
依據: repro: 在切好並提交的複本匯入 `merge_replay`,跑 `m.cut(m.owners('HEAD'), <入口的 blob>)`

```
6 ['scripts/lumos_tests/test_066_note_shape.py', 'scripts/lumos_tests/test_105_choice_kill.py', 'scripts/lumos_tests/test_113_choice_kill.py', 'scripts/lumos_tests/test_125_secret_scan.py', 'scripts/lumos_tests/test_136_situation_rule.py', 'scripts/test_lumos.py']
```

引句:「名字 → 分檔。主線拆過了就讀分檔;還沒拆就照界線表切現在的總檔。」

- 入口裡沒有任何屬於那 5 個分檔的內容,`cut` 卻回了 5 個分檔鍵。
- `replay` 之後用 `**parts.get(...)` 合併,這些假指紋會蓋掉該分檔真正的 blob 編號。
- 原因同 F1:`owners` 把字串裡的 `spec = ` 之類也當成名字。
- 影響是 2027-02-15 那次回頭量的衝突數會失真;這次 116 次的數字不受影響(當時主線還沒拆)。

## F4 效能表態掛的測試守不住它宣稱的事

severity: minor
blocking: 否
依據: E Ef346573f6e5f
引句:「WHY:整份總檔不一次解析,先粗切成約兩千行再解析 [出處:[[Projects/拆測試總檔_計劃]]〈依據來源〉] [因:17MB 一次解析要半分鐘,時間隨長度平方成長] [test:t_tsplit_split_and_verify]」

- `py-hotpath satisfied` 與這條 WHY 都指向 `t_tsplit_split_and_verify`,它用的是幾十行的小總檔,沒有量時間,也沒量切點。
- 把 `units()` 的 `chunk=2000` 改成極大值(等於整份一次解析),這支照樣會綠。這是讀程式判斷,沒有實做改壞。
- 實際行為沒問題:實測 `split` 約 6 秒、`verify` 約 11 秒。

## 走過且沒發現問題的部分(不算發現)

- **舊分支接法**:從 837ae9342 開一條改總檔的分支,接切好的主線。照手冊跑 `carry`(約 33 秒,rc 0)、`anchor approve`、提交、`verify`,全部通過。提交後只剩 `docs/.ledger/` 的帳本沒加。
- **消費專案單檔包**:切好之後組出的單檔包,`--list` 是 5253 支,跟來源相同。
- **直接讀總檔原文的地方**:掛鉤裡三處 `grep` 只探旗標字樣,旗標留在入口。線上檢查的編譯與語法警告兩步都加了分檔。
- **其他受檔名影響的守衛**:`t_nogo_light_review_text_gone`、`t_metric_criteria_drift_guard` 在切好的樹上是綠的。
- **沒做的事**:沒跑整套,只逐支跑 `-k`;併發類照派工詞不審。
- **臨時目錄**:本席目錄已刪。第一次跑紅時執行器另留了一份現場在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-zdokitcp`,在本席目錄之外,我沒刪,請編排者處理。

## 固定席

**證據包棧別題**
- `Efd5da2dd1c6e`(eventloop):同意不適用,沒有 async。
- `E876b46d7022a`(external):同意,只呼叫本機 git,失敗就停。
- `Eec3e726527a6`(memory):同意。
- `Ec13ee3166176`(parallel):併發類不審。
- `Ef346573f6e5f`(hotpath):見 F4。

**固定席節點**
- **anchor-integrity**:這次主要改的就是它。`t_tsplit_tamper_each_blocked` 31 條全綠,沒看到比單檔清單弱的路徑。
- **lumos-cli-lifecycle**(re-inject 合約):diff 沒碰紀律區塊的改寫邏輯,不影響。
- **bound-tests-gate**(合約測試真跑):`run_cmd` 仍是入口加 `-k`,分檔裡的測試照樣跑得到,不影響。
- **guard-kill**(rc 優先序、`--json` 單行):diff 沒改這段程式,筆記只改回頭條件寫法,不影響。
- **lumos-cli-read**(search 排除 superseded):沒碰搜尋,不影響。
- **測試執行器**:分檔載入與 `--list`、`-k`、`--shard` 實跑正常。F1 是新增守衛的問題。
- **pitfalls-code-loop**:只改風險掃描讀簽章名單的方式,改走共用函式,例外照舊被接住,不影響判級。
- **code-loop守衛main-direct盲區**:推送掛鉤只改簽章那一段,沒動分支判定,不影響。
- 只列名的其他節點沒有逐篇讀。

**新增殘留**
- 機器段說算不出來,我自己查了:`governance/residual-index.json` 與 `docs/.governance-log.jsonl` 在這個範圍內沒有改動,快照裡也沒有新增的 `residual-ask` 列。
- 所以沒有新殘留要逐條答,也沒有換編號、改字重問或第二代理的問題可核。

總結:最高嚴重度 major(F1、F2 要擋)。
