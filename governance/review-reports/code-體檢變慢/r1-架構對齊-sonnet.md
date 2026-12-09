severity: minor

我沒有建過臨時目錄,做完仍照派工詞跑了那行刪除指令(目錄本來就不存在)。我沒改被審工作樹,也沒跑測試。圖譜鏡頭那一段派工詞沒附固定席節點,所以沒逐條答。

### F1 審查帳讀法多了一支自己的 `_door_map`,規格閘族已有現成讀法
severity: minor
blocking: 否
引句:「def _door_map(env): """規格閘留痕裡每條迴圈(NFC)最後一次判的門 {迴圈: 門};一次讀完整本審查帳。」
file: `scripts/lumos:17687`(`_spec_gate_ledger_index`,同一本 `.canary-log.jsonl`,收一個已讀好的 index)
file: `scripts/lumos:17326`(`_spec_gate_latest_records(env, index=None)`)

`_door_map` 沿用 `_door_for_loop` 原本的手寫讀法:`_ledger_lines` 加 `json.loads` 加自己的 `except`。規格閘這一族讀同一本帳的標準寫法是 `_spec_gate_ledger_index`,它走 `_canary_ledger_rows`,一次讀完並按迴圈分組。體檢同一段上方已經呼叫 `_spec_gate_latest_records(env)`。

結構是對的:整段只讀一次,失敗時退回空表。但專案裡讀這本帳的寫法因此多了一份。原本的 `_door_for_loop` 已經是獨立讀法,所以這不算新引入,只是延伸。

### F2 新增的收表參數名跟鄰居不同
severity: minor
blocking: 否
引句:「def _door_for_loop(env, loop_id, doors=None):」
file: `scripts/lumos:17326`(鄰居叫 `index=None`)

鄰居收「已讀好的表」的參數叫 `index`,這裡叫 `doors`。名稱是否對得上取決於讀者怎麼看,但「收現成表、不給就自己讀」的語意跟鄰居一致,所以只算命名差異。

### 三問

1. **分層與依賴方向:對齊。**
   - 三處共用都放在使用端旁邊:`_s5_box`、`_doors_box`、`_n_tree`,用閉包加「空 list 當盒子、用到才建」,跟 run_doctor 既有的 `warn_box`(`scripts/lumos:29041`)同一種寫法。
   - 呼叫方向沒變:`run_doctor` 呼叫 `_clause_bindings_for`、`_door_for_loop`、`_notelines_range_added`,沒有新的跨層直呼。
   - `_ns_batch_diffs` 走 `_ns_git`,再走 `_lens_git`,跟 `_ns_diff` 同一條線,沒有新的 git 包裝。
   - 旗標常數 `_NS_DIFF_ARGS` 緊貼在 `_DIFF_PIN_HUNK_ARGS` 後面,是同一種「旗標只留一份」的寫法。

2. **命名與錯誤處理:大致對齊,只有 F2 一處。**
   - `_ns_batch_diffs` 失敗回 `None`、「問成但沒有差異」回空表,跟 `_nodehome_cat_blobs`、`_nodehome_cat_sizes` 的「git 跑不起來回 None、輸出對不上整批當判不了」一致。
   - `_ns_git` 多收 `data=` 是順著 `_lens_git` 既有的 `data` 參數轉發,沒有另開寫法。
   - `get_index` 收函式而不是值,跟鄰居收值的參數(如 `index`)不同。計劃〈做法〉已寫明理由:建不起來時要讓每篇各自拿到那個錯。屬於有理由的差異,不列。

3. **第二種做法:除 F1 外沒有。**
   - 快取:`hay_for.def_names` 掛在回傳函式上,跟 `methods_for.profile_of`(`scripts/lumos:26728`)同形。集合由 `_platform_test_index` 自己擁有,判讀端 `_hay_has_def` 只讀。
   - 批次 git:沿用「一個行程讀很多個」的 `cat-file --batch` 思路。計劃的 PRIOR-ART 也明列了這一點。
   - 筆記寫法:WHY 行的 `[出處:][因:][不選:][代價:][test:]` 跟鄰近 WHY 行格式一致。計劃 `lands_in` 列的五篇都有對應的 WHY 行(規格閘、check-n-recomputable、筆記內容閘、loop-convergence-recording、test-profile-multiplatform)。
   - 測試:兩支新測試用 `m._lens_git = spy` 再還原的寫法,跟既有測試(`scripts/test_lumos.py:65483`)同一種。

不對齊共 2 條,其中 major 0 條
