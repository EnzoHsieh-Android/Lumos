severity: major

鎖檔 `…c1db…json.warming` 不存在,沒有要處理的鎖。對照用的是 `37caa77bf:scripts/lumos`(diff 的基底版),下面的行號都是那一版的行號。

## 問 1 分層與依賴方向:大致對齊,有兩處小偏差
- 對齊:
  - 新碼放在 `_tg_*` 區段內,規則引擎(`_tg_fn_cands`、`_tg_fn_findings`、`_tg_expected_cands`)經 `_TG_LANG_OPS` 取判讀函式。語言鍵 `kotlin`/`csharp` 與 `_CHOICE_LANGS`(`scripts/lumos:99182`)同一套,符合代裁 7。
  - 底層只借 `_strip_c_comments(csharp=True)`、`_rg_bracket_map`、`_cs_test_attr_pattern`、`_cs_strip_spans`、`_TG_TRY`、`_tg_cond_if_regions`、`_tg_path_join`。這三個底層是計劃〈為什麼比對自己讀 C#〉明講要共用的;`_tg_path_join`、`_cs_choice_test_name`、`_choice_lang_exts`、`_cs_strip_spans`、`_TG_TRY`、`_tg_cond_if_regions` 不在那三個之內,屬於額外的借用(`_cs_choice_test_name` 計劃範圍 3 另有寫)。
  - 沒有碰 `_so_cs_functions`(`scripts/lumos:19914`),符合代裁 5、8。
  - 誠實層的依賴方向跟原本一樣,`_unseen_files` 沒反向依賴比對層。
- 不對齊:見 F4(`_unseen_files` 內寫死 `.cs`、三個呼叫端各抄一份接線)和 F3(語言表契約不齊、引擎裡寫死 `lang == "kotlin"`)。

## 問 2 命名與錯誤處理:對齊
- `_tg_cs_*` 函式和 `_TG_CS_*` 常數沿用 `_tg_`/`_TG_` 前綴。`_tg_kt_*` 是新的子前綴,但 `_tg_rb_*` 已有先例。
- 判得了嗎用回傳旗標,對照 `_tg_functions`(`scripts/lumos:69077`)。
- 讀不出、太大、超長行用 `tq/too-large`、`tq/unreadable`、`tq/unparsable` 候選,截止時間丟 `TimeoutError`,都跟 `_tg_analyze` 一致。
- `_tg_cs_compared` 的 memo 與「例外 → 回 None 全部照列」跟 `_unseen_files`(`scripts/lumos:106235`)的處理一致。
- 輸出外來字串仍經 `_tg_cand` 的 `_out_clean` 和 `_kill_esc`。
- 唯一不齊是 `_tg_kind` 的文件字串沒跟上,見 F6。

## 問 3 第二種做法:一條 major,其餘為 minor 或 ⚠

### F1 同一個「字串外空白整理」寫了三支,既有的 `_tg_ws_keep_strings` 也沒對照
severity: major
blocking: 是
依據: file: `scripts/lumos:69557`
引句:「def _tg_cs_text(kr, mk, a, b):」
1. `_tg_cs_text(kr, mk, a, b)` 與 `_tg_cs_squash(keep, mask, a, b, collapse=True)` 的迴圈本體逐行相同:字串外空白壓一格、去頭尾、字串原樣。兩支都是這份 diff 新增的。
2. `_tg_cs_nows(text)` 又是同一件事(字串外空白全去),還自己重建一次 `_cs_strip_spans` 的字串遮罩。這段遮罩邏輯與 `_tg_cs_prep` 裡重複。
3. 既有 `_tg_ws_keep_strings`(`scripts/lumos:69557`)的文件字串寫著「掃描迴圈用 `_tg_ident` 那一支(r4 架構對齊席)」。專案之前就要求這類掃描只留一支。
4. 計劃只裁定「C# 自己讀」(代裁 5、7、8),沒裁定在 C# 這邊同一個工具函式可以有三份。代裁 10 也只說 `sig` 改用保留字串版,跟這條無關。
5. 要用 C# 字串遮罩所以不能直接呼叫 `_tg_ws_keep_strings`,這個理由成立。但該收成一支:`_tg_cs_squash(collapse=...)` 加上讓 `_tg_cs_nows` 呼叫它。

### F2 ⚠ `_tg_cs_split` 是另一支頂層逗號切分,既有 `_rg_split_args` 已有同功能
severity: minor
blocking: 否
依據: file: `scripts/lumos:65902`
引句:「def _tg_cs_split(blank, a, b, bmap):」
1. Kotlin 的 `_tg_call_parts`(`scripts/lumos:69207`)用 `_rg_split_args(…, angle=False, stripped=…)` 切引數。C# 這邊另寫一支回 `(起, 迄)` 的切法,多一條「`<` 只在緊接識別字時才算角括號」的規則。
2. 需要偏移量、需要認泛型逗號,這兩個理由真實。計劃〈r2 摘要〉只寫「C# 自寫拆呼叫(泛型…)」,沒寫為什麼不在 `_rg_split_args` 加參數。
3. 這是鄰居本身有兩種寫法(`angle=True`/`False`)的灰區,交編排者裁:要嘛在計劃補一句理由,要嘛讓 `_tg_cs_split` 當共用切法。

### F3 語言表契約不齊,引擎裡仍寫死 `lang == "kotlin"`
severity: minor
blocking: 否
依據: file: `scripts/lumos:69836`
引句:「key = None if lang == "kotlin" else ops["pair_key"]」
1. 表旁註解與計劃都寫「每格兩語言同簽名、同回傳形狀」,但 `pair_key` 的 Kotlin 格是 `None`,引擎要特判。
2. `_tg_rb_compare` 也寫死字面量 `lang == "kotlin"`(diff 的 `by_path` 那行)。
3. `presence_only` 的 Kotlin 格是 `lambda f, spans: False`。這個只是填空,可接受。
4. 正確做法是 Kotlin 格填一支包 `_tg_pair_key(st, kt)` 的函式,引擎不再判語言名。

### F4 誠實層:通用函式內寫死 `.cs`,三個呼叫端各抄一份接線
severity: minor
blocking: 否
依據: file: `scripts/lumos:106235`
引句:「if compared is not None and ext == ".cs" and path in compared:」
1. `_unseen_files` 是 choice、guard、lint 三格共用的通用函式,參數都是語言中立的(`seen_exts`)。新增的 `compared` 卻在函式內綁死 `.cs`。要語言中立就只判 `path in compared`。
2. 原本呼叫端是一行 `_unseen_guard_lines(_unseen_files(...))`。現在 lint-new、`cmd_test_guard`、`_codeloop_unseen_step` 三處各自重複「算 deadline 與 memo → `_tg_cs_compared` → `_unseen_files(compared=…)` → 讀 `umemo.get("cs_compared_err")`」。memo 鍵名 `cs_compared_err` 外洩到三個呼叫端。
3. 收成一支 helper(例如 `_unseen_guard(root, rng, deadline)` 回 `(res, err)`),和既有「一格一次呼叫」的形狀一致。

### F5 `_tg_cs_rows_cands` 複製了 `_tg_analyze` 迴圈裡的太大、超長行區塊
severity: minor
blocking: 否
依據: file: `scripts/lumos:69740`
引句:「extra=f"有一行超過 {_TG_MAX_LINE_CHARS} 字,那幾行沒比對,其餘照比"))」
1. `_tg_analyze` 的 `TOOLARGE/UNREADABLE` 分支和超長行分支,在 C# 版逐行再寫一次(`_tg_cs_rows_cands`)。
2. 計劃範圍 3 裁定 C# 另開一次讀、用自己的額度,所以迴圈分開是被接受的。重複的只是候選組法那幾行。
3. 可以把候選組法抽成共用小函式,Kotlin 與 C# 兩邊呼叫,避免之後改一邊漏另一邊。

### F6 `_tg_kind` 文件字串沒跟上新回傳值 `"cs"`
severity: minor
blocking: 否
依據: file: `scripts/lumos:69498`
引句:「return "cs"                    # 要讀內容才知道是不是測試檔(有測試屬性才比,_tg_cs_is_test_text)」
1. `_tg_kind` 文件字串仍寫 `'test'|'main'|'image'|None`,實際多了 `"cs"`。`_tg_sort_changes` 的回傳說明也沒提。
2. 同一份 diff 裡,`_tg_kinds` 的文件字串有更新,這支沒有。

不對齊共 6 條,其中 major 1 條

(已照指示刪掉 `/tmp/lumos-seat-work/code-CSharp測試比對第二版/架構對齊-sonnet`,別席的 `整合-sonnet`、`邊界-sonnet` 沒動。)
