severity: minor

沒有發現 blocker 或 major。在臨時專案實跑,規格閘的新提醒沒有改回傳碼,也沒丟例外(含檔名帶空白與單引號、BOM 加 CRLF)。提醒印出的 `question-add` 指令照貼可用,手冊寫的 `question-set text=…`、`status=自答 source=…` 也能跑。數字核對大多對得上(見最後一節)。下面 7 條都是小問題。

## F1 寫在 HTML 註解裡的待決標題也會觸發提醒
severity: minor
blocking: 否
引句:「if _h2_section_lines(text, _PQ_BODY_H2_RE, heads=heads) is None or not _plan_sources_is_new(env, rr, rel, since=_so_since()):」
依據: repro: 在新計劃尾端加三行 `<!--`、`## 待決問題`、`-->`,跑 `lumos spec-gate 丙_計劃 --no-run`
```
[spec-gate] 待決問題: ⚠ — 內文有「## 待決問題」,可是一題都沒登記;寫在內文的,規格閘與接手的人都看不到(只提示不擋)。…
    lumos question-add '丙_計劃' "<問題>" --class <類> --stage <階段> --status 待人
```
- 同一族的讀法(〈需求原話〉、〈用自己的話重述〉)都先經 `_plan_sources_uncomment` 把註解掉的內容去掉,這裡沒有。
- 結果是:停用或留作範例的節被當成「內文開了一節」。
- 測試只蓋了程式碼圍欄,沒蓋註解。只是提示,不擋。
- file: `scripts/lumos:19108`

## F2 清單讀不懂時不該提醒,這一點沒有測試守住
severity: minor
blocking: 否
引句:「if not errs and not qs:」
依據: repro: 在臨時 clone 把這行改成 `if not qs:`,跑 `python3.14 scripts/test_lumos.py -k t_spec_gate_unregistered_questions`
```
17 passed, 0 failed
```
- 改壞後,`pending_questions` 寫壞(有題但讀不懂)的計劃,會同時印「一題都沒登記」和「清單無法判定」,前一句是錯的。
- 計劃寫明條件是「清單讀得懂而且是空的」。S9 沒有「讀不懂」這個案例。
- 另外,S9 的「不提醒」案例沒有斷言規格閘真的走到待決問題那一步;規格閘若提早失敗,這些案例一樣會綠。

## F3 寫明「已裁」「已答」的標題照樣提醒
severity: minor
blocking: 否
引句:「_PQ_BODY_H2_RE = re.compile(r"^##\s+(?:待(?:決|裁|人裁|確認|回答)|未決)")」
依據: repro: 用本體的 `_h2_section_lines` 加 `_PQ_BODY_H2_RE` 實掃 `docs/lumos-toolchain-knowledge/Projects/`
```
Android寫法型錄逐列查證_計劃.md ## 待人裁(2026-11-08 已裁)
規則包覆核兩級接新增告警閘_計劃.md ## 待人裁(2026-11-08 已裁)
待決問題改存開頭欄位_計劃.md ## 待決問題(這一篇自己的;已答)
```
- 這三份是舊計劃,現在不會響;本庫 61 份新計劃實掃 0 份命中。
- 但這是本庫實際在用的標題寫法。新計劃照這樣寫、清單又是空的,就會被叫去「登記」已經裁完的題。
- `## 待確認清單已清空` 這類標題同樣會命中。

## F4 「清單」在兩份手冊指不同的東西,照填會被擋
severity: minor
blocking: 否
引句:「清單上的題照舊寫清單題號與現在的做法。現在的做法不在選項裡就寫空字串。」
依據: repro: 先用 `question-add` 建出 Q1,再以 `[{"id":"Q1",…}]` 跑 `lumos spec-origin <計劃> --asked ask.json --quote="A"`
```
擋下:第 1 題的題號 Q1 不在這次的清單裡;不是清單上的題就不要寫 id。計劃沒有動
```
- `SKILL.md` 第 4 點新加的「清單上都要有一筆」指的是 `pending_questions`,題號是 Q 加數字。
- 這裡的「清單題號」指的是 `spec-origin` 印出來的 `v-`、`d-`、`g-` 題號。
- AI 可能把 `pending_questions` 的 Q 號填進 `id`。工具擋得下來,訊息也講得清楚,所以是小問題。建議寫成「`spec-origin` 清單上的題」。
- file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md:74`

## F5 骨架說工具題不要手寫,手冊又要求某些回答手寫
severity: minor
blocking: 否
引句:「工具清單上的題與選項代號用 lumos spec-origin 登記,不要手寫。」
依據: file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md:74`
- 同一份手冊往下幾行,「不知道,你先弄」要求「先不要用工具登記」,改成手寫。
- 這句沒有排除工具清單上的題,所以工具題收到「你先弄」時,兩處指示相反。
- 手冊那條比較具體,骨架提示句補一句例外即可。

## F6 計劃裡兩個數字或計數對不上
severity: minor
blocking: 否
引句:「舊計劃有 7 份符合,都在生效日之前」
依據: repro: 實掃 `Projects/`,條件是舊計劃、`pending_questions` 為空、標題命中 `_PQ_BODY_H2_RE`
```
8
(Matt技能第二輪借鑒、進度從提交推導、檢核收緊五件、席位人格化、閘觸發帳統計、Android寫法型錄逐列查證、規則包覆核兩級接新增告警閘、待決問題改存開頭欄位)
```
- 現在掃出來是 8 份,不是 7 份。
- 同一篇〈白話〉寫「這份改三件事」,下面列了 1 到 4 四項。
- file: `docs/lumos-toolchain-knowledge/Projects/沒擠進五題的照樣列出來_計劃.md:23`

## F7 單獨出題的數字有兩處沒標明出處
severity: minor
blocking: 否
引句:「試過全部只問五題的寫法:下文正確 88.5%」
依據: file: `governance/eval/leftover-questions-2026-12/split.txt:1`
- 88.5% 與 51.2% 來自單獨出題(`split.txt`),這一條沒寫,也沒並列真流程數字。協調者的裁定是「單獨出題的數字不可以單獨出現」。
- 上一條「代價」的「定稿平均一次問 14.8 題(最多 21)」也是單獨出題(`narrow.txt`),沒有標明。真流程前兩次是 10.8 題、最多 14。
- 94.1% 我沒看到任何單獨出現的地方。

## 固定席筆記逐條判定

| 節點 | 判定 | 理由 |
|---|---|---|
| lumos-cli-read(search 排除 superseded) | 不影響 | 沒動 search 濾網;d8 作廢的是決策,不是節點狀態 |
| bound-tests-gate | 不影響 | 沒動 code-loop check 或綁定測試的執行 |
| guard-kill | 不影響 | 沒動 guard kill 的回傳碼與 JSON 輸出 |
| lumos-cli-lifecycle(re-inject) | 不影響 | 沒動注入邏輯 |
| 測試假綠形態 | 大致符合 | 正向案例證明得了現場;S9 的缺口見 F2 |
| design-loop(處置閘第五步) | 不影響 | 只改規格閘提示與手冊 |
| 測試執行器 | 不影響 | 新分檔 `test_need_quotes.py` 用 `-k` 跑得到 |
| pitfalls-code-loop | 不影響 | `tiers.md` 只改列決定的觸發條件,跟 `_sd_push_remind` 看「算數原話」的程式一致 |
| 超出上限只列名的節點 | 未逐篇讀 | 改動沒碰它們宣稱的路徑 |

- 這次沒有附「新增的殘留」段。
- 尾端沒有附前端或後端角色卡,角色鏡頭略過。
- 證據包 `items` 是空的,沒有 E 編號可引;秘密掃描是「沒檢查」。

## 查過沒問題的部分

- **舊計劃輸出**:`_so_gate_line` 對舊計劃照舊印條款摘要。有〈出處舉證〉、有算數原話、整節沒有這三條路徑,走讀結果與原行為一致。
- **`spec-origin` 報告**:`_so_print` 的四種分支走讀正確。
- **骨架**:空的〈需求原話〉節跑 `--asked` 登記正常;手寫「只同意一部分」那個格式讀得成算數原話,沒有 ✗。
- **數字**:
  - 真流程:71.0 → 79.7、67.2 → 74.6、合計 69.1 → 77.2、12 → 11、題數 6.8 → 10.8(最多 14)、7 好 3 同 2 差,都跟 `flow*-result.txt` 一致。
  - 第三次:82.6 與 76.8、平均 15.0 與 14.8 題也一致。
  - 單獨出題:77.2 → 94.1、11 → 2、53% → 23% 一致。
  - 本庫:新計劃 61 份、0 誤報一致。
  - 封存指紋:抽查的題目、規則與結果檔都對得上 `SEAL.txt`。
- **沒過的結果**:S6、驗證紀錄(`pending`)和手冊都照實寫沒過九成。

我沒有跑整套測試,只跑了上面那一支子集(在臨時 clone 上)。臨時目錄已刪除,被審 repo 沒有改動。

最高等級:minor
