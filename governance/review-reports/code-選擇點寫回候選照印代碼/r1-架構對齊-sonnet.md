severity: clean

**1. 分層與依賴方向:對齊。**
- 程式只改了 `show()` 這一個內部閉包,位置在 `_situation_rule_point_parent` 裡。它沿用原本的呼叫鏈 `_situation_rule_clause_line`、`_clause_body_of`、`_scope_show`。這條鏈沒變,沒有新增依賴,也沒有跨層直呼。
- 對照 ``scripts/lumos:94659-94660``,以及 `_clause_body_of` 的定義 ``scripts/lumos:14737``。

**2. 命名與錯誤處理:對齊。**
- 程式只多了一個關鍵字參數 `keep_code=True`,沒有新增函式、例外或日誌。
- 筆記用的前綴與鍵都齊,格式跟同一篇的鄰居行一樣:
  - `PITFALL:` 帶 `[出處:]`、`[根因:]`、`[修法:]`、`[test:]`。縮排兩格,位置在第 48 行 WHY 之後,同篇規格閘裡有同類行。
  - `verified_by` 多列一條連結,跟既有四條同形。
- 驗證紀錄的 frontmatter(`valid_under`、`revalidate_when`、`plan_refs`、`system_refs`)與兄弟篇 `選擇點存活寫回成子條款_2026-12-12.md` 一致。結尾的 `REVISIT:日期 一句` 寫法也合規。
- 測試新增的兩個 check 放在 `t_situation_rule_point_parent_csharp` 裡。寫法跟鄰居一樣:
  - 用 `_sub_cs_repo`。
  - 用 `roots += [root, fake]` 登記暫存。
  - 用 `_sub_inproc(..., cs=True)`。
  - check 標題以 "S7 …" 開頭。
  - 帶 `rc=…` 的失敗訊息。
- 對照 ``scripts/test_lumos.py:159428``,同檔的 ``scripts/test_lumos.py:159136`` 與 ``scripts/test_lumos.py:159296`` 也是同樣形狀。

**3. 第二種做法:沒有。**
- 專案裡「要逐字顯示條款原文」本來就用 `_clause_body_of(..., keep_code=True)`:
  - ``scripts/lumos:14755``,條款文字指紋。
  - ``scripts/lumos:86205``,出處本文。
  - ``scripts/lumos:87847``,事件裡的 `clause_text`。
- 這次讓顯示用的 `show()` 也改走同一條路,沒有自創另一個印字函式。
- 沒帶 `keep_code=True` 的呼叫點(``scripts/lumos:14848``、``scripts/lumos:87187``、``scripts/lumos:87411``)都是餵給 `_clause_grammar` 做文法判斷,不是印給人看,所以不用同步改。

另外兩點不算 finding:
- `governance/anchor-baseline.json` 和 `docs/.governance-log.jsonl` 的改動,是簽核流程的機械產物。
- 驗證紀錄正文裡的 `PITFALL:` 行(分帳本 Kotlin 那條,「列給人裁的」那節)寫在驗證筆記而不是 Systems 摘要。同篇規格閘的 Systems 摘要沒有這條。我在驗證紀錄的兄弟篇與 Systems 摘要裡沒找到可對照的既有做法,所以只標 ⚠ 交編排者看一眼,不判不對齊。

不對齊共 0 條,其中 major 0 條
