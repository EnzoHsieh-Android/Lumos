severity: major

## A1 覆蓋快取指紋自己再寫一份 ls-tree 解析迴圈,只抽了雜湊
severity: major
blocking: 是(⚠ 判不準,交編排者:計劃〈做法〉1 已明寫理由,但結構上是第二種做法,而專案有「不另寫 ls-tree」的先例規則)
引句:「+    raw = _nodehome_git(rr, "ls-tree", "-r", "-z", "--full-tree", str(at_sha))」

1. 專案已有兩處 ls-tree -r -z 的解析:`_nodehome_list`(`scripts/lumos:50395`,有 oids 與 modes 出參,路徑 NFC 化)和 `_e2e_fingerprint`(`scripts/lumos:47896-47905`,`partition("\t")`、`meta.decode().split()`、`items[pb]=(mode,oid)`)。
2. 新的 `_choice_cov_key` 是第三份解析迴圈,逐行抄 `_e2e_fingerprint` 的形狀(partition、split 三段、存 `items[pb]`)。
3. 作者只把最後的雜湊迴圈抽成 `_tree_items_hash`,「列樹加解析」這半沒共用。同一個計劃稱讚「格式與雜湊沿用 `_e2e_fingerprint`」,卻讓解析各寫一份。
4. 專案對這件事有明文的家規:`scripts/lumos:14825` 的註解寫「不另寫 ls-tree:列樹、解碼、快取都走既有的 `_drift_list`/`_drift_oids`/`_nodehome_list`……原本這裡是專案第四份 ls-tree 解碼」,那是被審查點名過的 F1。
5. 作者的理由(`_choice_tree_oids` 不給模式,也不給符號連結與子模組的編號)成立:`_nodehome_list` 的 oids 只填一般檔(`:50417-50420`)。
6. 但這個理由指向的修法是擴 `_nodehome_list`,例如讓 oids 也填非一般檔,或抽一支共用的「樹項目解析」讓 e2e 與覆蓋指紋都用。現在是新增第三份。
7. 分歧風險:`_choice_cov_key` 對解析失敗回 `(None, 原因)`,`_e2e_fingerprint` 遇到同樣畸形行會直接丟 ValueError。兩份解析已經在錯誤處理上分岔。

## A2 列樹的 git 逾時是自己的預設值,跟同族呼叫端取法不同
severity: minor
blocking: 否(命名與錯誤處理不一致,結構對)
引句:「+    raw = _nodehome_git(rr, "ls-tree", "-r", "-z", "--full-tree", str(at_sha))」

1. 同樣列整棵樹的鄰居:`_e2e_fingerprint` 帶 `timeout=t`(上限 120,有 deadline 時取剩餘預算,`scripts/lumos:47891、47896`);`_choice_tree_oids` 收 `deadline` 並用 `_git_timeout(deadline)`(`scripts/lumos:80182-80192`)。
2. `_choice_cov_key` 沒有時限參數,走 `_nodehome_git` 預設的 20 秒。
3. 上萬檔的大 repo 超過 20 秒就回「列不出被讀版本的樹」,整次不續跑覆蓋快取。同樣的樹在 e2e 那條路有 120 秒。
4. 只有一個呼叫端,可以接受,但上限的取法跟鄰居不同。

## A3 清舊資料夾塞進取資料夾的函式,跟同層的 `_choice_layer_prune` 擺法不對稱
severity: minor
blocking: 否
引句:「+    _choice_cov_prune(rr, key)」

1. 同層姊妹清理 `_choice_layer_prune(rr)` 仍在 `cmd_choice_kill` 開頭呼叫(`scripts/lumos:82325`)。
2. `_choice_cov_prune` 改成藏在 `_choice_cov_dir` 這個「取路徑」函式裡,取路徑的函式多了刪目錄的副作用。
3. 這是計劃〈做法〉2 明確要的(沒開覆蓋不列樹),且只有一個呼叫端(`scripts/lumos:82455`),不致錯。只是兩支 prune 的呼叫位置不再一致。
4. 函式名沒有反映副作用,docstring 有寫。

## A4 `_choice_cov_fresh` 的期限判斷:結構跟鄰居一致,無 finding
已讀,無 finding。

- 專案的期限判斷有兩種:`_home_cache_read(ttl_sec)`(`scripts/lumos:71797-71808`)綁 `~/.cache/lumos` 的私有目錄與屬主權限檢查,不適用於 repo 內的 `.exec`。另一種是 `_FILTER_PROBE_TTL` 那種行內 `time.time() - st.st_mtime <= TTL`(`scripts/lumos:75419`)。
- 新函式屬後者,用 `<=` 與 OSError 當過期,寫法同。不算第二套。
- 常數名 `_CHOICE_COV_TTL_SECS` 跟鄰居的 `_..._TTL`、`_..._TTL_SEC` 後綴不統一,純命名,不列。

## A5 分層與依賴方向:無 finding
已讀,無 finding。

- `_tree_items_hash` 放在 e2e 區(`scripts/lumos:47875`),被後面的覆蓋區呼叫,單檔內往前依賴,沒有跨層直呼私有實作。
- 名稱沒帶 `_e2e_` 前綴,是中性共用函式。
- run 事件欄位 `cov_cached` 走既有三處:型別表 `scripts/lumos:18598`、`cmd_gov` 的 `ck` 欄位清單 `scripts/lumos:18696`、`cov_fields` 寫入。跟 `cov_secs` 等同一條路。
- 讀者面:`cov_cached` 沒有任何讀者消費,只是透傳。計劃〈做法〉6 寫「讀者缺欄讀成 0」,diff 裡沒有對應程式。鄰居 `cov_secs` 的透傳也沒有 `or 0`,所以跟鄰居一致,與計劃字面有落差,交編排者看計劃字面要不要改。
- `cov_fields` 在 `cov == "off"` 時不輸出 `cov_cached`,而 `scripts/lumos:82258` 的預設字典不含它。兩處一致,是計劃明寫的。

## A6 測試裡又多一支包 git 的輔助函式,同一支測試內也沒統一用
severity: minor
blocking: 否
引句:「+def _ccov_git(root, *a, inp=None):」

1. 測試檔已有 `_nh_git(root, *a)`(`scripts/test_lumos.py:69985`,文字模式、不丟例外)與一堆各自的造 repo 輔助函式。新增 `_ccov_git`(位元組、出錯丟例外、可帶 stdin)與 `_ccov_repo`。
2. `_ccov_git` 的 `inp` 參數整份 diff 沒有任何呼叫帶它,是死參數。
3. 同一份新測試 `t_choice_cov_cache_reused_across_doc_commit` 裡,提交 docs 那段直接 `subprocess.run(["git","-C",...])`,沒用同一檔剛新增的 `_ccov_git`。同一批新測試內有兩種呼叫 git 的寫法。
4. 造 repo 的需求(含符號連結與子模組指標)是專案現有輔助函式沒有的,新增 `_ccov_repo` 站得住。重複的是薄薄的 git 包裝。

不對齊共 3 條,其中 major 1 條(A1,⚠ 判不準)

最嚴重:major
blocking 條數:1
