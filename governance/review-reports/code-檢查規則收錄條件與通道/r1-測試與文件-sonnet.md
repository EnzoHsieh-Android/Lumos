severity: major

## F1 舊帳沒有駁回欄時被當成「整輪折入」,現有測試抓不到

severity: major
blocking: 是
引句:「舊帳沒有駁回欄的不知道有沒有駁回,不算。」
依據: repro: 在 scripts 複本把 `_fr_ref_state` 的 `c.get("accepted_set") == [] and c.get("refuted_set") == []` 改成 `not c.get("accepted_set") and not c.get("refuted_set")`,再跑 `python3.14 scripts/test_lumos.py -k finding_rules`
```
M3 rc=0 531 passed, 0 failed
```
- **失敗場景**:欄位出現以前的舊帳,分不出有沒有駁回,卻不用 `--confirmed` 就能登記。
- **為什麼沒抓到**:測試的 `_fr_ledger` 只要寫處置欄,就一定同時寫 `refuted_set`,造不出舊帳的形狀。
- **影響**:這是第 1 關「確認是真問題」的守衛。
- **建議**:加一列只有 `findings_set` 和 `folded_set` 的舊帳,斷言沒帶 `--confirmed` 時 rc 2。

## F2 同一輪混有程式與文件發現時的判法沒有測試

severity: major
blocking: 是
引句:「只有整輪折入的全都不是 code 才整輪不列」
依據: repro: 把 `_fr_ref_state` 的 `code = not ids or any(` 改成 `code = not ids or all(`,再跑 `-k finding_rules`
```
M4 rc=0 531 passed, 0 failed
```
- **失敗場景**:沒有逐條來源的全折輪,只要混了一條 `spec` 發現,整輪的程式發現就從 `pending` 和留痕後提醒消失。
- **為什麼沒抓到**:S7 只造了「整輪全是 spec」(r4)和「有逐條來源」(r2)兩種。
- **建議**:加一個 kinds 混合、沒有 sources 的輪,斷言它仍列出。

## F3 跨專案決策「取時間最新」沒有測試,拿掉排序後拒絕過的組會變成已接受

severity: major
blocking: 是
引句:「決策取所有讀到的專案裡時間最新的一筆。」
依據: repro: 把 `_fr_pool` 的 `pool["decisions"].sort(key=_fr_row_time)` 改成 `pass`。全套 `-k finding_rules` 結果 531 passed。造甲專案 12-01 登記、12-10 拒絕,乙專案 12-05 接受,跑 `candidates --repo 甲 --also 乙 --all`
```
ORIG:  已拒:後來拒絕  kotlin coroutine(協程紀律):登記 1 筆…
改壞:  登記的已接受(1 組):
         kotlin coroutine → 規則 detekt:X  確認:x
```
- **為什麼沒抓到**:S10 只造了單一專案有決策的情況。
- **建議**:加上面這個三筆時間交錯的案例,`--also` 兩個方向都斷言。

## F4 S14 說少任一條件要點名,實際刪掉三處條件仍全綠

severity: major
blocking: 是
引句:「當 reference 那一節少了三關任一條件或不收任一種」
依據: repro: 在 skills 複本的 `lumos-code-loop/reference.md` 逐一刪掉下列文字,各跑 `python3.14 scripts/test_lumos.py -k finding_rules_note_docs`
```
刪「- 有測試:壞例會中、好例不中。」          → 43 passed, 0 failed
刪「;整輪被駁回的不收」                      → 43 passed, 0 failed
刪「- 寫得出一段會中的壞例、一段不該中的好例…」→ 43 passed, 0 failed
刪「- 只看程式碼就能判斷對錯…」(對照)        → 紅
```
- **原因**:測試只在整節裡找「壞例」「好例」「語言」這類單詞,這些詞在別的段落也出現。
- **建議**:改成逐條件比對它獨有的句子,例如「壞例會中、好例不中」「整輪被駁回的不收」「寫得出一段會中的壞例」。

## F5 命令列的 `--named` 與 `--tool` 接線沒有測試,測試說明卻說有

severity: major
blocking: 是
引句:「翻紅釘:_fr_dispatch 漏傳任一旗標(--lang、--named、--impact、--confirmed、--also)→ 對應那條紅。」
依據: repro: 在 `_fr_dispatch` 把 `named=args.fr_named` 改成 `named=False`,另一次把 `tool=args.fr_tool` 改成 `tool=None`,各跑 `-k finding_rules`
```
Mnamed rc=0 531 passed, 0 failed
Mtool  rc=0 531 passed, 0 failed
```
- **失敗場景**:使用者打 `note … --named` 或 `--tool detekt:X`,旗標被丟掉。單筆永遠不成候選,而且沒有任何錯誤訊息。這是第 2 關四項中的兩項。
- **原因**:S9 只用行程內呼叫。S13 的兩次 `--named`,一次本來就預期 rc 2,另一次在決定之後、預期不列。
- **建議**:經命令列各登記一筆只帶 `--named`、只帶 `--tool` 的,斷言成為候選。

## F6 `decide --also` 完全沒有測試

severity: major
blocking: 是
引句:「執行當下多讀那些專案的登記與決策。」
依據: repro: 在 `_fr_dispatch` 的 decide 分支把 `also=args.fr_also or ()` 改成 `also=()`,再跑 `-k finding_rules`
```
Mdecalso rc=0 531 passed, 0 failed
```
- **失敗場景**:兩個專案合計才成候選的組,`decide … --accept --also 乙` 會回「還不符合候選條件」,接受不了。
- **原因**:S10、S11、S13 沒有任何一處對 `decide` 帶 `also`。
- **建議**:兩專案各一筆,斷言不帶 `--also` 接受是 rc 2、帶了是 rc 0,而且乙專案的帳逐位元組不變。

## F7 筆記的 RULE 綁了一支不驗它的測試

severity: major
blocking: 是
引句:「不給標題關鍵字、類別表候選的門檻不因工作專案量少而放寬」
依據: repro: 讓 `_fr_classify` 也用平台類別的中文名比對標題(等於給了標題關鍵字),跑 `-k finding_rules`;另把 `cmd_finding_rules_candidates` 的 `min_loops=3` 改成 `2`,跑它綁的 `-k finding_rules_provisional_tag`
```
Mplat rc=0 531 passed, 0 failed
M16   provisional_tag: rc=0 6 passed, 0 failed
```
- **問題**:`Systems/審查發現收成規則` 的這條 RULE 寫 `[test:t_finding_rules_provisional_tag]`。那支測試既不驗平台類別不參與標題分類,也不驗門檻。
- **影響**:這是帶 `[confirmed:]`、有挑戰程式碼效力的合約行,讀的人會以為有守衛。
- **建議**:補斷言,例如標題含「協程紀律」「coroutine」時 `_fr_classify` 不得回平台類別;或把 `[test:]` 改綁到真的會紅的測試。

## F8 指令速查的 `decide` 寫法漏了 `--lang`,照做會記到另一本決策

severity: major
blocking: 是
引句:「人確認後 `lumos finding-rules decide <類別> --accept --rule <規則 id>` 或 `--reject`」
依據: repro: 暫存專案先 `note path-boundary --lang kotlin --ref b事 --from 糾正 --bad A --good B --named --by x`,再照速查那一列打 `decide path-boundary --reject --note 理由理由理由 --by x`,然後跑 `candidates`
```
✓ 記下了:path-boundary 拒絕(憑證 FR-…)     rc=0
登記候選(…2 組):
  kotlin path-boundary(路徑邊界):登記 1 筆、來源 1 個,符合:主人點名   ← 仍在
```
- **失敗場景**:表內類別會靜默記成「類別表決策」。要拒的登記組還在,類別表的 `path-boundary` 候選反而被壓掉。平台類別則直接 rc 2。
- **背景**:`commands/06-代碼審與推送.md` 這一列同時講了登記候選(`note`、`candidates --lang --also`),`decide` 卻只給舊寫法,也沒列第 3 關的旗標。`candidates` 的輸出印的是正確指令。
- **建議**:這一列分寫兩種 `decide`,登記組那種帶 `--lang` 和接受時的六個旗標。

## F9 兩份慣例技能的範例指令,用在非審查來源會被擋

severity: minor
blocking: 否
引句:「出現一次就記（審查、有人當場糾正、上線或 CI 才抓到都算）」
依據: repro: `lumos finding-rules note coroutine --lang kotlin --ref "2026-12-22 同事糾正" --bad … --good … --by x`
```
擋下:不是審查發現的出處要帶 --from 糾正|上線|CI(從哪裡知道的)
rc=2
```
- **問題**:同一段列了四種來源,給的指令只適用審查來源。錯誤訊息清楚,改得回來。
- **建議**:kotlin、csharp 兩段都補「不是審查發現加 `--from 糾正|上線|CI`」。

## F10 幾個寫在規格裡的次要行為改壞後全綠

severity: minor
blocking: 否
引句:「只列那個語言的登記候選,不印類別表候選。」
依據: repro: 下列改動各自跑全套 `-k finding_rules`
```
M5  candidates 帶 --lang 仍印類別表候選        531 passed
M7  舊格式不認「已驗過」標題                   531 passed
M10 標準報告也替空標題補字                     531 passed
M11 誤報提醒的 > 改成 >=                       531 passed
M13 code-loop skip 帶 --loop 也印收尾提醒      531 passed
```
- **最值得補的**:M5 和 M7。M7 改壞後,含「已驗過」段的舊報告會整份變成沒讀。
- **建議**:各加一條斷言,誤報那條用剛好一成(10 中 1)。

## F11 計劃說現況落在 `Systems/pitfalls-code-loop`,那篇沒有寫

severity: minor
blocking: 否
引句:「- Systems/pitfalls-code-loop」
依據: file: `docs/lumos-toolchain-knowledge/Projects/檢查規則收錄條件與通道_計劃.md:11`
- **查到的狀況**:這次沒改 `Systems/pitfalls-code-loop.md`,裡面搜「finding-rules」和「檢查規則收錄」是 0 筆。`code-loop pass` 後多印提醒的行為只寫在 `審查發現收成規則`。
- **建議**:在那篇補一行指路,或把它從 `lands_in` 拿掉。

## 附:改壞實驗統計

| 編號 | 改了什麼 | 結果 |
|---|---|---|
| M1 | 不看帳上記的 `report_path` | 紅 |
| M2 | 多筆載體只看第一筆 | 紅 |
| M3 | 舊帳沒駁回欄算全折 | 綠(F1) |
| M4 | code 判定 any→all | 綠(F2) |
| M5 | `--lang` 仍印類別表 | 綠(F10) |
| M6 | 跨專案決策不排序 | 綠(F3) |
| M7 | 不認「已驗過」 | 綠(F10) |
| M8 | 被再改寫的標題不擋 | 紅 |
| M9 | 拿掉「零條算沒讀」 | 紅 |
| M10 | 標準報告補標題 | 綠(F10) |
| M11 | 誤報線改 >= | 綠(F10) |
| M12 | `pending` 不濾 clean | 紅 |
| M13 | skip 也印提醒 | 綠(F10) |
| M14 | 提醒上限 5→6 | 紅 |
| M15 | 帳目錄指到 repo 外不擋 | 紅(由既有的 `t_finding_rules_log_dir_symlink`) |
| M16 | 類別表門檻 3→2,只跑綁定測試 | 綠(F7) |
| M17 | 重新登記不清掉先前不收,只跑 4 支相關測試 | 綠(只影響統計數字,未列) |
| M18 | 讀帳不驗語言清單,只跑 S9 | 綠(未列) |
| M19 | `impact` 不濾清單,只跑 S9 | 綠(未列) |
| M20 | 後果嚴重單筆不算 | 紅 |
| Mplat | 平台類別給標題關鍵字 | 綠(F7) |
| Mnamed / Mtool / Mdecalso | 命令列漏傳 | 綠(F5、F6) |
| 文件 4 項 | 刪 reference 的條件 | 3 綠 1 紅(F4) |

未改壞的原版:`-k finding_rules` 531 passed。另外用改過的 git 全域設定、`TZ=Pacific/Kiritimati`、`FORCE_COLOR=1` 再跑一次,也是 531 passed。

## 附:驗收對照結論

- **Kotlin、C# 走三關**:有真的經命令列走到。記下、單一來源不列、兩個代碼審成候選、接受與拒絕、拒絕後再登記不再列,都有斷言。
- **沒附好例**:有驗,預期 rc 2。
- **沒確認的發現**:有驗(未記帳又沒帶 `--confirmed`,預期 rc 2)。
- **整輪駁回**:S13 沒有這個反例,由 S5 驗到(帶 `--confirmed` 也 rc 2)。
- **業務規則**:S13 只對一條從沒登記過的發現記不收,「沒成候選」本來就成立,鑑別力弱。撤登記的行為由 S6 驗到。
- **預期值表**:各列都找得到對應斷言,值一致。例外是上面 F4(S14 文件檢查比表面寬)。
- **S15**:是人工項,我沒有重跑那四個專案,也沒有核對驗證紀錄裡的數字。「實作前 38 條紅」「26 種改壞」同樣沒有重做。
- **三關文字**:reference 與計劃的條件一致。
- **公開 repo 洩漏**:這次新增內容沒看到真實工作專案的名字、路徑或業務細節,只有「一個 Android 工作專案」這類描述與數量。

## 附:圖譜筆記判定

這次沒有附固定席節點(鏡頭計算超時),以下只判 diff 直接牽連的筆記。
- **`Systems/審查發現收成規則`**:負責範圍與新增的 WHY 行和實作相符;RULE 的 `[test:]` 不實(F7)。
- **`Systems/pitfalls-code-loop`**:計劃列在 `lands_in` 但沒寫(F11)。提醒包在 try 裡,不改退出碼,沒看到破壞既有行為。
- **`Systems/pitfalls-lint-adapter`、`Systems/design-loop`**:不影響。前者沒接新告警閘,後者只改了 `機檢:` 那句的指路文字。
- **`Verification/檢查規則收錄條件與通道_實作驗證`**:「14 支新測試、改 2 支」與 diff 相符。
===報告結束===
