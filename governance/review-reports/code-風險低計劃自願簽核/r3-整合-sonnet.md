severity: minor

沒有找到會做出錯行為、破壞合約或損壞資料的缺陷，只有一條文件殘留。鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/e84a9c90….json.warming` 不存在，不用處理。

我在 `/tmp/lumos-seat-work/code-風險低計劃自願簽核/r3/整合-sonnet/`（建立成功，沒有改用備援路徑）裡複製出兩份臨時 repo，在裡面跑測試、改程式做變異和探針。沒碰任何既有工作樹。「修前」那份是把 9bc83d60 的 `scripts/lumos` 換進 aaaa08bc 的複本，因為 9bc83d60 只在 reflog，不能直接 clone。

有一件事要交代：我用 grep 全 repo 找舊說法「不需要預期值表簽核」時，輸出夾帶了 `r2-整合-sonnet.md` 的一行引文。我沒有依賴它，也沒有再讀上輪席報告。

### F1 計劃範圍 2 不做之後，條款綁定、回頭條件與落點沒有跟著收尾
severity: minor
blocking: 否
引句:「〔使用者 2026-12-05 裁定不做,原話「第二,不花這個成本」;以下設計與條款 S5–S8 留作紀錄,不實作〕」
file: `docs/lumos-toolchain-knowledge/Projects/規格閘四個卡點修補_計劃.md:168`

我不是在報「範圍 2 沒實作」，而是範圍 2 的殘留設定還在生效：
1. 在 aaaa08bc 的複本跑 `lumos spec-trace Projects/規格閘四個卡點修補_計劃`，S5–S8 標「懸空(寫錯)」：`t_sgfix_dense_low_plan_needs_full_review`、`t_sgfix_dense_threshold_boundary`、`t_sgfix_prepush_dense_requires_full_review`、`t_sgfix_dense_not_retroactive`。這四支在 `scripts/test_lumos.py` 都不存在（grep `def <名>` 各 0 筆）。
2. `spec-gate --no-run` 對這份計劃印「條款綁定: ⚠ … 懸空 4 只提醒不擋」，rc 0，所以不擋推送，之後每次跑都吵。
3. 同一份計劃的 `REVISIT:2027-03-31 數規則密集訊號上線後…`（第 104 行）和 `RETIRE-IF:(範圍 2)`（第 250 行）還掛著。到期時 doctor 會唸一個永遠不會上線的訊號。
4. 〈落點〉（第 214–220 行）仍寫要在 `Systems/規格閘`、`Systems/design-loop`、`Projects/雙向門放行_計劃` 補規則密集的寫回與翻案決策。後三天接手的人照做，會寫出沒有程式支撐的筆記。

歸因:有證據的原有漏查。這是本提交加「不實作」註記時沒清的殘留；基底 67cf80d5 上的 S5–S8 同樣沒有測試。兩版都用 `grep -c "def <名>"` 對 `scripts/test_lumos.py` 查，結果都是 0。

### manifest 逐條判定
- 全部判誤報（無風險），或只是風格噪音。manifest 行號跟 aaaa08bc 的實際行號差 1 到 2 行，我按內容對。
- RUF059 `p2`（`d2, kg2, p2 = _hre_repo("sgfix11b")`，在 163827）、`d2`/`p2`（163942）、`p`（`d, kg, p = _hre_repo("sgfix20")`，在 163983）：測試檔三值解包只用其中兩個，是既有慣例，不影響行為。
- DTZ005（163985，`ts = datetime.datetime.now().isoformat(...)`）：只是造治理帳測試資料。正式寫端用 `.astimezone()`，但 `gov --stats` 讀這個 naive ts 正常（①②③④ 全綠），不是真隱患。

### 圖譜鏡頭
- 這次沒附固定席節點，所以沒有逐條答的合約。我自己跑了 `lumos impact --diff`，點名的節點裡跟本改動最相關的是 `reversibility-governance-ledger`、`規格閘`、`高風險測試證據加嚴_計劃`、`雙向門放行_計劃`。
- 判不影響：規格閘的 rc 與留痕行為沒變，自願簽那一行只印不改 rc（S13 的 rc 斷言 ①③⑤ 成立）。
- 判不影響：推送前的判法只是把內聯比對抽成 `_expected_sign_hits`，S14 與推送前測試都綠。
- 判不影響：治理帳型別表新增 `voluntary: (bool,)`。全 repo grep 沒有別本帳用同名欄位，不會重演 `run_id` 那種整行被跳過的事故。
- `-k version_pin`（5 支）和 `-k door_rule`（15 支）全綠，確認沒動到門規則釘住的原始碼。
- 本提交沒碰高風險計劃自己的簽核：`規格閘四個卡點修補_計劃` 的表指紋 fa7f710319ab 在治理帳已有簽核事件。

### 鏡頭 4 文件對照
我逐處核對了 `docs/command-reference.md`、`docs/指令參考.md`、兩份 skills 手冊（03、05）加 `reference.md`、`Systems/規格閘.md`、`Systems/reversibility-governance-ledger.md`、兩份 Issues、高風險計劃 S6 與 d14，以及範圍 3 的成功訊息。除 F1 外都和程式一致：
- 成功訊息逐字對得上。
- 規格閘只在門判低時印。
- 沒簽、帳讀不到都不印。
- S6 沒有講「沒有新行為條款」也會擋，但這是精度問題，不到要報。
- 全 repo 已沒有殘留的舊說法「不需要預期值表簽核」，只剩計劃與 Issue 的歷史描述。
- `CLAUDE.md`、`AGENTS.md`、`graph-discipline.md`、兩份 SKILL 的「風險高計劃要簽」仍然成立，沒有打架。

### 修補三問
**問 1，原問題修好了嗎：**

| claim | input | expected | case_source | before（9bc83d60 的 lumos + aaaa08bc 的測試） | after | 歸因 |
|---|---|---|---|---|---|
| 簽核事件的 note 等於使用者的 `--note` | `signoff --expected --note "對過需求文件,折扣與畫面都對"`，自願簽 2 筆、必簽 1 筆 | note 全等於該字串 | G1 | `-k voluntary` 28 過 1 敗：⑧ 紅，自願簽 note 變成「自願簽也簽整張表…」提示句，必簽變成 `''` | 29 過 0 敗 | 有證據的修復回歸（r2 的 `note` 被蓋掉，修補已修好） |
| 問題數只算真問題，提示另印 | 只缺 S3 的自願簽 | 「沒有簽(1 處)」，提示行不是條列 | G3 | ③b 綠 | ③b 綠 | preserve，兩版結果相同 |
| 規格閘那行先篩這份計劃的簽、比對先 NFC | 帳裡只有別份計劃的簽；帳上 plan 是 NFD 而檔名是 NFC | ⑧ 不印；⑨ 印「對得上」 | G2 | 程式本來就對，兩版都綠 | 都綠 | 有證據的原有漏查，修補是補測試 |

測試能否抓到改壞，我在複本上做了變異，都在 `-k sgfix_spec_gate_voluntary_sign_line` 下：
- 拿掉規格閘那行的 `nfc(rel)`：⑨ 紅。
- 拿掉 `_expected_sign_hits` 的 `nfc(prel)`：⑨ 紅。
- 拿掉規格閘那行的計劃篩選：⑧ 紅。

三處都抓得到。

**問 2，修補處的正常、錯誤、相鄰路徑：**
- `_expected_print_probs` 的 `note` 改名 `hint`：全 repo 只有一個呼叫端，沒有 keyword 呼叫。
- 必簽路徑的擋下訊息與回傳不變。
- 測試子集全綠：`-k voluntary` 29、`-k expected` 134、`-k signoff` 58、`-k marker_doc_sync` 14、`-k spec_gate` 778。
- 我寫了三支探針，探針碼只在我自己的臨時複本裡，跑完已刪，repo 沒有保留。
  - 帳裡有壞行、型別錯欄位（plan 是 list、table_sha 是整數、plan 是 null）：規格閘仍印「對得上」，沒有 Traceback，`gov --stats` 也沒崩。
  - 高風險計劃但 created 在生效日前：自願簽成功，事件帶 voluntary。
  - 先必簽、之後改成風險低：規格閘印「表改過」。標籤寫「自願」不精確，但計劃本來就沒要求按 voluntary 過濾，不算缺陷。

**問 3，新發現在修前修後的結果：** 只有 F1，兩版相同，見其歸因。

### 未驗範圍
- 沒有跑不帶 `-k` 的全套。
- 沒有跑 Linux CI，所以 NFD 測試在 Linux 檔案系統上的行為沒驗到。
- 推送前路徑的 NFC 只靠共用函式，沒有 NFD 專用案例。

### 清理
- 我留下一個 `gctl-run-w7qtkoud`：自己的探針（斷言用的 `check` 在我寫錯的前提上判了紅）造成。確認沒有程序開著後，已用字面絕對路徑刪除。
- 已照派工詞的字面指令刪除 `/tmp/lumos-seat-work/code-風險低計劃自願簽核/r3/整合-sonnet`，沒有動它的上層。

最高嚴重度:minor
