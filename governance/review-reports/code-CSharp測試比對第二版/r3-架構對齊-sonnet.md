severity: minor

審查依據是 r3-repair.patch,對照 98bd2800a 版的 `scripts/lumos`(我用 `git show` 取出,行號指該版)。

## 問 1 分層與依賴方向:對齊
- `_tg_pairs(old, new, key)` 只剩一個呼叫端,`_tg_expected_cands` 在 `scripts/lumos:70524`。它透過 `_TG_LANG_OPS[lang]["pair_key"]` 取鍵,不直呼哪個語言的函式。這跟同函式裡 `ops["expected_changed"](a, c, kt)` 同一形狀。
- 我在 `scripts/lumos` 與 `scripts/test_lumos.py` 都沒找到別的 `_tg_pairs` 呼叫。移除的 `kotlin_test` 參數與 `key=None` 沒有遺留呼叫端。
- Kotlin 那格 `"pair_key": _tg_pair_key`(`scripts/lumos:71885`)簽名不變,仍是 `(stmt, kt)`。C# 那格是 `lambda st, kt: _tg_cs_pair_key(st)`。這跟同一列的 `expected_changed` 的包法一樣。所以 Kotlin 呼叫形狀沒有被打亂。
- 刪掉 `red_light` 旗標後,`_tg_rb_compare`(`scripts/lumos:72168`)不再按語言篩。C# 進不了紅燈版靠 `_tg_rb_entry` 的 `_TG_SRC_EXTS` 副檔名檢查(`scripts/lumos:72140`)。這是單一守門點,依賴方向沒變。
- `_tg_cs_skip_ident`(`scripts/lumos:71775` 起)只呼叫既有的 `_tg_cs_split`、`_tg_cs_squash`、`_tg_cs_is_str`,由 `_tg_cs_test_hits` 呼叫。沒有跨層直呼。

## 問 2 命名與錯誤處理:大致對齊,有一處小落差(F1)
- 函式名都用 `_tg_cs_` 前綴(`_tg_cs_skip_ident`、`_tg_cs_if_beyond_tfm`)。判斷式命名也跟鄰居同風格(`_tg_cs_is_str`、`_tg_cs_is_const`)。
- 錯誤處理沒有新做法。兩支新函式都是純函式,回字串或布林,不丟例外,跟鄰居一致。
- 落差在引數樣式的寫法(F1)。

## 問 3 第二種做法:判定不算,但有一處計劃與程式對不上(F2)
- **`_tg_cs_skip_ident` 另寫的具名引數樣式不算第二種做法。**
  - 既有的 `_TG_CS_NAMED_ARG`(`scripts/lumos:70563`)認屬性的 `名字=`,新樣式認呼叫的 `名字:`。兩種是不同的語法,既有的認不出新的。
  - C# 這一段沒有別的地方處理冒號具名引數。`_tg_cs_split_expected` 的做法是丟掉所有字串引數,不認具名。
  - 逐引數拆的方式沿用既有的 `_tg_cs_split`(用法跟 `scripts/lumos:71652`、`71706` 一樣)和 `_tg_cs_squash`,沒有另一套剝字串或切法。
- **`_tg_cs_if_beyond_tfm` 是把原本兩處重複的判法收成一支。** 這是往單一做法靠攏,對齊。`_tg_cs_if_reasons` 與 `_tg_cs_body_if_reasons` 現在共用它。
- **「`_tg_cs_split` 不併進 `_rg_split_args`」的理由跟程式相符。**
  - 計劃寫「呼叫端要拿偏移」。`_tg_cs_skip_ident` 也是拿偏移回原文取字串。
  - `_rg_split_args(s, angle=True, stripped=None)`(`scripts/lumos:65905`)回的是文字。
  - 所以計劃的理由成立,不重報。
- **計劃的裁定:** 計劃那一節的裁定是 `key=None` 走預設分支、收進語言表後沒有呼叫端,因此拿掉。這一輪照做了,沒有偏離。

### F1 跳過呼叫的具名引數樣式寫成函式內的行內正則,不是模組常數
severity: minor
blocking: 否
依據: file: `scripts/lumos:70563`
引句:「nm = re.match(r"@?\w+:(?!:)", arg)     # 呼叫的具名引數(reason: "…");字串外空白已去掉」
1. 鄰居慣例是把樣式放在模組層的 `_TG_CS_*` 常數,例如 `_TG_CS_NAMED_ARG`(`scripts/lumos:70563`)、`_TG_CS_SKIP_ARG`(`70562`)、`_TG_CS_TFM`(`70581`)。本身也只是 minor 的「輸出位置不一致」。
2. 這條樣式是 C# 裡第一個認冒號具名引數的,所以不重複既有功能。
3. 結構是對的,只是放的位置跟鄰居不同。
4. 歸因:有證據的修復回歸(`_tg_cs_skip_ident` 是這一輪新增)。

### F2 計劃兩句話跟程式實際不符,patch 沒有同步改計劃
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對第二版_計劃.md:95`
引句:「+    ident = ("tq/skip-added", owner, "跳過:" + _tg_cs_skip_ident(f, br, m.start(), m.end() - 1, e))」
1. 計劃第 95 行寫「呼叫與 return 那類身分帶整個敘述」,而且「身分法照 `_tg_test_hits`」。
   - Kotlin 的 `_tg_test_hits`(`scripts/lumos:69494`)對 assume 呼叫保留整個敘述,字串內容也保留。
   - C# 新的 `_tg_cs_skip_ident` 會把「整個引數就是一個字串」的理由換成 `""`。只改理由不報,但條件裡的字串照留。
   - 這是跟 Kotlin 不同的行為,計劃沒寫。
   - 這一輪的測試 `t_tq_guard_cs2_r2_skip_condition_strings` 釘住了這個行為,所以不是程式寫錯,是計劃漏寫。
2. 計劃第 64 行還寫「紅燈版只收語言是 `kt` 的」。
   - 刪掉 `red_light` 之後,`_tg_rb_compare` 沒有語言過濾,元組第 7 欄變成 `_lang` 不再使用。
   - 實際擋 C# 的是副檔名檢查,這一輪的測試也釘住它(列 `tq/redbase-unreadable`)。
   - 效果跟計劃相同,機制不同。
3. 歸因:有證據的修復回歸(兩處都是這一輪改程式沒同步計劃)。

## 修補鏡頭核對(20054b9ce → 98bd2800a)
- **配對鍵改必填:**
  - 呼叫端只剩一處,Kotlin 與 C# 都走同一個 lambda 包法。
  - Kotlin 那格的簽名沒變,沒有讓 Kotlin 一側不一致。
- **刪 `red_light`:** 語言表兩列都拿掉了這個鍵,說明註解那一行也同步刪除。我沒找到殘留的 `red_light` 讀取點。
- **殘留問答:** 派工詞要求逐條答的「這次新增的殘留」沒算出來。我在 `r3-repair.patch` 的治理帳段落只看到 canary、escape、governance-log 的新增列,沒有殘留決策。所以我答不了「有沒有換編號或改字重問」,這點交編排者。
- **⚠ 交編排者:**
  - 計劃第 64 行的措辭,要不要改成「由副檔名檢查擋 C#」,是文字取捨。
  - `_tg_cs_skip_ident` 把理由字串抹掉這一點,是否要寫進計劃第 95 行,也是文字取捨。

不對齊共 2 條,其中 major 0 條
總結:最高等級 minor

我建的臨時目錄 `/tmp/lumos-seat-work/code-CSharp測試比對第二版/架構對齊-sonnet` 已刪。我取出的 `/tmp/lumos_head.py` 也一併刪了。
