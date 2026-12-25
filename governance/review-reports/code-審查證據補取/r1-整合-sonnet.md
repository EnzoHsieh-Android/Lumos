severity: major

## F1 補取失敗時,派工掛鉤把證據包段整段默默丟掉

severity: major

blocking: 是

引句:「"dispatch-lens": {},」

file: `scripts/hooks/claude/dispatch-lens-hook.py:614`

依據: repro: 在稀疏複本裡占住 git 索引鎖,讓補取失敗,再用真掛鉤跑一次帶 `LUMOS-EVIDENCE:` 的派工詞

1. 輸入:稀疏工作樹;派工詞帶 `LUMOS-IMPACT:` 與指向 `code-雲端檢查恢復綠燈b/r1-evidence.json` 的 `LUMOS-EVIDENCE:`;該資料夾沒取出,而且補取會失敗(鎖被占、離線抓不到物件、磁碟滿都算)。
2. 走法:掛鉤叫 `lumos dispatch-lens … --evidence=…`。入口把關在指令執行前就回 2,標準輸出是空的。
3. 掛鉤第 614 行把「rc2 加空輸出」當成舊版 lumos,拿掉 `--evidence=` 和角色卡旗標重叫一次。第二次的參數裡沒有證據路徑,把關放行。
4. 結果:派工詞附上了圖譜段,但沒有證據包段,也沒有「證據包沒附上」那一行。審查員和編排者都不知道證據包掉了。
5. 這違反手冊現有的承諾「讀不到只附一行「證據包沒附上」、派工照常」,也違反這次「擋下並講清楚」的目標。真正的原因只出現在 stderr,除錯訊息還寫成「多半是舊版」。
6. 同一次重叫也會拿掉 `--role-cards` 與 `--arch-target`。
7. 可行的修法:`dispatch-lens` 遇到補取失敗時不在入口整支擋,讓既有的「證據包沒附上」那條路講出來;或讓掛鉤能分辨「擋下」和「不認旗標」。

重現(占住 `.git/index.lock`,掛鉤的 `lumos` 指向複本那一份):

```
# 直接叫指令
rc=2
擋下:code-雲端檢查恢復綠燈b 的審查證據沒取出,補不到(還缺 12 份)。
  git 說:fatal: Unable to create '…/c/.git/index.lock': File exists.

# 經掛鉤(LUMOS_HOOK_DEBUG=1)
[dispatch-lens-hook] lumos 不認選配旗標(rc2、沒輸出),多半是舊版;拿掉 --role-cards/--arch-target/--evidence= 重叫一次
[dispatch-lens-hook] 已附 8 篇(固定席 44,主線 main)
# 附加後的派工詞:5932 字,只有固定席節點,沒有任何一行「[證據包]」
```

## F2 精簡版主程式帶了把關、沒帶模組,稀疏工作樹裡每支指令都擋,指的解法也沒用

severity: minor

blocking: 否

引句:「跑 lumos update 把工具檔更新成同一版;從還沒有這個模組的舊版更新上來要跑兩次。」

file: `scripts/slim-gen.py:318`

依據: repro: `python3.14 scripts/slim-gen.py --outfile <暫存>/dist/scripts/lumos`,再於有證據沒取出的工作樹跑 `python3.14 <暫存>/dist/scripts/lumos search 審查`

1. 精簡版主程式由 `scripts/lumos` 生成,`_evidence_gate` 保留下來了,交付包裡卻沒有 `evidence_sparse.py`(`dist/scripts/` 只有 `lumos`)。
2. 在稀疏而且有證據沒取出的工作樹,`search` 這類跟證據無關的指令一律回 2。這支分支之前它們是能跑的。
3. 訊息叫人跑 `lumos update`。精簡版的 `update` 走 `slim/update_cmd.py`,只拉 `~/.lumos-slim` 再重跑它的安裝器,永遠拿不到這個模組,照做沒有用。
4. 觸發條件窄:要同時是精簡版使用者、repo 裡有受版控的審查證據、又開了稀疏取出,所以標 minor。第二步讓工作樹自動變瘦之後,這個情況會變多。

```
擋下:…/c 有審查證據沒取出,負責補取的模組卻用不了(配套檔缺少或不是一般檔案:evidence_sparse.py)。
  跑 lumos update 把工具檔更新成同一版;從還沒有這個模組的舊版更新上來要跑兩次。
rc=2
```

## F3 手冊那條測試在消費專案一定紅

severity: major

blocking: 是

引句:「[S16] 當讀手冊,系統應找得到補取失敗時的處理步驟 [scope:8] [test:t_evsp_docs]」

file: `scripts/lumos_tests/test_evidence_sparse.py:826`

依據: repro: 照 `_VENDORED_ALL` 把工具檔裝進空的 git 專案(測試總檔用 `_suite_bundle` 組),在裡面跑 `python3.14 scripts/test_lumos.py -k t_evsp_docs --serial`

1. `t_evsp_docs` 直接讀 `skills/lumos-project-notes/commands/06-代碼審與推送.md`,沒有先呼叫 `_need_src`。
2. 測試套件會隨 `lumos update` 裝進消費專案,那裡沒有 `skills/`,這條就拋例外變紅,不是略過。
3. 這正是固定席節點 `Issues/vendored測試套件在消費端假紅` 修過的那一類。同一支測試檔的 `t_evsp_samples_live_in_fixtures` 有加守衛,只漏了這條。
4. 修法:開頭加 `_need_src("skills/lumos-project-notes/commands/06-代碼審與推送.md")`。
5. 我在消費端版面另外跑了 `t_evsp_registry`、`t_evsp_push_gate`、`t_evsp_module` 三組,都綠;其他 `t_evsp_*` 沒在消費端版面跑。

```
  ✗ t_evsp_docs EXCEPTION: [Errno 2] No such file or directory: '…/consumer/skills/lumos-project-notes/commands/06-代碼審與推送.md'
0 passed, 1 failed
```

## F4 「完整工作樹不會多開任何 git」在掛鉤環境裡不成立

severity: minor

blocking: 否

引句:「完整的工作樹不會多開任何 git;開過稀疏取出的」

file: `scripts/lumos:117041`

依據: repro: 在沒開稀疏取出的小專案,PATH 前面放一支記錄參數的假 git,跑 `GIT_EDITOR=vi python3.14 scripts/lumos search a`

1. `_evidence_tree` 在判斷是不是稀疏之前就先呼叫 `_ledger_inherited(root)`。
2. 環境裡只要有任何 `GIT_` 開頭的變數(掛鉤裡一定有),那支函式就會開 `git rev-parse --local-env-vars`。
3. 行為結果不受影響,只是 `Systems/審查證據補取` 這句話寫過頭。把取變數名挪到真的要跑 git 時才做,或改掉這句。

```
# 不帶 GIT_ 變數:記到 1 行;帶 GIT_EDITOR 後的記錄內容
rev-parse --local-env-vars
```

(第一次不帶變數時我只數了行數、沒印內容,那 1 行是什麼指令沒有查。所以「不帶變數時完全不開 git」這半句我沒有驗證,本條只主張帶變數時會多開上面這一支。)

## 證據包逐筆

- Eb67ca222e0db(ruff C901):複雜度提醒,不是行為錯誤,不另報。
- 誤報: E3506760ea913 理由:那是等檔案鎖的輪詢,有 60 秒上限。
- 誤報: E0b6483d54831 理由:單次執行的命令列工具,每支指令開始時清掉全域快取;併發類在本 repo 判範圍外。
- Efd5da2dd1c6e(py-eventloop):同意 na,沒有事件迴圈。
- E876b46d7022a(py-external):大致同意 na。部分複製的版本庫補取時會向遠端抓物件,計劃的〈實務隱患〉已寫明;補取不設上限是刻意的。

## 固定席節點

- `Issues/vendored測試套件在消費端假紅`:**會破壞**,見 F3。
- `Systems/lumos-cli-read`(search 濾掉 superseded):不影響,查詢邏輯沒動;稀疏樹裡只有模組缺了才會擋,見 F2。
- `Systems/design-loop`(處置閘第五步):不影響判準。問閘多了一步補取,條款判定本身沒改。
- `Systems/guard-kill`(離開碼優先序、JSON 純淨):不影響。guard 各子指令登記為不需要,補取訊息也只走 stderr。
- `Systems/bound-tests-gate`(合約測試紅就擋):不影響。`code-loop check` 登記為不需要,它擋下時回 1。
- `Systems/lumos-cli-lifecycle`(重注入保留標記外內容):不影響。工具清單多一支檔,卸載走同一份清單。
- `Systems/pitfalls-code-loop`、`Systems/loop-convergence-recording`:帳的格式沒改;證據包的派工路徑受 F1 影響。
- 其餘超出上限只列名的節點我沒有逐篇打開。

## 立場鏡頭核對結果

- **安裝與名單**:工具清單、簽章名單、兩支提交掛鉤白名單、CI 的 3.9 語法檢查都接上了。
- **簽章尚未核可**:在被審版本跑 `anchor verify` 是紅的,列出 `evidence_sparse.py`、`test_evidence_sparse.py` 沒簽,另有兩支掛鉤和四支測試分檔對不上。推送前需要使用者簽,這一步我沒有代做,也不算成發現。
- **舊主程式配新模組**:舊版不會載入它,沒有影響。
- **新主程式缺模組**:完整版主程式照設計處理;精簡版見 F2。
- **每週回放**:`replay_weekly.py` 走 `lumos loop replay`,會先過入口把關,rc2 記成錯誤,跟計劃一致。
- **GitHub 工作流程**:沒看到直接讀證據的步驟。
- **S1–S22**:我沒有逐條跑它們綁的測試,只跑了上面提到的幾組。

## 收尾事項

- 我的目錄 `/tmp/lumos-seat-work/code-審查證據補取/整合-sonnet` 已用指定的字面指令刪掉。
- F3 第一次重現時沒有改 `TMPDIR`,測試紅了之後留下一個現場:`/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-g82tmo9q`。它在我的目錄外,照席位規定我沒刪,請編排者處理。
- 主工作區沒有改動。

最高等級:major(F1、F3)。

結束
