severity: minor

這一輪我沒有找到會做出錯行為的缺陷,只有一條 minor。

### C1 叫工具之前的 git 查詢改成固定 20 秒上限後,超大首推沒有補救辦法
severity: minor
blocking: 否
歸因:有證據的修復回歸(讀兩版程式得出;沒有用大型版本庫重現,標 ⚠ 交編排者)
引句:「lst = _lens_git(repo_root, "rev-list", "--parents", *args, timeout=_SS_GIT_EACH)」

- 修前的 `_ss_count` 把 `rev-list` 與 `diff-tree` 的逾時綁在共用截止時間上。`budget_sec` 最多可調到 86400,所以大首推逾時後調高它就能過。
- 修後兩個 git 各固定 20 秒,逾時改丟 `_ss_git_gone`。它不標逾時,`_ss_say_exits` 也不印調高 `budget_sec` 那句,訊息還明寫「跟 budget_sec 無關」。
- 我在這個 repo 實測:4032 筆提交的 `rev-list --parents` 接 `diff-tree --stdin -r --raw --root` 是 0.6 秒,約每秒 6500 筆。
- 照這個速度,約 13 萬筆提交的首推(新遠端、整段歷史)會在這一步被判沒掃。
- 之後唯一的出路是 `LUMOS_SKIP_SECRET_SCAN=1`,也就是整道略過。
- 沒有東西無聲放行,擋下的方向是安全的,只是補救辦法少了一條。
- 修前、修後各是什麼結果,我只讀了兩版 `_ss_count` 的程式。沒有造 13 萬筆的版本庫跑,所以分級停在 minor。
- 作者在計劃裡寫「三萬筆約 1 秒」,量測能支持,但沒量到十萬筆以上的量級。

### 已驗的主張,都沒有發現缺陷

跑過的測試,在本席暫存目錄、`-k` 子集、都通過:
- `secret_scan_multiline_real` 6 項(真 gitleaks)。
- `secret_scan_remote_name_glob`、`secret_scan_config_key_hint`、`secret_scan_group_many_commits`。

三個問題的回答:

**①原問題的修復效果**
- G1(補掃預篩):`generic-api-key` 與 k8s Secret 只換一行,真 gitleaks 都擋得住。我另用二進位檔(PNG、全是 0x01 的檔)、UTF-16 檔、含空白與中文的檔名、`node_modules` 路徑、含 NUL 的檔造了一次手動範圍。補掃沒有出錯,也沒有誤判「沒掃」,只印了 UTF-16 與 NUL 的提醒,離開碼 0。
- G2(共用預算):`_ss_spent(ctx)` 對沒走到叫工具那一步的 ref 回 0。`state["timed_out"]` 與 `avail <= 0` 的檢查移到 `ctx["t_tool"]` 之前。沒東西要掃的 ref 在預算用完後仍判「沒有要掃的」放行,有新內容的 ref 仍判沒掃。
- G5、G6、G7、G4:
  - G5 的 `_levenshtein_le1` 先轉小寫,等於本名的大小寫變體另用 `k.lower() == ...` 抓。
  - G6 的 `_SS_GLOB_CHARS` 檢查放在網址比對之後、`_ss_prefix_peer` 之前。含萬用字元的遠端改走只排除遠端舊值那條路,方向是多掃。
  - G7 的集合判重保住第一次出現的順序。
  - G4 把 `if not spans or not spans[0]` 改成 `if not spans`,`_ss_spans([])` 回的 `([], [])` 是真值,`bisect` 對空清單回 0,結果仍是「否」。

**②修補處的正常、錯誤、相鄰路徑**
- `ctx["avail"]` 在 `_ss_main` 的逾時分支用 `ctx['avail']` 直接取值。我查過所有 `timed_out=True` 的拋出點(約 59519 到 60206 行),全在 `ctx["avail"]` 設好之後,不會 KeyError。
- `_ss_late(deadline)` 拿掉 `None` 判斷。呼叫端都傳真截止時間,測試裡傳 `None` 的那一例是 `late=True` 先短路。
- 狀態檔:預算用完那條 `record=False` 的路徑存的是 0 秒,而且 `timed_out` 保留舊值。
- 還有一個設計面的後果:叫工具之前的 git 查詢不再吃共用預算,所以整次推送的總時間不再有嚴格上限。實際只在 git 卡住時才會累積,是 minor 以下的取捨,計劃有寫明。

**③同一案例修前、修後**
- 同一案例只有 C1(`rev-list` 逾時)。修前可由 `budget_sec` 調高,修後固定 20 秒;這是讀程式得出的,沒有跑。
- 其餘 repair 與 preserve 案例,我只重跑了上面列的子集,沒有拿修前版本逐一對照。

未驗範圍:
- 沒有在修前版本跑修後的新測試。
- 沒有跑 `t_secret_scan_untooled_refs_free`(100 個 ref 要約 2 分鐘)。
- 沒有跑 `tool_refs_share_budget`、`scope_timeout_is_timeout`,只讀了測試的判準。
- 也沒有跑 `scripts/hooks/pre-push`,這一輪它沒有改動。

圖譜鏡頭:
- 派工詞附的固定席節點,這份修補差異只動 `scripts/lumos` 的秘密掃描函式(含 `_ss_count`、`_ss_scope`、`_ss_scan` 等)。沒有碰 `scripts/hooks/pre-push`、`bound-tests-gate`、`guard-kill`、`lumos-cli-read` 這些節點宣稱的 INVARIANT 行為,所以判不影響。
- 「這次新增的殘留」那段寫算不出來,我沒有去翻 `residual-index.json`,這部分未驗。

pitfalls:
- 內建的 7 筆「檔案 handle 有沒有 with」,我核過 59700、59705、59763、59826、60217 這幾處,都是 `with open(...)`,判誤報;59475 與 47599 沒有逐一核。
- `lint:ruff` 的 C901 複雜度告警,涵蓋 `_ss_scan`、`_ss_multiline`、`_ss_main`、`_ss_fingerprints`、`_ss_count`,已有放行檔登記。

臨時目錄 `/tmp/lumos-seat-work/code-秘密掃描與套件弱點接進推送前/正確性-sonnet` 已照派工詞的字面指令刪掉,上層目錄沒動。

severity: minor
