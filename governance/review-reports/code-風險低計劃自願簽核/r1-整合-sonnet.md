severity: minor

我逐 hunk 讀完整份 diff,也對照 `81c83abc` 版的程式讀了上下文。本分支新增的 sgfix 測試和 S6 子斷言我用 `-k` 子集各跑一次,全綠:`sgfix_signoff_expected` 12 passed、`sgfix_spec_gate_voluntary` 8 passed、`sgfix_voluntary_sign` 5 passed、`sgfix_gov_stats` 4 passed、`signoff_expected_refuse` 6 passed。我沒有對程式做變異實驗,因為工作樹唯讀。

### F1 高風險測試證據加嚴_計劃 做法 4 的「資格」句還寫著不合資格就拒簽
severity: minor
blocking: 否
引句:「不合資格或表格檢查不過 rc2、不寫;同時帶 `--by` 或 `--ref` 是用法錯,rc2。」
審材外查證用 file: `docs/lumos-toolchain-knowledge/Projects/高風險測試證據加嚴_計劃.md:187`
1. 這個提交改了同檔的 S6 條款(改成收自願簽)並新增 d14,但做法 4 第二個子彈的「資格:要簽的計劃…不合資格 rc2、不寫」沒跟著改。
2. 三個月後的人讀做法 4,會以為風險低計劃一律拒簽。同一份文件的 S6 與 d14 說的是相反的行為。
3. 實際行為以 `scripts/lumos` 的 `_expected_sign_table` 與 `_expected_voluntary_table` 為準:風險低計劃有新行為條款和合格的表就收自願簽。
4. 只是文件內部前後不一致。S6 與 d14 都明寫翻案,照做法 4 操作最多是不敢簽,不會做出錯的動作,所以降為 minor。

### F2 `signoff --expected` 的 help 文字與 spec-gate 的使用者文件沒提自願簽
severity: minor
blocking: 否
引句:「簽計劃的預期值表(風險高計劃推送前要簽;綁整張表的指紋,改一格就要重簽;不寫 signed_off)」
審材外查證用 file: `scripts/lumos:90657`
1. `--expected` 的 argparse help 只講風險高計劃要簽,沒講風險低也能自願簽,也沒講事件帶 `voluntary`。
2. 風險低計劃的作者看 `lumos signoff --help`,會以為這個旗標跟自己無關。
3. `docs/指令參考.md:69` 與 `docs/command-reference.md:69` 的 spec-gate 那行、`skills/lumos-project-notes/commands/05-設計審查迴圈.md:12` 的 spec-gate 列,都沒提新增的一行「預期值表簽核(自願,不擋)」。
4. 這個提交只改了 signoff 那一行,沒改 spec-gate 的說明。因此規格閘輸出多了一行,文件卻沒交代。這一點是我自己比對得出,不是 manifest 命中。
5. 只是精度不足,沒有照文件做會出錯的情境,所以是 minor。

### 沒有 finding 的項目,附我走過的輸入
- **`_expected_sign_hits` 抽出。** 它與原本內聯的寫法等價:原寫法沒有 `isinstance(e, dict)` 檢查,新版多了,只會更嚴。簽過 A、B 兩版再改回 A,任一筆相符就算,S13 ④ 有蓋。
- **`_spec_gate_voluntary_sign_line`。**
  - `_gov_vc_gate_events` 只回物件,壞行與型別錯的行都已丟掉,所以 `mine` 裡的 `e.get` 不會丟例外。
  - 治理帳讀不到、沒簽、表格式不過,三條路徑都不改 rc。
  - 治理帳約 127k 行、23MB,整本讀一次加上切行過濾約 0.06 秒,不構成效能問題。
- **`_expected_sign_table`。** `(True, None, None)` 是自願簽簽不成的訊號,主程式的 `probs is None` 會回 2,擋下原因已先印。必簽路徑 `probs` 一定是 list。
- **`gov --stats`。**
  - 人簽/AI 簽只數 `voluntary` 不為真的事件,自願簽另列一行,S20 四個子斷言都蓋到。
  - 「自願簽」那行的位置與 `_GOV_FIELD_TYPES` 的 `voluntary: (bool,)` 型別登記都正確。
  - 我在整個 repo 搜過,沒有別的帳用同名欄位,不會重演 run_id 那種「別本帳同名不同型就整行被跳過」的坑。
  - 型別不是布林的行會整行被跳過,和其他欄位的處理一致。
- **舊說法。** `git grep` 找「不需要預期值表簽核」,程式碼與使用者文件都沒殘留,只剩計劃與 Issue 內作為歷史描述的引用。
- **manifest 判定。**
  - RUF059 三處:S11 的 `p2`、S20 的 `p`、S11 的 `d2`/`p2` 都是 `_hre_repo` 解包後沒用到的變數,只是 lint 雜訊。
  - DTZ005:S20 的 `datetime.datetime.now().isoformat()` 寫出沒帶時區的 ts,和真實帳的 `+08:00` 格式不同。`gov --stats` 的 cutoff 比對只用日期,測試實跑綠,不影響行為,誤報。
  - 這 5 條都判誤報,不是真隱患。

### 圖譜鏡頭固定席答覆
- **`lumos-cli-read` 的 INVARIANT(search 排除 superseded 但不排除 stale):** 不影響。diff 沒碰 search,也沒動 `lumos-cli-read` 的任何程式路徑。
- **`design-loop` 的處置閘第五步(審材必須是 .md 計劃、`[SN]` 條款綁定測試):** 不影響。diff 沒碰處置閘,新增條款 S11–S15、S20 都有 `[test:]` 綁定,對應測試方法存在且我跑過。
- **`bound-tests-gate`(對固定席上合約綁的測試逐支真跑):** 不影響。這次沒新增或修改 INVARIANT 行。我跑過的 5 組測試都綠,而 `t_signoff_expected_refuse` 的 S6 子斷言是照計劃寫的「翻案」改法。
- **`測試假綠形態` 的 INVARIANT(還原翻紅釘要配前置斷言):** 不影響,新測試有符合。S11、S13、S14 都先有「★前置★」斷言證明現場成立,例如門判低、加金流詞後門判高、簽成自願簽。S6 子斷言還原帳檔,讓後面「沒有任何簽核事件」的判斷照舊成立。
- **`guard-kill`:** 不影響,diff 沒動 guard kill 的 rc 優先序與 JSON 輸出純度。
- **`pitfalls-code-loop`、`loop-convergence-recording`、`reversibility-governance-ledger`(RISK 類):**
  - 前兩者不影響,`reversibility-governance-ledger` 是這次改動的主對象。
  - 筆記新增的 WHY 與實作一致:`voluntary` 進欄位型別表與 `_gov_row`(也就是 `cmd_gov` 內建的統計列組裝),`gov --stats` 另列自願簽。
  - 唯一的小落差在 `Systems/規格閘.md` 的 WHY 寫「改走 `_expected_voluntary_table`」,實際入口是 `_expected_sign_table` 呼叫它。這只是說明精度,不算錯。
- 清單裡其餘「只列名」的節點我沒逐一展開讀。

最高嚴重度:minor

我留下的暫存:沒有 `gctl-run-*` 殘留(測試全綠,`/tmp` 下檢查為 0 個)。我的工作目錄 `/tmp/lumos-seat-work/code-風險低計劃自願簽核/r1/整合-sonnet` 已用字面指令刪除,沒有改用備用路徑。
