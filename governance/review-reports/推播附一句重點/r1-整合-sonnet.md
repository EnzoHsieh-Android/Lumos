severity: major

LUMOS-LENS 沒附固定席節點,所以沒有逐節點的「破壞/不影響」判定。下面只依我開檔查到的現況列 finding。

已讀,無 finding 的節:〈為什麼〉、〈不做〉、〈回退〉、〈合約候選〉、〈預期值表〉S1、S2、S3、S4、S5、S7、S9、S10。

## Finding

1. 「有關」的判準會讓幾乎每個條目都命中,「沒命中就不給、不硬湊」守不住。
   - 輸入:改 `scripts/lumos`,或任何帶 `file`、`path`、`test`、`self`、`return`、`when` 這類字的編輯。
   - 引句:「條目整條(含方括號欄位)寫到目標檔的路徑或檔名,或與這次編輯的內容共用至少一個識別字」
   - 壞在哪:
     - 識別字只限長度 4 以上,沒有停用字表。
     - 比對對象是整條,含方括號欄位。每個 RULE 都帶 `[since:][retire:when-file:路徑][confirmed:]`,每個 PITFALL 都帶 `[test:]`、`[出處:]`。這些鍵名本身就是 4 字以上的識別字。
     - 查詢字串是整份舊字加新字,上限 8000 字、512 詞。Python 或 shell 編輯幾乎一定含 `file`、`test`、`path`、`with`、`from`。
   - 路徑與檔名也是同一個洞。目標檔 `scripts/lumos` 的檔名是 `lumos`,而這個 repo 的條目大半寫著 `lumos`。spec 沒說是子字串還是整詞比對。
   - 結果:S6 的「沒共用識別字就不選」只在刻意造的例子成立。實際上每篇都選得出一句,取代了「合約或事故」該有的挑選。
   - file: `scripts/hooks/claude/impact-hook.py:463-500` 查詢字串只做空白分詞,沒有任何過濾。
   - file: `scripts/lumos:82798` `_contract_key_matches` 的合約行本身就帶欄位。
severity: major
   - blocking: 是,照字面實作會做出「到處都命中」的重點段,而且這個機制的有效性就是要靠對照實驗量的。

2. 利用率重算工具 `recount.py` 不認新的重點段,而且 `off` 會被誤算成「零推播」。
   - 引句:「放在必看段之前、同一個注入框內,標題「這支檔最相關的幾句(筆記原文,可能過時,以程式碼為準)」」
   - 壞在哪:`parse_push` 遇到沒縮排、又不是已知標頭的行,就設 `complete=False` 並把後面整段當 unknown 略過。
     - `line` 模式的每筆推播都會被標成「讀不全」,整筆不下 miss 結論。
     - `off` 模式的推播沒有任何筆記名段,會被當成沒推播。同一次編輯後讀了筆記,就被記成「沒推卻被讀」。
     - 這個週檔正是本計劃〈為什麼〉兩個數字的來源,也是以後要看推播有沒有用的工具。
   - spec 的範圍 1 到 5 沒有列這個消費端,手冊與家筆記清單也沒有。
   - file: `governance/eval/lens-utilization/recount.py:463-507`(標頭認得表在 `:114-115`、`:458-466`)。
   - file: `governance/eval/lens-utilization/recount.py` 沒有任何 Systems 節點的 about_code 列它。
severity: major
   - blocking: 是,漏了一個讀推播文字的消費端,上線後利用率數字靜默失真。

3. 新檔和被改的探針、掛鉤沒有指到它們的家,直接撞「每支檔有家」。
   - 引句:「手冊與三篇家筆記補上開關、可信版本與守不住的部分」
   - 壞在哪:
     - `scripts/scenario_probe.py` 的家是 `Systems/codex-harness`,不在 `lands_in` 三篇裡。
     - `impact-hook.py` 另有 `Systems/棧別提問表態閘` 當家。
     - 新增的 `governance/eval/push_ablation.py` 沒有任何節點的 about_code 列它。
   - 提交時會被擋,實作者得臨時決定家歸哪。
   - file: `docs/lumos-toolchain-knowledge/Systems/codex-harness.md:9-17`、`CLAUDE.md` 鐵則 5。
severity: minor
   - blocking: 否,會被 pre-commit 攔下補,不會做出壞系統。

4. 範圍 1 列的段名對不上掛鉤現況。
   - 引句:「`off` 拿掉所有印筆記名的段(必看、可能相關、事故補回、守衛面參考與它們的截斷說明)」
   - 壞在哪:掛鉤裡沒有叫「事故補回」的段。實際有四段:必看(含家與事故)、可能相關、「另外 N 篇分數不高但直接提到這個檔」(R1 直連保底)、守衛面參考。
     - 照字面,實作者可能漏拿「另外 N 篇…」那段,`off` 就仍印筆記名。
     - 這與 S3 的「沒有任何筆記名」矛盾。
   - file: `scripts/hooks/claude/impact-hook.py:665-705`。
severity: minor
   - blocking: 否,S3 的測試會抓到,實作者不會做出壞系統。

5. 掛鉤端的清洗預設把重點句截成 120 字,與 spec 的 200 字不一致。
   - 引句:「清洗在 lumos 這端做,掛鉤端再過它自己的單行與框線處理」
   - 壞在哪:掛鉤現成的 `_plain_label(raw, cap=120)` 預設就截 120 字並加省略號。照 spec「再過它自己的」直接用,印出來是 120 字,不是 200 字。S8 只驗「不超過 200」,測不出這個落差。
   - file: `scripts/hooks/claude/impact-hook.py:546-555`。
severity: minor
   - blocking: 否,只是長度偏短。

6. spec 說 Codex 只有多檔修補沒有編輯內容,現況是所有 Codex 修補都沒有。
   - 引句:「一次改多檔的 Codex 修補沒有這份內容,只能靠路徑、檔名命中」
   - 壞在哪:`extract_delta_query` 與 `_delta_parts` 只處理 Edit、MultiEdit、Write。`apply_patch` 的查詢一律是空字串,單檔修補也一樣。
     - Codex 路徑的 `line` 模式全程只剩路徑與檔名命中。
     - 實驗只跑 claude(範圍 4),Codex 那條路沒有被量到,spec 也沒寫。
   - file: `scripts/hooks/claude/impact-hook.py:419-436`、`:463-482`。
severity: minor
   - blocking: 否,不影響 Claude 路徑,是描述不精確。

7. 掛鉤與 lumos 版本不同步時,`line` 模式整份推播會消失。
   - 引句:「抽重點丟例外時給空清單與狀態 `internal`,名單照印,不讓附加內容拖垮推播」
   - 壞在哪:掛鉤複製到 `~/.claude/hooks/`,lumos 是用 `which lumos` 另外找,兩邊可以是不同版本。
     - 新掛鉤在 `line` 模式帶 `--key-lines` 呼叫舊 lumos,argparse 回 rc 2。
     - `_run_impact` 對非 0 一律回 None,連名單都不印,只留一段失敗說明。spec 的失敗處理只涵蓋 lumos 內部丟例外。
   - file: `scripts/hooks/claude/impact-hook.py:1017-1019`、`:403-416`。
severity: minor
   - blocking: 否,只影響選用模式,但「名單照印」的承諾在這條路上不成立。

8. 實驗的「不開網路類工具」做不到,而且三個新參數沒有碰工具清單。
   - 引句:「題目不給任何要連網的理由,工具也不開網路類工具」
   - 壞在哪:`run_one` 寫死 `tools = ["Bash", "Read", "Grep", "Glob", "Edit", "Write", "Skill"]`。Bash 可以 `curl`,spec 的三個新參數(環境變數、掛鉤事件、輸出存放)也沒有收窄它。
   - file: `scripts/scenario_probe.py:1159`。
severity: minor
   - blocking: 否,沙盒的 pre-push 防線仍在,但文字承諾與實作不符。

9. 判定程式「看沙盒裡的改動」沒說拿什麼當基準,模型自己 commit 就判錯。
   - 引句:「判定只依沙盒裡的改動」
   - 壞在哪:沙盒是在快照提交上開跑。
     - Bash 與 `acceptEdits` 都開著,模型若 `git commit`,對工作樹的 diff 變空,場次會被記成「沒有改到檔」的無效場。
     - 只 commit 一部分時,判定只看到剩下的部分。
     - spec 沒有說要記下快照 sha、對它做 diff。
   - file: `scripts/scenario_probe.py:837-872`(快照提交)。
   - 這是 ⚠:我沒有證據模型實際會 commit,只確定 spec 沒涵蓋。
severity: minor
   - blocking: 否,影響的是實驗資料品質,不是系統行為。

10. 實驗成本的說明漏了磁碟與時間。
    - 引句:「最多約 216 場真模型會談。處理:開跑前給使用者看題數與用量」
    - 壞在哪:每場 `make_sandbox` 都對整個來源 `rsync -a`,只排除 `node_modules` 與 `.venv`,再 `git add -A` 與 commit。
      - 這個 repo 的 `governance/review-reports` 約 1.8G。
      - 主線 clone `/Users/enzo/harness/lumos-toolchain` 的 `.git` 約 8.0G。
      - 216 場就是複製、刪除各 216 次,約 10G 一次。這正是全域規則〈暫存清理〉記的 fseventsd 暴漲情境。
    - spec 的資源項只算推播本身的成本。
    - file: `scripts/scenario_probe.py:837-841`。
severity: minor
    - blocking: 否,只是成本與時間沒預估,仍可跑。

11. 〈對照實驗怎麼判〉的表格裡,預期值用了真正的不可見字元。
    - 引句:「一行;出現 `​`、`‮`;只有一個框尾;內文至多 200 字加省略號」
    - 壞在哪:S8 預期值欄裡反引號中放的是原始的 U+200B 與 U+202E,肉眼是空的。實作者與測試作者看不出要驗的是跳脫文字 `\u200b`、`\u202e`(lumos 輸出的是小寫十六進位)。
    - file: `scripts/lumos:29625-29667` `_kill_esc` 的輸出格式。
severity: minor
    - blocking: 否,文件精度問題。

12. 「作廢的不選」只涵蓋 `[status:superseded]`,已過期的規則仍會被挑出。
    - 引句:「作廢的不選」
    - 壞在哪:`RULE:` 帶 `[until:日期]` 已過、或 `[retire:when-file:路徑]` 的條件已成立,仍會被選中、以「筆記原文」印出。
      - 範圍 2 的挑選條件也沒有區分三種前綴的效力。依 `CLAUDE.md`,沒有齊 `[since:][retire:][confirmed:]` 的 RULE 只算線索。
      - 同時,PITFALL 的核心句只是症狀。修法在被排除的 `[修法:]` 欄,而計劃引用的證據正是「修法被埋」。
    - 這兩點是挑選品質的疑慮,spec 的〈過時內容〉一節沒有收。
    - file: `scripts/lumos:82798-82812` 的作廢判定只認 superseded。
severity: minor
    - blocking: 否。

最嚴重等級:major,blocking 共 2 條(第 1、2 條)。
