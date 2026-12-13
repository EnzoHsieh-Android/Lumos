severity: major

## 已讀範圍與固定席判定

- 已讀 `r3-snapshot.md` 全文,並對照程式驗證。
- 本輪新增與改動的段落:d6、d7、〈範圍〉2、3、4、7、〈回退〉、〈實務隱患〉。
- 這輪沒有找到 blocker,有 3 條 major、2 條 minor。
- 已讀,無 finding:〈白話〉、〈為什麼〉、〈預期值表〉、〈不做〉、〈舊否決比對〉、〈依據來源〉、〈已裁〉。
- 實務隱患中的金流、對外送出、正式環境不可逆三類站得住。我另外沒有追到具體失敗場景的項目不標。
- 固定席節點判定:
  - `Issues/hook卸載殘留註冊`、`Systems/hook逾時預算`、`Systems/lumos-cli-lifecycle`:不影響。本計劃不動 `merge-claude-settings.py`,只引用它的 `HOOK_BUDGET`(60 秒)當時限依據。
  - `Systems/design-loop`(處置閘第五步):不影響。d6 明寫處置閘不改,只在記帳多寫欄位。
  - `Systems/lumos-cli-read`、`Systems/測試假綠形態`:不影響。這份計劃沒碰搜尋濾網,測試條款也綁了 `[test:]`。
  - 例外:**F3 的鏡頭鏈**。`Systems/hook逾時預算` 管的是同一支派工掛鉤,F3 指出計劃沒列要改這支掛鉤。

---

**F1 證據包「重跑逐位元相同」與「已存在且內容不同就拒絕」互相矛盾**
severity: major
blocking: 是——實作者必須在「S1 可重現」與「S4/〈範圍〉1 的拒寫」之間二選一,選錯會做出重跑失敗的指令或讓 S1 恆紅。
1. 位置:〈範圍〉1、S1、S4。
2. S1 說同一範圍連跑兩次,內容「除產生時間外」相同,等於檔裡有產生時間欄。〈範圍〉1 和 S4 要求 `--out` 檔已存在且內容不同就拒絕,「同 spec-freeze」。
3. 重現:對同一個 `<base>..<head>` 用同一個 `--out` 跑第二次,產生時間不同,內容就不同,被拒。
4. 這正是回退與重跑時最常見的路:掃描被 SIGTERM 收掉後重來、換了新版工具後重來。只能改檔名,而帳上先前記的 `evidence_path` 與派工詞貼的 sha 指向舊檔。
5. 引句:「證據包應除產生時間外逐位元相同」
6. 引句:「檔已存在而且內容不同就拒絕」
7. 佐證:
   - file: `scripts/lumos:79349`——`_spec_freeze_out_ok` 只在位元組完全相同才放行。spec-freeze 的資料不帶時間,所以不衝突;證據包帶時間就衝突。
   - 修法方向(兩條擇一寫死):產生時間不進檔,或「檔已存在」的比對排除時間欄。

**F2 兩個開關「不影響任何閘」的說法對不上凍結閉包,關掉後的行為沒定義**
severity: major
blocking: 是——實作者會做出關掉開關後凍結仍被擋、或每筆記帳永久印提醒的系統。這正是「上線後要退回去」的場景。
1. 位置:〈範圍〉3、7、〈回退〉、〈不做〉。
2. 〈範圍〉3 規定凍結判定把 `evidence_path` 收進閉包,〈回退〉卻說關掉後「沒有讀者會因此改判」。閉包就是新讀者:
   - `cmd_loop_replay` 的閉包迴圈寫死只收 `report` 與 `snapshot` 兩種路徑。收進證據包要改這裡。
   - 對每個收進來的檔,凍結會呼叫 `_replay_git_blob`。檔沒進版控就 `return 2` 擋凍結。回放時檔佚失或被動,會進 `red`、回 rc1。
   - 所以「過不過的判法不變」不成立:新增了凍結失敗與回放紅燈兩種結果。
   - 例:證據包寫在卷證目錄、還沒 commit 就跑 `code-loop pass` 的凍結,會被擋。
3. 開關語意缺口:
   - 〈範圍〉7 只說 `review_basis` 管判依據、記誤報、印清單,沒說 `--evidence` 的驗證、`evidence_path` 入帳與入閉包受不受它管。S12 的「檔不存在回 2」在開關 off 時怎麼走,沒寫。
   - `evidence_pack` off 而 `review_basis` on 時,派工詞不附證據包,但記帳照印「這筆沒帶證據包」並把所有 E 依據判成沒依據,每筆都印。這個組合在〈回退〉下是合法狀態。
4. 引句:「凍結判定把它收進閘包,只多驗這份檔沒被改(過不過的判法不變)」
5. 引句:「兩者都不影響任何閘,關掉之後已寫進帳的欄位留著、沒有讀者會因此改判」
6. 佐證:
   - file: `scripts/lumos:1418`——閉包只收 `("report", "snapshot")`。
   - file: `scripts/lumos:1424`——凍結時 `_replay_git_blob` 的錯誤直接 `return 2`。
   - file: `scripts/lumos:1560`——回放時佚失或被動進 `file_bad`、紅燈。
   - 修法方向:寫明閉包收證據包的條件(只在 `review_basis` on 且帳上有 `evidence_path`?),以及沒 commit 時是擋還是只提醒。同時寫明兩個開關各組合下 `--evidence` 的處理。

**F3 派工鏈沒列掛鉤與參數、「前置段」與「整段總量」兩處與現有程式結構不合**
severity: major
blocking: 是——照字面實作,證據包要嘛傳不進 `dispatch-lens`,要嘛排在圖譜段後面,要嘛總量上限守不住。
1. 位置:〈範圍〉2、S7、S8、S10、〈回退〉。
2. 派工詞只有 `dispatch-lens-hook.py` 看得到。現有的 `LUMOS-ROLE-CARDS:`、`LUMOS-ARCH-TARGET:` 都是掛鉤逐行比對,再轉成 `--role-cards`、`--arch-target` 旗標傳給 `lumos`。
3. 計劃沒列:
   - `LUMOS-EVIDENCE:` 行誰解析、怎麼傳給 `lumos dispatch-lens`(要新旗標?)。
   - 掛鉤檔本身的改動。
   - 失敗分支:掛鉤在圖譜段逾時或回非零碼時,只讀 `role_text`、`arch_text` 兩個欄位。證據包文字若不比照加欄位,圖譜段一失敗,「資安沒掃到」與逐條必答小節就一起丟掉。這兩個正是〈範圍〉2 說「永遠不丟」的東西。
4. 版本錯位的退回路徑:
   - 舊掛鉤配新 `lumos`,不認這行,靜默不附,連 S8 的「證據包沒附上」那行都不會出現。
   - 掛鉤的選配旗標重試邏輯會在 `lumos` 不認旗標時拿掉旗標重叫,新增旗標要納入這份 `_opt_flags` 表。
   - 消費專案的掛鉤是安裝時複製的,版本錯位是常態。
5. 「前置段」:`_lens_emit_with_extra` 現況是把附加段接在圖譜輸出之後。JSON 模式是 `data["text"] + "\n\n" + extra`。照〈範圍〉2 的字面「擴充它加一個前置段」,要重寫 text 的組法。S7 要求排在圖譜固定席之前,現有結構做不到。
6. 「整段總量不超過 `_LENS_TEXT_MAX`」:
   - 現有的上限(24000 字)只套在 `_dispatch_lens_graph` 內部,由 `_lens_text_cap(_text, tail=_asks)` 截。角色段與目標架構段是在上限之外接上的,不算進去。
   - 〈範圍〉2 的「圖譜段上限 = 總上限減證據包段實際用掉的字數」要求圖譜段在截斷前就知道證據段長度。這個傳遞計劃沒寫。
   - S10 的「整段總量」是否含角色段與目標段也沒定義。
7. 引句:「擴充 `_lens_emit_with_extra` 加一個前置段」
8. 引句:「讀那份檔、比對 sha256,把證據包段排在最前」
9. 引句:「整段總量不超過 `_LENS_TEXT_MAX`」
10. 佐證:
    - file: `scripts/hooks/claude/dispatch-lens-hook.py:33`——`ROLE_RE`、`ARCH_RE` 的解析方式。
    - file: `scripts/hooks/claude/dispatch-lens-hook.py:384`——失敗分支只讀 `role_text`、`arch_text`。
    - file: `scripts/hooks/claude/dispatch-lens-hook.py:579`——`_opt_flags` 與舊 `lumos` 的重試。
    - file: `scripts/lumos:78190`——`_lens_emit_with_extra` 是尾接。
    - file: `scripts/lumos:78187`——`role_text`、`arch_text` 在上限外。
    - file: `scripts/lumos:78479`——上限只套圖譜段。
    - 修法方向:〈範圍〉2 補列掛鉤檔、新旗標、失敗分支欄位。回退(舊掛鉤、舊 `lumos`)要有降級行為說明。S7、S10 對「整段」的界定要寫清。

**F4 `file:` 與 `rule:` 依據判讀的輸入來源沒定義**
severity: minor
blocking: 否——只影響記錄與提示,不進任何閘。不過實作者得自己猜判法,不同實作會判出不同的 `basis_items`。
1. 位置:〈範圍〉3、S14、S15。
2. `canary record` 沒有範圍參數(只有 `--report`、`--snapshot`、`--intake`、`--evidence`)。〈範圍〉3 要求:
   - `file:` 指的行「不是這次改動新增或修改的行」,檔取「head 版樹」。
   - `rule:` 要在「pitfalls 題目編號」裡。
3. 計劃沒說:
   - 「這次改動」的行集從哪來。可能是 `--snapshot` 的凍結 patch,也可能是記帳當下重算 `git diff`。
   - 「head」是凍結時的提交,還是記帳當下的工作樹。折入修補之後,工作樹行號會偏。
   - pitfalls 題目編號要不要現跑。
4. 引句:「`file:` 要指 head 版樹裡存在的檔、行號在檔長內,而且那一行不是這次改動新增或修改的行」
5. 佐證:file: `scripts/lumos:93614`——`--report`、`--snapshot`、`--intake` 的定義處,沒有任何範圍參數。

**F5 `basis_items` 沒有判法版本戳,關開關與回放前後的統計無法分辨**
severity: minor
blocking: 否——只影響統計與 RETIRE-IF 的讀數,不進閘;但 RETIRE-IF 會拿這個數字決定撤不撤這套機制。
1. 位置:〈範圍〉3、〈範圍〉5、〈回退〉、`RETIRE-IF`。
2. 帳是只能追加的。`basis_items` 只存序號、原報等級、有沒有依據、依據種類、不合格原因,不存判法版本。日後 `file:` 判法修了,已寫的舊筆跟新筆混在一起,統計看不出差別。
3. `gov --stats` 的「目前 X 關著」只讀當下設定,不是歷史。上線後某一週關過 `evidence_pack` 再開回來,「後 90 天」那段裡那週的每席 token 是沒證據包的,卻沒有任何標記。計劃說「讀的人自己判」,但 RETIRE-IF 要拿這個比較去決定撤不撤機制。
4. 帳上其實有 `evidence_path` 可以標記每輪有沒有證據包,計劃沒用上。
5. 引句:「前後比較照日期切,讀的人自己判那段數字能不能用」
6. 引句:「(每條的序號、原報等級、有沒有依據、依據種類、不合格原因)」
7. 佐證:file: `scripts/lumos:20364`——`_review_yield_round` 的去重確實是以席名加報告 sha256,計劃對這點的描述屬實。

---

總結:最嚴重等級 major,blocking 共 3 條
