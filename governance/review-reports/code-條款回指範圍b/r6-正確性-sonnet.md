severity: major

## C1 全形數字換半形那步拿掉,675 個範圍相關測試照綠
severity: major
blocking: 是
file: `scripts/lumos:15349`(`_clause_id_key`);守它的測試在 `scripts/test_lumos.py` 的 `t_spec_gate_scope_huge_clause_no`

這是排序鍵「全形等十進位數字先換半形」的測試缺口。我對 `_clause_id_key` 的行為本身驗過沒錯,但守它的測試守不住這一步。

具體改壞:把 `str(unicodedata.decimal(ch, ch))` 改成 `str(ch)`,也就是不換半形。我在臨時 clone 跑 `-k t_spec_gate_scope_huge_clause_no`(5 passed),再跑 `-k scope`(675 passed, 0 failed),全綠。

原因:唯一的全形案例是 `["S10","S007","S\uff19"]`,預期 `S007、S９、S10`。全形 `９`(U+FF19)的字元碼比任何半形數字都大,這一組不換半形時比出來剛好是同一個順序。

照綠時的實際行為(未改壞時 `n._clause_id_key` 的輸出對照):`sorted(["S5","S１"], key=int 排序)` 應為 `['S１','S5']`。不換半形的鍵會給出 `['S5','S１']`,因為 `"１"`(U+FF11)字串比較大於 `"5"`。

影響:全形條款號(`\d` 認得、`SPEC_CLAUSE_RE` 也認)在孤兒條款清單、spec-trace 條款欄、選擇點「條款 S…」的排列順序會錯。

補法:加一組全形數字小於但字元碼大於半形的案例,例如 `["S5","S\uff11"]`,預期 `S\uff11` 在前。

引句:「d = "".join(str(unicodedata.decimal(ch, ch)) for ch in str(cid)[1:]).lstrip("0") or "0"」

## 重點逐項結論

- **①排序鍵 `_clause_id_key`**:
  - 對全部 `\d` 字元(`re.fullmatch(r"\d", ch)`)逐一驗過,鍵與 `int(ch)` 一致,壞值為 0。
  - 對前導 0、S0、S00、全形、阿拉伯-印度數字、混合位數,隨機排列 3000 組,與 `int(c[1:])` 排序逐字相同。
  - 同值不同寫法(S1、S01)鍵相同,維持輸入順序,與原本一致。
  - 唯一問題是上面 C1 的測試缺口,行為本身沒錯。
- **②`_scope_rows` 只接 ValueError**:
  - `clause_bindings` 裡丟 4301 位的就是 `int()` 的 ValueError。
  - 範圍裡其他整數都有位數上限:`_scope_value_ok` 限 6 位、範圍項編號限 3 位,所以碰不到。
  - `spec-trace` 那條原本就是 `except Exception`。
  - 風險高與風險低兩種計劃我都實跑過規格閘:範圍那道印「判不了範圍覆蓋(讀條款丟 ValueError)」,條款綁定那道印「測試索引建不起來」,rc 1、無 traceback。
  - 推送前那道擋下,原因開頭是 `[範圍覆蓋]`。
  - 沒找到漏接的別種例外。
  - 推送前這道對舊計劃也會因 ValueError 擋(不論新舊),與「讀不成文字也擋」同一個判法,不另報。
- **③`_scope_item_new` 改在原文剝標記**:
  - 對 20 萬組隨機首行與一批手寫案例(行內連結、粗體、反引號、`[noclause:`x`…]`、全形空白)比對 92e7094f7 與 26909fb29。
  - `no`、`noclause`、`noclause_bad`、`text` 完全相同。
  - 只有 `first` 有差:一是原文寫歪的 `[scope:`x`1]` 現在保留原文(即 C2 的修補本意);二是標記被拿掉後留下的空白稍有不同(例如 `'\\12.<b>'` 變成 `'\\12. <b>'`),只出現在亂碼般的反引號奇偶不平衡輸入,真實首行都相同。沒有新例外。
- **④`_scope_mark_variants` 改用同一支正則**:
  - 對 30 萬組隨機片段比對舊版與新版。新版報出的集合是舊版的子集,「新版多報」與「同位置不同結果」都是 0 筆。
  - 少報的全是詞中夾反引號、之後既無冒號/等號/反引號、也非「空白加數字」的寫法,例如行尾 ``[sc`o`pe``、``[sc`o`pe-1]``、``[`scope` ;1]``。去掉反引號後與無反引號的 `[scope-1]` 同形,而無反引號版本在舊版與新版都不報,所以這是判準一致,不是漏報。
  - ``[`scope`:1]``、``[`scope` 1]``、``[sc`o`pe:`` 都照報。
- **配對案例逐列驗收**:G1 到 G4 對應的 10 支測試在 26909fb29 全過,依序為 11、1、22、8、20、21、55、11、5、14 條檢查,0 紅。
  - 路一 `have` 搬出迴圈:輸出與 `t_choice_points_scope_hint_live_only` 一致。
  - 另外跑了 `-k scope` 全部 675 條全綠,但這也含上面那個改壞照綠的部分。
  - 「不擴」兩處(`_expected_push_one`、`cmd_spec_trace` 開頭轉整數)依代裁沒有重報。
- **固定席節點**:其餘節點(lumos-cli-read、guard-kill、bound-tests-gate、lumos-cli-lifecycle、測試假綠形態、design-loop)的合約都在別的區塊(search 濾網、guard kill rc、re-inject 哨兵、處置閘第五步)。這份 diff 只動範圍覆蓋與條款排序鍵,所以都判不影響。唯一碰到的是 design-loop 的「計劃有 [SN] 時條款需綁定測試」,這份 diff 沒改條款綁定判準。殘留類合約:鏡頭算不出,我沒讀 `governance/residual-index.json`,判不了。

臨時目錄 `/tmp/lumos-seat-work/code-條款回指範圍b/正確性-sonnet-r6` 已刪除。

最嚴重 severity:major;blocking 共 1 條
