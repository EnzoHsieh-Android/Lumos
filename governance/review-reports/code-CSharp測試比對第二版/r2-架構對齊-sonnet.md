severity: minor

## 問 1 分層與依賴方向:基本對齊,有一處計劃文字與程式不符

對齊的部分:
- 新碼放的位置跟鄰居一樣。
  - `_tg_whole_file_cand`、`_tg_long_line_cand` 放在 `_tg_analyze` 與 `_tg_cs_rows_cands` 之間,跟 `_tg_cand` 一族同層。
  - Kotlin 迴圈(`_tg_analyze`)與 C# 迴圈(`_tg_cs_rows_cands`)都往同一支函式呼叫,沒有誰直呼誰。
  - `_tg_cs_side` 是 C# 側的路徑守門,對應 Kotlin 在 `_tg_test_file` 用 `_tg_kind(old|new) == "test"` 擋掉非測試路徑的做法(`scripts/lumos:69918`、`scripts/lumos:69919`)。
- `_unseen_guard_files` 在誠實層裡呼叫 `_TG_SRC_EXTS` 與 `_tg_cs_compared`。舊的三個呼叫端本來就是這樣直接引用,方向沒變,只是收成一支。
- `_unseen_files` 拿掉 `ext == ".cs"` 的判斷後,`compared` 變成不分語言的集合。它仍由呼叫端傳入,沒有往下層偷跑 C# 專屬邏輯。
- `_tg_cs_body_if_reasons` 與 `_tg_cs_if_reasons` 在 `_tg_cs_not_run` 裡並列呼叫,層次相同。

不對齊的部分見 F1(`_tg_pairs` 與計劃文字)。

## 問 2 命名與錯誤處理:對齊

- 命名全部符合 `_tg_` / `_tg_cs_` 前綴(`_tg_cs_string_mask`、`_tg_cs_side`、`_tg_cs_body_if_reasons`、`_tg_whole_file_cand`、`_tg_long_line_cand`)。`_unseen_guard_files` 跟既有 `_unseen_files`、`_unseen_guard_lines` 同一前綴族。
- 語言表新增的 `red_light` 鍵是小寫字串鍵,跟其他格同形。`pair_key` 在 C# 用 `lambda st, kt: _tg_cs_pair_key(st)` 吃掉多餘的 `kt`,跟同表既有的 `"expected_changed": lambda a, c, kt: ...` 是同一個先例。
- 錯誤處理沿用既有方式:`_tg_cs_compared` 仍是 `fail(原因)` 加 `memo["cs_compared_err"]`,TOOLARGE/UNREADABLE 仍用字串哨兵,沒有新增例外型別。
- `_tg_cs_body_if_reasons` 在函式內 `import bisect`,跟 `_tg_cs_catch_no_fail`、`_tg_cs_test_hits` 同寫法。
- 測試新增的輔助與暫改常數用 `try/finally` 還原,跟 `scripts/test_lumos.py:194451` 一帶一致。測試用的 `_tqg_cs*`、`_tqg_gate_repo`、`_sit_repo` 都是既有輔助。

不對齊的部分見 F2(同一條規則寫兩份)。

## 問 3 第二種做法

沒有引入原本沒有的第二套工具。
- `_tg_cs_squash` 取代原本的 `_tg_cs_text`,並接管 `_tg_cs_nows` 與 `_tg_cs_norm`。這是把 C# 內部三處同功能的字串外空白整理收成一支,方向是減少重複。
- `_tg_cs_string_mask` 沿用既有的 `_cs_strip_spans`。
- C# 保留自己的遮罩式整理,不借 Kotlin 的 `_tg_ws_keep_strings`(它走 `_tg_ident` 掃描,`scripts/lumos:69573`),原因是 C# 有逐字遮罩與 `@""`、`$""` 等字串形式。計劃第 91 行已說明 C# 判讀自己寫、只共用底層,所以照計劃不重報。
- `_tg_cs_split` 不併進 `_rg_split_args` 的理由(計劃第 91 行:要回偏移、C# 的 `<` 規則不同)跟程式一致,沒有不符。
- `_tg_cs_test_hits` 裡跳過身分用 `re.sub(r"\s+", "", sb[...])`,對的是已抹掉字串的判讀文字(`_tg_cs_parse` 的 `"sig"` 也是同寫法),不算第二種做法。

### F1 `_tg_pairs` 的預設分支沒有呼叫端了,計劃第 97 行描述跟程式不符
severity: minor
blocking: 否
依據: file: `scripts/lumos:69387`
引句:「for a, c in _tg_pairs(so, sn, kt, key=lambda st: ops["pair_key"](st, kt)):」
1. 修前 Kotlin 傳 `key=None`,走 `_tg_pairs` 內部的 `_tg_pair_key(st, kotlin_test)` 預設分支。修後兩語言都傳 `key=lambda`,Kotlin 的呼叫形狀變了。
2. `scripts/lumos:69393` 的 `if key is None else key(st)` 分支現在全 repo 沒有呼叫端。我只搜到 `scripts/lumos:70523` 這一處呼叫,`scripts/test_lumos.py` 也沒有直接呼叫 `_tg_pairs`。
3. 計劃 `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對第二版_計劃.md:97` 寫「`None` 照舊用 `_tg_pair_key`,C# 傳 `_tg_cs_split_expected` 取鍵的那支」。實際上 C# 傳的是 `_tg_cs_pair_key`,而且 `None` 已不是 Kotlin 的路徑。計劃這句沒跟著這輪修補更新。
4. 歸因:有證據的修復回歸(這輪把 `pair_key` 收進語言表時造成)。

### F2 「只含目標框架符號的 #if 條件不報」這條規則在兩個函式各寫一份
severity: minor
blocking: 否
依據: file: `scripts/lumos:71489`
引句:「if c in outer or not re.sub(r"[!&|()\s]", "", _TG_CS_TFM.sub("", c)):」
1. 同一條規則已經在 `_tg_cs_if_reasons`(`scripts/lumos:71489` 附近)寫成 `rest = _TG_CS_TFM.sub("", c)` 加 `re.sub(r"[!&|()\s]", "", rest)`。新函式把它整句複製了一份,docstring 自己也寫「同 `_tg_cs_if_reasons`」。
2. 這輪修補的主題就是把重複收成一支(`_tg_cs_squash`、`_unseen_guard_files`、`_tg_whole_file_cand`),這裡卻新增一份,跟同輪做法不一致。
3. 影響:日後調整「哪些符號不算」只改一處,另一處會漂移,而且沒有測試綁住兩處同步。
4. 歸因:有證據的修復回歸(這輪新增的函式)。

## Kotlin 那一側的呼叫形狀(修補鏡頭)

- 受影響的只有 F1 一處。
- 其他 Kotlin 呼叫端都沒變:
  - `_tg_analyze` 的 Kotlin 迴圈只是把兩段內嵌的 `_tg_cand` 換成共用函式,參數與結果等價。
  - `_TG_LANG_OPS["kotlin"]["pair_key"]` 從 `None` 改成 `_tg_pair_key`,簽名 `(stmt, kotlin_test)` 與新的 `ops["pair_key"](st, kt)` 對得上。
  - `_tg_rb_compare` 的 `lang == "kotlin"` 改成 `_TG_LANG_OPS[lang]["red_light"]`。`_tg_test_file` 寫死 `"kotlin"`、`_tg_cs_test_file` 寫 `"csharp"`,兩個字串都在表裡,不會 KeyError。

不對齊共 2 條,其中 major 0 條
總結:最高等級 minor

我只讀、沒有寫檔也沒有開臨時目錄,所以沒有東西可刪;派工詞給的 `rm -rf` 那行沒有跑。
