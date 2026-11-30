severity: minor

審查範圍是修補差異 5c76f2a9..22fd79092 的程式與兩份 skill 文件,以及快照裡跟盲判示範指令有關的部分。我沒有找到 blocker 或 major。

**1.**
severity: minor
blocking: 否
file: `scripts/lumos:77445`(`_kt_bj_template_cmd`、`_kt_bj_arb_howto` 的 `--branch {branch}`)
失敗場景:`--branch` 的值直接接進指令字串,沒加引號。git 分支名允許 `$`、`;`、`&`、`(`。分支名是 `a$b;x` 時,`_kt_bj_arb_howto("a$b;x")` 印出 `...--disagreements --branch a$b;x > /tmp/bj-arb-1.json`。照抄貼進 zsh 會被 `;` 截斷,跑不起來。空白不可能出現,因為 git 不允許。這段在修補前就是裸接(`br = f" --branch {branch}"`),所以不是修補造成的。倉庫裡已有 39 處 `shlex.quote`,但這裡沒用。這個工具是單人自用,而且 `feat/x` 這類常見分支名都沒問題,所以只算 minor。
歸因:有證據的原有漏查。我跑了修補前的 `_kt_bj_howto` 和修補後的函式,兩版對 `a$b;x` 的輸出都裸接。
引句:「+ (f" --branch {branch}" if branch else "") + f" > {out}`")」

**2.**
severity: minor
blocking: 否
file: `scripts/test_lumos.py`(`t_blind_judge_steps_full_commands` 的 `want1`、`want4`)
失敗場景:新測試沒斷言步驟③(`blind-judge <結果.json>` 加 `--branch`)。我在複本把 `"③`lumos code-loop blind-judge <結果.json>" + br + "`"` 的 `br` 拿掉,`-k blind_judge_steps` 仍是 23 passed 0 failed。這樣 `--branch` 沒帶,第一盲判結果會寫進預設分支的帳,而不是被推的分支。步驟③本身是修補前就有的程式,不是修補引入的,其他盲判測試也沒斷言它。
歸因:有證據的原有漏查。
引句:「`lumos code-loop blind-judge <結果.json> --arbiter --branch pr-alias`」

## 分項結論

**示範指令能不能照抄**
- 我實際執行 `_kt_bj_howto()` 和 `_kt_bj_arb_howto()`。1 份和 2 份都是整條 `lumos code-loop blind-judge --template --<模式> [--part N] [--branch X] > 檔`,每份各自一個檔。
- 不帶 branch 時,示範裡一個 `--branch` 都沒有。
- 步驟①、④、缺第一盲判、只缺仲裁這幾處的指令片段,都由同一個函式 `_kt_bj_template_cmd` 產出。
- 步驟④與只缺仲裁的訊息共用 `_kt_bj_arb_howto`,所以兩處一致。
- 帶 branch 時,步驟後面仍接著寫「(推 HEAD:別名 時每步加 --branch 別名)」。這只是多餘的說明,不會讓人做錯。

**`_kt_bj_check` 的判定**
- diff 裡只有 `probs.append(...)` 那一行的訊息字串改變。`disagree` 的判斷、`probs` 的筆數、rc 和記帳都沒動。
- 沒有程式比對那句訊息的文字:測試只查「缺仲裁」和 `--disagreements`,新訊息兩者都有。
- 缺第一盲判和缺仲裁同時出現時,④的內容會重複出現一次。這是修補前就有的行為,不會讓人做錯。

**「其餘用」提示**
- 對 `--missing`、`--disagreements`、不帶模式三種情況,`rest` 都正確。不帶模式時 `flag=""`,印出 `--part 2`。
- 提示本來就只是旗標片段,沒帶 `--branch` 和 `--diff`。這是保留的原行為,所以我不報。

**兩份 skill 文件**
- `skills/lumos-code-loop/SKILL.md` 和 `skills/lumos-project-notes/commands/06-代碼審與推送.md` 都補成整條指令,其餘份帶 `--missing --part 2` 或 `--disagreements --part 2`,各有自己的檔。
- 跟程式印的一致,只有 `<分支>` 這個佔位符不同。

**新測試能不能抓到錯**
- 我在新複本逐一改壞,看哪支測試紅:
  - 其餘份不帶 branch:紅(M1、M4、M5)。
  - 仲裁寫入的指令不帶 `--arbiter` 後的 branch:紅(M6)。
  - 缺仲裁訊息退回單一檔名:紅(M3)。
  - 拿掉「先全部印出來」那句:紅(M7)。
  - 「其餘用」提示的旗標字典拿掉 `disagreements`:`t_blind_judge_steps_full_commands` 紅。
  - 旗標字典拿掉 `missing`:`t_blind_judge_steps_use_missing` 紅。
  - 整個旗標前綴拿掉:兩支都紅。
- 新測試的 35 段兩份場景在乾淨的 clone 裡實際執行,基線 23 passed。

**被刪掉的行為與跨檔呼叫者**
- 舊的單一檔名 `bj-arb.json` 字串在 `scripts`、`skills`、`docs` 底下已無殘留。
- `_kt_bj_howto` 的另一個呼叫端(`scripts/lumos:67901`,pitfalls 印步驟)不帶 branch,輸出沒壞。

## 修補三問

1. **原問題的修復效果**:有行為證據。實跑輸出和上面的改壞實驗都顯示示範是整條指令,仲裁訊息改成每份各自的檔。
2. **修補處的相鄰呼叫路徑**:缺第一盲判、只缺仲裁、不帶 branch、`--template` 分份提示這幾條都仍成立。
3. **同一案例修前、修後**:這輪沒有新增的同一案例。上面兩條 minor 在修前就存在,修補沒有讓它們變得更糟。

## 已驗與未驗

- 已驗:上述指令輸出、7 種變異加 3 種旗標字典變異加 1 種步驟③變異。每次變異跑的是 `-k blind_judge_steps`,共 23 個測試。
- 未驗:`-k blind_judge` 的完整子集。我在主 repo 啟動過一次,它因超時轉到背景,我沒有讀它的結果。所以不能說整個盲判測試族沒有回歸。
- 未驗:全套測試、推送閘。

## 清理

- 已刪我的暫存目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第一批/正確性-sonnet`,以及已確認是我建立的 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-r786or9e`。
- 變異實驗在紅燈時還留下一些 `gctl-run-*` 現場。`/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下有約一百多個,混著別的會談的目錄,我分辨不出哪些是我的,所以沒碰。要清的話請你或編排者處理。

最嚴重 severity:minor;blocking 共 0 條
