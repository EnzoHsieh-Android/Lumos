severity: minor

審查完成,我這一包(正確性-sonnet,r5-A.patch 加 r5-intake.md 的修補配對案例)沒有 blocking 的發現,只有 2 條 minor。圖譜鏡頭檔(`scope-lens-r5.txt`)我讀了。要說明的是,它只列出固定席節點(`lumos-cli-read` 等)與一段「算不出來」的殘留提示。我沒有逐條對固定席答「會不會破壞合約」,理由是我的實驗只看到這次改動動了範圍回指與選擇點提示,沒碰到那些合約行。

## C1 疑似變體判法對反引號包住的 `scope` 與無反引號版不一致
severity: minor
blocking: 否
file: `scripts/lumos`(`_SCOPE_MARK_LOOSE_RE`,約 13960–13975 行,以 a03f0bf18 為準)

場景:無反引號的 `[scope of work]` 不報。實測 ``[`scope` of work]`` 與 ``[sc`o`pe of work]`` 卻會印「像範圍回指但寫歪了」,這是散文誤報。原因是 `_SCOPE_MARK_VARIANT_RE` 要求空白後接數字,`_SCOPE_MARK_LOOSE_RE` 只排除後面直接收尾的寫法,沒有這個限制。r4 C2 只修了 ``[`scope`]`` 那一種。這只是提醒,不擋推送,也沒有漏報。

引句:「_SCOPE_MARK_LOOSE_RE = re.compile(r"[\[［【]\s*(scope|noclause)(?!\s*[\]\uff3d\u3011])", re.I)」

## C2 範圍項首行會把原文判為寫歪的標記也剝掉
severity: minor
blocking: 否
file: `scripts/lumos`(`_scope_item_new`,約 15330 行)

場景:`1. 登入 [scope:`x`1] 流程` 在原文裡不合格,會印疑似變體。`_scope_item_new` 先去掉反引號段,標記變成 `[scope:1]`,再被 `_scope_marks_strip` 剝掉,`first` 就成了 `登入 流程`。只影響「未覆蓋範圍項」提示裡的引文,不影響覆蓋判定。

引句:「"first": _scope_marks_strip(vis[_SCOPE_ITEM_RE.match(vis).end():]).strip(),」

## 四個重點的結論
1. **`INV_TAG_RE` 與 a6074273a 逐字相同**:我把 a6074273a 與 a03f0bf18 的 `scripts/lumos` 各載入一份,比對 `.pattern` 和 `.flags`,結果相同。`_INV_TAG_KEYS` 定義在 `INV_TAG_RE` 之前,沒有順序問題。所有讀 `INV_TAG_RE` 的既有功能讀的是同一個物件,行為不變。
2. **提醒判法沒有漏報**:我跑了約 45 種寫法,涵蓋反引號在詞頭、詞尾、詞中,有值沒冒號、有冒號沒值,以及全形括號、全形冒號、大小寫。該報的都報了。
   - ``[`scope`]``、`[sc`o`pe]`、`[scope]` 這三種不報,與 r4 C2 的決定一致。
   - `[scope:]`、`[scope: ]` 算合格標記,走值錯誤路徑。
   - 欄位鍵 `test`、`audit`、`kill`、`src`、`git`、`residual`、`manual` 搭配 `[k:a [scope:1]]`、`[k:[scope:1]]`,讀端一律回空。
   - 全形冒號的 `[test：…]` 不在欄位內,照讀。
   - `[test:  ] [scope:1]` 與 `INV_TAG_RE` 的停點一致,會讀到。
3. **路一只列存在的項**:`have` 是 `ctx.scope_items(plan)` 的編號集合,用 `(plan, n) not in hits` 去重,所以項號重複只列一次。範圍讀不到時回 `[]`,路一回空後轉路二。指到免條款項照列。讀取出例外由 `_choice_scope_fill` 接住,整段不印。這部分沒有發現。
4. **`_scope_item_new` 首行切法**:我對 200000 組隨機首行跑模糊測試,包含 tab、全形空白、nbsp、`\x0b`、`\u2028`、註解與反引號片段。`_SCOPE_ITEM_RE.match(vis)` 沒有出現 None,也沒有例外。`1. [scope:3]` 得到 `first=''`、編號 1;`007.` 得到編號 7。全形空白與 nbsp 都能切。只有 C2 的顯示瑕疵。

## 修補配對案例驗收
- G2 repair(`_INV_TAG_KEYS` 共用)與 G2 preserve:成立,見上面第 1、2 點。
- G3 repair(``[`scope`]`` 不報):成立。我沒有去回退修補看測試會不會紅,只確認 `scripts/test_lumos.py` 約 154810 行涵蓋 ``[`scope`]``、`[sc`o`pe]`、``[`scope` ]``,而且都不報。
- G3 repair(路一 `[scope:999,1]` 只列第 1 項):成立,測試約 155373–155381 行有 `[scope:999,1]` 與 `[scope:999]` 兩條斷言。
- G3 repair(`1. [scope:3]` 首行為空字串):成立。
- 我另外在背景跑了 `python3.14 scripts/test_lumos.py -k scope`(任務編號 bkpx0u16a),交報告時還沒有結果。上面的結論全是用兩份原始碼直接載入做實驗得到的。

我已跑過派工詞指定的那一行,刪掉臨時目錄 `/tmp/lumos-seat-work/code-條款回指範圍b/正確性-sonnet-r5`。

最嚴重 severity:minor;blocking 共 0 條
