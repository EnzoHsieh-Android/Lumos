severity: minor

最高嚴重度:minor。我讀了整份 diff(1186 行)和修補差異,逐 hunk 追了呼叫者,沒找到會做出錯行為或破壞合約的問題。

## Findings

### F1 自願簽只有「風險低」這一條路有測試,另外兩條「不需要必簽」的路沒守
severity: minor
blocking: 否
引句:「不需要必簽:門不是高、生效日之前、或新行為條款都已人裁寫回,三種一律同樣處理,不用分原因、不另判門」
file: `scripts/lumos:18387`(`_expected_voluntary_table`)、`scripts/lumos:18407`(`_expected_sign_table`)
歸因:有證據的原有漏查(這個提交一開始就這樣,不是修補造成的)。
1. 計劃範圍 3 和 `_expected_voluntary_table` 的說明都寫「三種一律同樣處理」。但 S11 到 S14、S20 的測試只用「門判低」的計劃,另外兩種(門高但生效日前、新行為條款全被人裁寫回)沒有案例。
2. 我在副本做了一次改壞:把 `_expected_sign_table` 改成只有門判低才走自願簽,其他情況擋下。跑 `-k voluntary` 是 29 passed、0 failed,跑 `-k signoff_expected` 也是 29 passed、0 failed,測試照綠。
3. 現在的程式行為是對的。我另寫了一支探針:門判高、`created: 2026-10-01`、生效日設在未來,`signoff --expected` 回 0、事件帶 `voluntary: true`,規格閘不印自願簽那一行。
4. 失敗場景:以後有人為了「簡化」加一個只認門判低的條件,這兩種計劃就簽不成,測試抓不到。
5. 「不扣人裁條款」那條規則同樣沒有守。把 `_expected_clause_sets` 換成「扣掉人裁」的集合,全人裁的計劃會被擋成「沒有新行為條款」。我沒跑這個改壞。
6. 之所以判 minor:S11 的條款字面只寫「風險低計劃」,另外兩條路只寫在做法裡,不在驗收條款裡。

### F2 規格閘每次對風險低計劃都多讀一次整本治理帳
severity: minor
blocking: 否
引句:「讀版控治理帳裡這份計劃的 expected-signed 事件;沒有任何簽(或帳讀不到)不印。」
file: `scripts/lumos:16825`(`_spec_gate_voluntary_sign_line`)
歸因:有證據的修復回歸。這是本次功能新增的成本,修前與修後都有。
1. 每次 `lumos spec-gate` 碰到門判低的計劃,在判斷「有沒有簽」之前就先讀整本 `docs/.governance-log.jsonl`。
2. 我在本 repo(23MB 的帳)實測 `_gov_vc_gate_events(root, "signoff")` 是 0.317 秒。帳會持續長大。
3. 沒簽過的計劃(絕大多數)也付這個代價,而且那一行也不會印。
4. 計劃文字有註明只讀一次,所以只是成本,不是錯誤行為。

## manifest 命中逐條判定
- RUF059 的三處(`p2`、`d2`/`p2`、`p` 未使用)是真的,但無害。出處是 S11 的 `d2, kg2, p2 = _hre_repo("sgfix11b")`、S13 的 `d2, kg2, p2 = _hre_repo("sgfix13b")`,以及 S20 的 `d, kg, p = _hre_repo("sgfix20")`。只是測試裡多接了沒用到的變數,沒有行為影響,可以改成 `_` 開頭。
- DTZ005(S20 的 `datetime.datetime.now()`)判誤報。它只拿來造一筆帳事件的 `ts`,測試通過,而且正式碼寫帳用的是 `now().astimezone()`,不是同一條路徑。

## 圖譜鏡頭(LUMOS-IMPACT)
這次派工尾端沒附固定席節點(範圍 `67cf80d5..aaaa08bc`,鎖狀態未知),只有「沒附固定席節點」的備援段。派工訊息要我檢查的鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/e84a9c90…json.warming` 不存在,所以沒有可刪的鎖。

我自己對照了 diff 裡動到的筆記:
- 「高風險測試證據加嚴_計劃」的 S6:只翻「計劃不需要簽」這一個子斷言,其餘三個(表格不過、`--by`/`--ref`、帳寫不進去)測試仍綠,並記了決策 d14 翻案。判不影響。
- 「推送前判簽核」:只是把比對抽成 `_expected_sign_hits`,判法不變,多了 `isinstance(e, dict)` 與 `isinstance(sha, str)` 兩道守衛。我追了呼叫者 `_expected_push_one`,`_gov_vc_gate_events` 保證回傳是 dict,sha 在表檢查過時一定是字串。判不影響。
- 「gov --stats」:人簽/AI 簽只數 `voluntary` 不為真的。我 grep 全 repo,讀 `expected-signed` 的只有 `_render_gov_stats` 一處,沒有別的統計或撤除條件的讀者被灌水。判不影響。
- 「_GOV_FIELD_TYPES」:這張型別表七本帳共用,別本帳若有同名不同型的 `voluntary` 欄位,整行會被跳過。我查過現有帳與程式,沒有別本帳用這個欄位名。判不影響。

## 三問
**① 原問題的修復效果**
- 我看修補差異(`r3-repair-review.patch`),這輪修補只有一件事:`_cmd_signoff_expected` 裡把 `note` 變數拿去接「一般簽核提示」,蓋掉了使用者的 `--note`,改名為 `hint`。
- claim:簽核事件的 `note` 等於使用者給的 `--note`。
- input:`lumos signoff 甲_計劃 --expected --note "對過需求文件,折扣與畫面都對"`,自願簽與必簽各一次。
- case_source:`t_sgfix_signoff_expected_voluntary_low` 的 ⑧,對應 G1 repair。
- before(`9bc83d60` 的 `scripts/lumos` 搭配修後的測試):⑧ 紅,兩筆自願簽的 note 都是「自願簽也簽整張表…lumos signoff '甲_計劃' --note …」,必簽那筆是空字串。
- after(`aaaa08bc`):`-k voluntary` 是 29 passed、0 failed,⑧ 綠。
- attribution:有證據的修復(前紅後綠)。

**② 修補處相鄰路徑仍成立**
| 項目 | 命令 | 結果 |
|---|---|---|
| G1 preserve:表格不過時「N 處」只算真問題 | `-k sgfix_signoff_expected_low` | before、after 都 5 passed(③b 在修前就綠,這輪沒動) |
| G2 repair:別份計劃有簽時不印 | 把 `mine` 的計劃預篩拿掉(副本) | ⑧ 紅,證明守住 |
| G2 repair:NFD 帳上 plan 對 NFC 檔名 | 兩處 `nfc` 都拿掉(副本) | ⑨ 紅,證明守住 |
| G2 preserve:S13 原有七個子斷言 | `-k sgfix_spec_gate_voluntary` | before、after 都 11 passed |
| G3 repair | `-k sgfix_signoff_expected_low` | before、after 都 5 passed(③b 在修前就綠,不是這輪新守的) |

改壞 `mine` 預篩與拿掉 `nfc` 的兩次實驗,都沒有針對修前版跑,所以只證明「現在的測試守得住」,不證明「修前是壞的」。

**其他回歸跑法**:`-k rejection` 61 passed、`-k expected_table` 63 passed、`-k signoff_expected` 29 passed、`-k gov_stats` 113 passed,全部 0 failed。

**③ 新發現的同一案例修前修後各是什麼**
- F1 在修前版 `9bc83d60` 與修後版 `aaaa08bc` 的結果相同,測試都是 29 passed,所以不是修補造成的。
- F2 兩版行為相同。

**G4(文件說法與程式一致)**:我人讀過 `_expected_requirement` 的說明、計劃範圍 3、指令參考、手冊與 `HELP_WHEN`,沒有發現不一致,屬人讀判斷,沒有機械驗證。

**未驗範圍**
- 我沒跑全套測試,只跑了關鍵字子集。
- `--note` 超過 200 字截斷沒有新測試,我沒補。
- 推送前路徑的 NFD 案例只靠共用函式,我沒補獨立案例。
- 互動終端答 `y` 與無終端兩條路,我只看了現有測試通過,沒有另外驗證。

## 清理與備註
- 我在 `/tmp/lumos-seat-work/code-風險低計劃自願簽核/r3/通才-sonnet/` 做過實驗。這個目錄(含副本 repo 和 `before.py`/`after.py`)已用派工詞給的字面指令刪除。
- 我跑副本測試留下兩個 `gctl-run-*` 現場,確認沒有程序開著後已用字面絕對路徑刪除:`/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-5fy0hnxw` 與 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-nj_on739`。目前沒有留下任何暫存。
- 在 `/Users/enzo/harness/lumos-voluntary-sign` 只跑了 `-k` 子集,沒有改動任何檔案。
- 我在 repo 裡用 grep 找檔時,輸出列出了 r1/r2 報告的檔名,但我沒有讀它們的內容。

最高嚴重度:minor
