severity: minor

## 1. 分層與依賴方向:對齊
- `_tg_cond_cb_regions` 還在原來那一層,只被 `_tg_conditional` 呼叫(`scripts/lumos:70320`)。
- 新增的 `_TG_COND_PAIR` 跟同組常數 `_TG_COND_IF`、`_TG_COND_CB`、`_TG_COND_ELSE_END` 放在一起(`scripts/lumos:70162-70169`),用 `.match(sb, pos)` 的方式跟 `_TG_COND_IF.match(sb, nn.start())`(`scripts/lumos:70245`)一致。
- 測試端 `_tsig_docs_problems` 改走 `_kt_template_sections(m, text)`,這是專案既有的切段入口,沒有自己手切字串(`scripts/test_lumos.py:143835`;同類用法在 `scripts/test_lumos.py:144023`、`144312`)。
- 沒有跨層直呼。
- 上一輪那個「手切 `## T4 `」的第二種做法,這一輪已經收回到既有入口。

## 2. 命名與錯誤處理:大致對齊,一處小差異
- 常數與函式的前綴 `_TG_COND_*`、`_tg_cond_*` 跟鄰居同一套。
- `_tg_cond_cb_regions` 和 `_tg_conditional` 都是回傳區間或布林,沒有丟例外,錯誤處理方式跟鄰居一樣。
- 測試名稱與 `★改壞★`、`★對照★` 的 `check(...)` 句式跟 `t_tq_guard_*` 既有寫法一致。
- 唯一差異是 A1(`m=None` 預設值)。

## 3. 第二種做法:沒有新增
- 回呼配對沒有另寫括號配對,繼續用 `br`(`_rg_bracket_map`)。
- 回呼區塊從 list 相鄰比對改成用 dict 以位置為鍵,但仍是同一條判讀路徑,沒有並存兩套。
- Kotlin 範本檔裡的「並行請求只看最終狀態(反例)」小節與紅綠矩陣三列已經拿掉,範本只剩「被測程式」與「測試」兩種小節形狀,對齊檔頭既有慣例。
- C# 範本和 `reference.md` 的小節引用都改成實際小節名「測試:…」。這是讓文字對上既有小節名,不是新做法。

### A1 `_tsig_docs_problems` 加了「`m=None` 就自己 `_ktpack()`」的預設值
severity: minor
blocking: no
依據: file: `scripts/test_lumos.py:144023`(鄰居 `_kt_template_sections(m, text)` 的呼叫端,都由呼叫者明確傳入 `m`;全檔只有這一處 `m = m or _ktpack()`)
引句:「def _tsig_docs_problems(d, m=None):」
說明:鄰居的做法是 `m` 一律由呼叫者傳入。這份 diff 讓 `m` 可省略並在函式裡懶載入,是專案裡沒有的簽名形狀。實際只有 `t_test_signal_docs_wired` 一個呼叫端,而且每個呼叫都明確傳了 `m`,所以預設值沒有用到。結構上沒有第二種切段方式,所以只算 minor,不阻擋。

不對齊共 1 條,其中 major 0 條

```
rm -rf /tmp/lumos-seat-work/code-測試訊號三條補強/架構對齊-sonnet
```

我沒有建立過這個目錄,所以沒有跑這條刪除指令。
