severity: clean

我沒有找到 blocker、major 或 minor 的發現。以下是各鏡頭的答覆,和修補鏡頭三問的證據。

**前置與環境**
- 提示附的鎖檔 `…e84a9c90….json.warming` 不存在,我沒有動它,也沒有鎖要處理。
- 工作樹 HEAD 就是 `aaaa08bc`,我沒改 repo。實驗在我自己的臨時 clone 做,跑完已用指定的字面指令刪掉。
- 測試只跑了帶 `-k` 的子集。`-k sgfix_` 結果是 75 passed、0 failed。結束後沒有 `gctl-run-*` 殘留,所以沒有要列的暫存目錄。
- 這份 diff 沒有新建背景子程序或執行緒。新測試裡唯一的 `subprocess.run` 帶 `timeout=120`、`stdin=DEVNULL`,而且 `LUMOS_TTY` 指向不存在的終端,逾時時會被 `subprocess.run` 收掉。

**本席立場的三個問題**
1. 沒被收掉的子程序或執行緒:沒有。簽核本體的互動等待 `_waive_origin_tty(..., timeout=300)` 沒動,仍是 300 秒,逾時或沒有終端會記成 AI 簽。
2. 時間預算:規格閘對門判低的計劃多讀一次治理帳(`_spec_gate_voluntary_sign_line` → `_gov_vc_gate_events(rr, "signoff")`)。我用真帳測了:`docs/.governance-log.jsonl` 約 23MB、127k 行,讀 `signoff` 要 0.247 秒,讀 `spec-gate` 要 0.22 秒。每次多約 0.25 秒,隨帳大小線性增加,沒有二次方工作,也不會擋下正常操作。講不出具體失敗場景,所以不報 finding。
3. 記憶體與巢狀:`_gov_vc_gate_events` 是整檔位元組一次讀入(`limit=None`),這是既有行為。壞行、過深的 JSON 都被 `except (UnicodeDecodeError, ValueError, RecursionError)` 吃掉。表格那段有 `_EXPECTED_MAX_ROWS` 與 `_EXPECTED_MAX_CELL` 上限,工作量是線性的。

**manifest 命中的逐條判定**
- `test_lumos.py:163826`、`:163903`、`:163944` 的 RUF059(`p2`、`d2`、`p`)是測試裡 `d, kg, p = _hre_repo(...)` 的解包寫法,是檔內既有慣例,對應本席見到的新增行(如 `d2, kg2, p2 = _hre_repo("sgfix11b")`)。判成誤報,沒有行為影響。
- `:163946` 的 DTZ005 是測試 fixture 用的 `datetime.datetime.now().isoformat(timespec="seconds")`。我在 `scripts/lumos`、`scripts/test_lumos.py` 各數到相同寫法,所以是既有慣例。判成誤報。它在 `gov --stats` 的測試通過,沒有時區比較問題。

**修補鏡頭三問**

配對案例 G1、G2、G3 都有獨立重現。G4 是文件說法,我只用讀程式的方式核對。

1. 原問題的修復效果:
   - G1(`--note` 被附註蓋掉):
     - claim:`--note` 原文寫進 expected-signed 事件,必簽和自願簽都一樣。
     - input:用 `_hre_signoff` 簽,note 是「對過需求文件,折扣與畫面都對」。
     - expected:事件 `note` 等於這句。
     - case_source:`t_sgfix_signoff_expected_voluntary_low` 的新斷言 ⑧,依據是計劃範圍 3 與「--note 必填」。
     - before:把 `9bc83d60` 的 `scripts/lumos` 搭配修後測試,執行 `python3.14 scripts/test_lumos.py -k sgfix_signoff_expected`,結果 13 passed、1 failed。⑧ 紅,事件 note 變成「自願簽也簽整張表…用一般簽核:lumos signoff '甲_計劃' --note …」。
     - after:同一指令全綠。
     - attribution:有證據的修復有效,同一案例前紅後綠。
   - G2(別份計劃的簽不誤印、NFD 帳照認):
     - claim:`_spec_gate_voluntary_sign_line` 的計劃篩選與 NFC 比對有測試守。
     - input:⑧ 是帳裡只有甲的簽、查乙;⑨ 是帳上 plan 換成 NFD、檔名是 NFC。
     - expected:⑧ 不印那一行,⑨ 印「對得上」。
     - case_source:`t_sgfix_spec_gate_voluntary_sign_line`。
     - 在 `aaaa08bc` 的臨時 clone 做三個改壞,各自跑 `-k sgfix_spec_gate_voluntary`:
       - 拿掉 `mine` 的 NFC(行 16832):⑨ 紅,10 passed、1 failed。
       - 拿掉 `_expected_sign_hits` 的 NFC(行 17989):⑨ 紅,10 passed、1 failed。
       - 拿掉 `mine` 的計劃比對:⑧ 紅,10 passed、1 failed。
     - before:`9bc83d60` 的程式碼用修後測試也全綠(11 passed、0 failed)。所以修補只補了測試,沒改行為,程式本來就是對的。
     - attribution:有證據的原有漏查(測試缺口),已由新測試補上。
   - G3(「N 處」只算真問題):
     - 斷言 ③b 在修前和修後都綠,因為這是 r1 就修好的行為。
     - 本輪只把 `note` 改名成 `hint`。
     - attribution:未判定,沒有證據顯示本輪新增了這個行為。

2. 修補處的正常、錯誤、相鄰路徑:
   - 正常路徑:自願簽事件的 `voluntary` 為真,必簽那筆不為真(斷言 ⑦、⑧、`t_sgfix_signoff_expected_voluntary_low` 全綠)。
   - 錯誤路徑:表只缺 S3 時回 2,印「沒有簽(1 處)」,提示另印一行(③、③b 綠)。
   - 相鄰路徑:`t_sgfix_voluntary_sign_counts_when_high` 的推送前路徑,以及 `t_sgfix_gov_stats_voluntary_separate` 的 gov 統計,都綠。

3. 新發現的同一案例在修前、修後:本輪沒有新發現。

**固定席必答:圖譜鏡頭**
- 這次沒有附固定席節點,提示明講「沒附固定席節點」,所以沒有合約行可逐條答。
- 我順手對照了 diff 裡的 `Systems/規格閘.md` 與 `reversibility-governance-ledger.md` 的新 WHY 行,內容和程式一致:
  - `voluntary` 進 `_GOV_FIELD_TYPES` 與 `_gov_row` 兩處。
  - 規格閘那一行只在門判低時印,沒簽或帳讀不到不印。
  - `_expected_sign_hits` 兩邊共用,推送前判法不變。
- 這份 diff 不影響這些節點宣稱的行為。

**已驗與未驗範圍**
- 已驗:
  - `-k sgfix_` 全綠。
  - 上面三個改壞都被測試抓到。
  - 修前版本對修後測試的差異。
  - 真帳讀取成本。
- 未驗:
  - 沒有跑不帶 `-k` 的全套。
  - 沒在真實互動終端手動簽過。
  - 「新行為條款都已人裁寫回的高風險計劃走自願簽」這條路,我找不到只在該路徑才紅的改壞方式。程式碼不分原因,這不構成缺口。
- 這輪不寫整體無回歸保證。

**其他小觀察**:帳裡有簽核事件、但計劃之後新行為條款全改成 `[keeps]` 時,規格閘那一行會印「表格式不過,算不出指紋(看 lumos signoff --expected 的擋下原因)」,而簽核指令實際會講「沒有新行為條款」,只是措辭指向有點偏。沒有行為後果,依抑噪規則不列為 finding。

最高嚴重度:clean

相關路徑:`/Users/enzo/harness/lumos-voluntary-sign/scripts/lumos`(`_spec_gate_voluntary_sign_line`、`_expected_sign_hits`、`_expected_voluntary_table`、`_cmd_signoff_expected`)、`/Users/enzo/harness/lumos-voluntary-sign/scripts/test_lumos.py`(`t_sgfix_*`)。

臨時目錄:我用的是第一選擇 `/tmp/lumos-seat-work/code-風險低計劃自願簽核/r3/資源-sonnet/`,沒有改用備援路徑。照指定字面指令已刪除,沒有留下的 `gctl-run-*`。
