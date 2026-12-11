preflight-4: ran

# 第一輪收貨紀錄(證據包產生與派工注入)

## 前掃(2026-12-11,sonnet 一席,只讀)

四項固定清單:①未定義的詞 1、②壞引用 1、③範圍自相矛盾 3、④機械宣稱驗語意 9(語意不符 8、名字不對 1)。①②③ 直接修真檔、不算發現;④ 逐條修真檔並記在下面。沒有任何一條動到決策(本計劃沒有自己的決策,沿用總綱 d2、d7),不升級成正式發現。編排者抽查三條(掛鉤 `_opt_flags`、`_LENS_FAIL_CODES`、`_lens_emit_with_extra`),都對得上程式。

### 語意類(改前 → 改後)

| # | 改前 | 改後 | 程式實況 |
|---|---|---|---|
| 1 | `--evidence` 加進 `_opt_flags`,舊版不認時拿掉重叫 | 重叫前把 `--evidence` 與它的值一起拿掉;S11 驗 argv 兩者都不在 | 掛鉤 `main()` 的 `_opt_flags` 只逐元素比對,帶值旗標的值會留下 |
| 2 | 狀態不是 clean 或 flagged 記沒檢查 | clean、blocked、warn 才算有檢查;其餘含 env-unavailable 記沒檢查;S7 加 env-unavailable | `_lint_new_verdict` 沒有 flagged 狀態 |
| 3 | 照 choice-kill 用 `_lint_wt_begin`/`_lint_wt_end`,並裝兩段式 SIGTERM | `_lint_wt_begin(handler=False)` 借登記表;兩段式處理另裝 | `handler=True` 裝的是單段處理器、直接強殺 |
| 4 | 範圍版把 lintbase 目錄與子程序群組登記進去 | 只把 lintbase 目錄寫進登記表 `work`;子程序群組本來就由 `_lint_spawn` 登記 | `_lint_spawn` 兩版共用、登記表有值即登記 |
| 5 | `_lens_emit_with_extra` 加前置段 | 新增 `prefix` 參數、`evidence_text` 不進 `parts`;掛鉤 `_extra_text` 多讀 `evidence_text` 排最前 | 現行函式只接在原輸出後面 |
| 6 | 原因代碼加進 `_LENS_FAIL_CODES` | 另立 `_LENS_EVIDENCE_FAIL_CODES`,掛鉤另立原因句表 | `_LENS_FAIL_CODES` 會讓 dispatch-lens 非零結束,且有測試守它跟掛鉤 `LENS_FAIL_REASONS` 相等 |
| 7 | 讀檔沿用 LUMOS-SPEC 防護 | 沿用 spec-freeze 工作樹讀檔防護(逐段 lstat、O_NOFOLLOW、讀上限加一),上限 1 MB | dispatch-lens 讀工作樹 spec 那條路會跟符號連結、沒上限 |
| 8 | 圖譜段失敗時證據包照附 | 分成 lumos 自己逾時(有 JSON,照附)與掛鉤外層逾時(沒輸出,附不上,寫進〈不做〉) | 掛鉤外層逾時時角色段與架構段現在也附不上 |
| 9 | 收圖譜鏡頭的合約與外部事實行(`impact --json`) | 只收 `results[].contract`;外部事實行寫進〈不做〉 | `impact --json` 沒有外部事實行 |

### 非語意類(直接修)

- ① 「內容指紋」沒定義 → 編號改成對來源、規則、檔、行、欄、提交六欄串接後 sha256 前 8 字;六欄全同的併成一筆(S1 與預期值表同步)。
- ② `Systems/證據包`、`Systems/secret-scan` 節點不存在:前者是本計劃要新開、後者計劃已寫在別的分支,不改。
- ③ 同時寫同一 `--out`:內容不同一成一敗、內容相同兩個都成功(範圍 2、S4、預期值表同步)。
- ③ 證據包沒有訊息欄,S16 改成規則代號、檔名、driver 名帶偽造框線;範圍 5 同步。
- ③ 回退節「掛鉤在 off 時無作用」改成「掛鉤照傳旗標、lumos 端不附,輸出逐字相同」。
