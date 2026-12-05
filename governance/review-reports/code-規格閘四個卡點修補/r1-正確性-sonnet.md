severity: minor

我逐 hunk 追了一遍 diff。另外執行 `python3.14 scripts/test_lumos.py -k sgfix`,結果 34 passed、0 failed。沒有 major 以上的發現,只有兩條 minor。

## C1 new 的重下指令漏掉 `--plan` 與 `--systems`
severity: minor
blocking: 否
file: `scripts/lumos:36400-36450`(diff 的 cmd_new hunk)
1. 輸入:`lumos new system X --code app/src/Fee.kt --plan Projects/P_計劃 --systems Systems/Y`,而 Fee.kt 不存在。
2. 路徑:`missing` 非空,走到 `ntype == "system"` 分支。`redo` 只由 `["lumos","new",ntype,name]`、存在的 `--code` 和 `--responsibility` 組成。
3. 結果:印出的指令是 `lumos new system X`,`--plan` 與 `--systems` 被丟掉。
4. 影響:照貼指令建出的節點少了原本要連的計劃和系統連結,而訊息只說「先建節點」,沒提醒要補。測試 ⑤ 只驗 `--code` 和 `--responsibility`,沒蓋這個形態。
引句:「redo = ["lumos", "new", ntype, name] + [x for c in code if c not in gone for x in ("--code", c)]」

## C2 找不到混其他理由時,「一次講完」只講到先擋的那一種
severity: minor
blocking: 否
file: `scripts/lumos:36400-36410`(diff 的 cmd_new hunk)
1. 輸入:`lumos new system X --code app/src/Fee.kt --code src`(`src` 是目錄)。
2. 路徑:Fee.kt 是 missing,先收進 `missing` 後 `continue`。`src` 是 dir,走 `if err:` 直接 `return 2`。
3. 結果:只印目錄那一條,Fee.kt 找不到沒講,也沒印重下指令。使用者修掉目錄後才第二次被擋。
4. 反方向的順序(目錄在前、找不到在後)也一樣,因為非 missing 的錯一律立刻返回。
5. 測試 ⑥⑦⑧ 都只給單一個 `--code`,沒有混合組合,所以沒人發現。這不違反計劃寫的合約,只是「一次講完」在混合理由下不成立。
引句:「if err:
            print(f"擋下:--code {err},沒建檔", file=sys.stderr)
            return 2」

## 鏡頭 4 的逐項判定(沒發現問題)
- **呼叫端回傳形狀**:`with_kind` 預設 False,回傳維持兩元組。lint 呼叫端 `_, err = _about_code_path(env, item)`(scripts/lumos:13069)沒受影響。new 與 `_append_about_code_value` 都明確傳 `with_kind=True`,各自拆三元組。
- **append 的 type 判斷**:只有 `kind == "missing"` 且節點存在、`type == "system"` 才接說明。節點不存在時 `_n is None`,不會 AttributeError。`fields.get("type")` 的值 `"system"` 與 scripts/lumos:2580 一致。
- **規格閘事件**:`_gate_event_or_warn` 寫在 `if greens:` 區塊內、`return 1` 之前。它只在「實作後才跑」這條分支記錄,「已有相符留痕」提早回 0 和其他擋下都不記。
  - 記帳失敗只印 stderr 警告,不改判定。
  - 沒有 `docs/` 的 repo 回 None,不報錯。
  - 測試 ④⑤⑥⑦ 分別驗了寫入、重複再記、弱證據不記、有留痕不記。
- **推送前那份**:`_STUB_VALUE_HINT` 在 f-string 裡接進訊息,測試用 `"空殼的回傳值要避開每一條的預期值" in r.stdout` 驗。
- **重複 `--code`**:同一支不存在的檔給兩次,只會多印一行擋下訊息。`redo` 的 `gone` 用集合,不受影響。
- **與範圍 2、3 的衝突**:沒看到會衝突的形狀。

## manifest 判定(lint:ruff,EN DASH「S1–S3」)
- 這是 `scripts/test_lumos.py` 新增的一行註解裡的 EN DASH,只在註解,不影響執行。
- `lumos lint-new --diff` 已跑過、狀態 clean,判誤報。

## 圖譜鏡頭
- 本分支沒改 `governance/residual-index.json`,也沒有新增殘留。

## 圖譜固定席補答

我沒重讀節點全文,只用訊息裡的合約摘要對照 diff 判斷。diff 只動 `scripts/lumos` 的規格閘補法訊息、`_about_code_path` 回傳形狀、`cmd_new` 與 append 的擋下訊息、兩份設計審手冊,以及測試。

- **Systems/lumos-cli-read(search 預設排除 superseded)**:不影響。diff 沒碰 search、stale 或 `--include-superseded` 的路徑。
- **Systems/guard-kill(rc 優先序、`--json` 純度)**:不影響。diff 沒碰 guard kill 的程式。`_gate_event_or_warn` 只往 stderr 印警告,不碰 guard kill 的 stdout。
- **Systems/測試假綠形態(還原翻紅釘要配前置斷言)**:不影響,本次新測試也符合。`t_sgfix_low_not_red_stub_value_hint` 有「★前置★ 實作前跑是紅、放行留痕」。S17 測試有「★前置★ 找得到 §5 第 1 點」。S1、S2 的擋下測試另外驗了沒建檔、檔案位元組不變。
- **Systems/bound-tests-gate(合約綁的測試逐支真跑)**:不影響。diff 沒改閘本身,也沒改任何被綁的測試。新增的 `t_sgfix_*` 我跑過 `-k sgfix`,34 passed。
- **Systems/lumos-cli-lifecycle(re-inject 只改 sentinel 之間)**:不影響。diff 沒碰 re-inject 或 CLAUDE.md 注入,只改了 `skills/lumos-design-loop` 下的兩份文件。
- **Systems/design-loop(處置閘第五步,審材必須是 .md 計劃、有 `[SN]` 時要驗條款)**:不影響處置閘邏輯。SKILL.md 與 templates.md §5 的改動只是文字,在實作者範本第 1 點加了「跑 `lumos spec-gate`」的停點。
  - 唯一牽連:`low-after-impl` 事件是新的 gate 事件種類,記在 `spec-gate` 名下。
  - 舊程式讀到它只會當一筆未知 kind 的治理帳,而 `lumos gov` 對未知 kind 的處理我沒追過。
  - 讀端的聚合與去重我沒驗,這點我不確定,但沒有具體失敗輸入,所以不提 finding。
- **★RISK★ 節點(pitfalls-code-loop、loop-convergence-recording,牽連檔 scripts/lumos)**:只標示牽連檔,不是行為合約。本次對 `scripts/lumos` 的改動沒碰這兩個節點管的收斂記錄或 pitfalls 計算。
- **其餘 25 篇只列名的節點**:沒看到,無法逐條答。

沒有新增 finding,前面報告的最高嚴重度仍是 minor。

最嚴重 severity:minor;blocking 共 0 條
