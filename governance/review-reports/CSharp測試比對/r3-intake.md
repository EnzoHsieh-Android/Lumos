# r3 收貨紀錄(CSharp測試比對)

第三輪是 high 上限內最後一輪,只審第二輪折入差異(派工附 `r3-delta.patch`),重點放在第二輪改稿代理新加、沒經席審的 `tg-constraint` 規則與放行率換向。開第三輪:編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核。

## 席位收貨(六席全部交回後一次寫入)

審材:`r3-snapshot.md`(sha256 971caf2c48878b352173db17bbe50e0e72e7bd70931b5dca34a5b2d2603c68a0,808 行;LUMOS-SPEC `fb83abb153f1b946a35786caee9eb54560be8dca`),另附 `r3-delta.patch`(627 行)。六席全新、全部 sonnet;外家未派,結論是「只有同一家模型審過」。整合席的派工詞比 `r3-dispatch.json` 記的多兩句格式提醒(標題不加粗、引句回快照逐字複製),因為它上一輪格式不合與引句憑記憶;其餘五席與派工單一致。

席位與報告:正確性 6 條(major 2)、邊界 7 條(major 3)、整合 9 條(major 1)、資源併發 6 條(major 2)、回滾 7 條(major 1)、架構對齊 4 條(major 2)。共 39 條,major 11(r1 64/20、r2 59/16)。

圖譜鏡頭:派工前一刻暖鏡頭,逐席依序派;六席逐字稿都有「lumos 自動附加」段(各 2 處)。

收貨四道:
- report-normalize:六份都已是正規化格式。
- quote-check:五份全數錨定;正確性席 6 句有 1 句錨不到(#3,引句裡又包「」被截成「**「直屬」」,不足 10 字)。那條改走機械重現,重現得出,照撈回(見下表 C3)。
- refcheck:六份 missing 0。
- seat-check:派工單沒列材料清單,vacuous 豁免(只觀測)。

臨時目錄:六席交齊後編排者 `lsof +D` 確認沒有程序開著,用字面路徑刪掉整個迴圈臨時目錄 `/tmp/lumos-seat-work/CSharp測試比對`。

編號:C=正確性,B=邊界,I=整合,R=資源併發,RB=回滾,A=架構對齊(F 序號);數字照各席報告的條目序號。

### 編排者重現(佐證通道)

| id | 席位宣稱 | 重現 | 結果 |
|---|---|---|---|
| C3 | 方法最後一句 `Assert.Pass` 被當成無條件跳過 | 快照範圍 4「直屬」的定義只看跳過呼叫到本體之間有沒有條件;跳過呼叫頭正則含 `Assert\.(Skip|SkipUnless|SkipWhen|Ignore|Inconclusive|Pass)` | HIT |
| C1、I1、B2、R1、R2、RB6 | `tg-constraint` 收任意深度時輸出對鏈長平方;只收最外層時期望值取錯 | 五席各自在臨時目錄用 ast-grep 0.51.2 自造規則實跑(9KB 鏈→56MB、10KB→133MB、21KB→283MB;`Is.EqualTo(5).Within(0.01)` 最外層引數只有 `0.01`);五席規則形狀各自擬、結果一致,編排者沒重跑 | HIT(五席獨立一致) |
| C2、B1 | `tg-call` 只收敘述層,宣告與 lambda 內層的斷言收不到 | 兩席各自實跑:`var ex = Assert.Throws…`、`Assert.All(xs, x => Assert.Equal(1, x))` 內層都不命中 | HIT(兩席獨立一致) |
| B3、I5、RB3 | 放行率分子不分 AI 自己放、沒人看過的放行 | 主線 `_lint_waivers_add` 每筆寫 `origin`、`acked`,`_lint_waiver_ai_unacked` 判 AI 放、沒人看過 | HIT |
| RB1 | 回退要退 `no_baseline`,但主線 Kotlin 路徑在讀 | 主線 `_lint_new_guard` 建 `{cands, start, no_baseline, error}`;`_lint_new_guard_new`、`_cl_say_lint_ok`、`_cl_say_lint_guard_notes` 都讀 `no_baseline` | HIT |
| A1 | 系統暫存區殘骸清理已有現成函式 | 主線有 `_isolated_worktree_sweep(repo, prefix)`,時限 `_ISOLATED_WT_STALE_SEC = _LINT_NEW_STALE_SEC` | HIT |
| A2 | `_TG_WHY_CS` 另開一張表 | 快照搜 `_TG_WHY_CS`、`tg-constraint` 共 16 處;第二輪代決 8 寫的就是另開 | HIT |

其餘條目是讀快照原句或席位附的 file:line 就能確認的缺漏與矛盾(最小樣本逐規則或合計、單條降級與整段撤回的先後、八成門檻與引文一成、截斷數重複算、兄弟計劃 `-E` 字樣、`DiscoverInternals`、新語法被判語法錯誤等);編排者逐條讀過快照原句。

### 判讀

- 新規則 `tg-constraint`(C1、I1、I2、I3、I4、B2、R1、R2、R3、RB6):五席從不同角度打到同一處,觀察成立。判準:問題不只是「收幾層」,而是約束式要從鏈裡取出約束頭、期望值、修飾鏈三樣,這個判讀本身就要一份小設計。照編排者裁定(見下〈處置〉),整條移出本計劃,另開 [[Projects/CSharp測試約束式判讀_計劃]](排隊、不在這次實作);本計劃的 NUnit 約束式改成「不判期望值、寫進 `_TG_LIMITS`」,留一行 SEE 指過去。
- `tg-call` 收太窄(C2、B1):觀察成立。第二輪為了擋平方輸出改成「父節點種類」字面清單,這輪被宣告、指派、lambda 本體打穿,是同一個判讀第二次被打穿。判準:不再列父節點種類;改用不靠位置的結構判法:規則只收「呼叫頭符合斷言頭」的 `invocation_expression`(用 ast-grep 的 `constraints` 對呼叫頭做結構約束),在 Python 端扣掉被另一個斷言包住的(原型做法)。只收斷言頭,輸出就只跟斷言數成正比,平方輸出的問題一起消失。
- 放行率(B3、I5、I6、I7、C5、C6、B4、B5、R4、R5、RB2、RB3、RB4、RB5):觀察成立。判準:分子只算人確認過的放行(放行檔 `origin` 不是 `ai`,或 `acked` 是 true);最小樣本逐規則;三條都達標時整段撤回優先,單條降級過的規則之後不再計入整段撤回判斷;八成標「設計者定」;截斷筆數同一範圍取最大值、不計入最小樣本;部分回退的放行檔清理只篩被降級的那個 `rule`。
- 回退(RB1):觀察成立。`no_baseline` 不退,〈回退〉寫明主線 Kotlin 在讀;`--json` 頂層 `no_baseline` 留或退另寫一列。
- 架構對齊(A1、A2、A3、A4):A1、A2 觀察成立,照席位。A1:殘骸清理改呼叫既有 `_isolated_worktree_sweep(repo, <前綴常數>)`,不擴 `_lint_new_clean_stale`;前綴給具名常數。A2:推翻第二輪代決 8,C# 說明併回 `_TG_WHY` 同一張表(鍵照舊是規則字串,C# 專用規則直接加列;共用規則的 C# 版說明用同一個查法函式依語言取),不另開退回查法。A3:事件 kind 改成跟 `lint-new` 鄰居同形的單詞(名字由改稿定),並寫明跟既有 `warned` 的分工。A4:樣本自檢重用選擇點那批的 `_choice_sample_marks`。
- 其他 minor(C4、B6、B7、I8、I9、RB7):C4 `DiscoverInternals` 寫進 `_TG_LIMITS`;B6 新語法(清單模式切片、C# 14 `extension`、空條件指派)被判剖不出,寫進〈實務隱患〉與回頭條件;B7 與 C3 同一件,`Assert.Pass` 只在排在所有斷言之前才算跳過;I8 放行檔讀不了、比對出錯時的事件歸類寫明;I9、RB7 兄弟計劃的 `-E` 字樣列進落地清單。
- 重複報的同一件:C1≈I1≈B2≈R1≈R2≈RB6(`tg-constraint`);C2≈B1(`tg-call`);B3≈I5≈RB3(分子);C5≈I6≈R4≈RB2(最小樣本與先後);C6≈R5≈B4(截斷);I7≈R6≈RB4(八成門檻);C3≈B7(`Assert.Pass`);I9≈RB7(兄弟計劃字樣)。

### 先查世界

連兩輪都出現、而且這輪有 major 的組:斷言與約束式的收法(r2 C4、R9;r3 C1、C2、B1、B2…)、放行率與量測(r2 組一;r3 B3)、回退(r2 RB4;r3 RB1)、第二種做法(r2 A1、A2;r3 A1、A2)。這四組寫方向行。

- 組一(斷言收法;C2、B1):
  PRIOR-ART: ast-grep 規則可以用 `constraints` 對 meta 變數(例如呼叫頭 `$F`)加結構或正則約束,只回符合的節點(https://ast-grep.github.io/reference/yaml.html#constraints);xunit 自己的分析器是對「呼叫的是哪個斷言方法」判,不看呼叫出現在哪種敘述(https://xunit.net/xunit.analyzers/rules/)。採用:只收呼叫頭是斷言頭的呼叫,扣掉被另一個斷言包住的(原型 `cs_tg_v3b.py.txt` 的 `as` 規則同此)。排除:列父節點種類的做法(第二輪的寫法,這輪被宣告與 lambda 打穿)。
  方向:要換 — 從「看呼叫在哪」換成「看呼叫的是誰」;已由編排者裁定照修(見〈處置〉),待使用者複核。
- 組二(約束式;C1、I1、R1…):同組一的來源;另 NUnit 約束模型(約束頭與修飾鏈,https://docs.nunit.org/articles/nunit/writing-tests/constraints/Constraints.html)。
  方向:判不準 — 約束鏈的取法需要一份小設計,整條移出另開計劃,方向在那份定。
- 組三(放行率;B3 等):
  PRIOR-ART: 同第二輪(Tricorder「沒用」點擊率、CACM 2018 有效誤報),兩者的分子都是人的回饋。採用:分子排除 AI 自己放、沒人看過的放行。
  方向:對 — 量法不換,只把分子收回到人的回饋。
- 組四(回退):repo 內查證(`no_baseline` 的讀者),沒有對外查。方向:對。
- 組五(第二種做法;A1、A2):repo 內查證(`_isolated_worktree_sweep`、`_TG_WHY` 讀者)。方向:對 — 收回既有做法。

### 處置

39 條全折(r4 前折入)。其中 `tg-constraint` 那幾條(C1、I1、I2、I3、I4、B2、R1、R2、R3、RB6)的折法是整條規則移出本計劃、另開 [[Projects/CSharp測試約束式判讀_計劃]](排隊),本計劃改成約束式不判期望值並寫進 `_TG_LIMITS`。

第三輪仍有 major,已到 high 上限。編排者裁定(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核;收尾由編排者攤給使用者):破例一輪(第四輪是最後一輪),只審折入差異;`tg-constraint` 整條移出另開小計劃;其餘 r3 major 修法明確且席位一致。第四輪還有 major 就停,不再破例。

### 代決(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核)

1. `tg-constraint` 整條移出,另開小計劃排隊;本計劃 NUnit 約束式不判期望值。
2. `tg-call` 改成只收斷言頭的呼叫(結構約束),不列父節點種類。
3. 放行率分子只算人確認過的放行;最小樣本逐規則;整段撤回優先於單條降級;八成標設計者定並寫回頭條件。
4. `no_baseline` 不退。
5. 殘骸清理改用 `_isolated_worktree_sweep`;C# 說明併回 `_TG_WHY`(推翻第二輪代決 8)。
