severity: major

# 架構對齊審查(第 6 輪,結果檔名字正規化折入差異)

我讀了 r6-delta.patch 全文,並對照 `/Users/enzo/harness/lumos-csharp-l3-s3/scripts/lumos` 的 `_TrxStream`、`_choice_trx_read`、`_choice_cs_seen`、`_choice_cs_bound_hit`、`_tg_skip_generic` 與各上限常數。

## 一、分層與依賴方向

已讀,無 finding。

「收定義時正規化一次」在現行 `_TrxStream` 做得到。
- `TestMethod` 的 `start()` 那一步已經拿得到 `className` 與 `name`,見 `file: scripts/lumos:29714` 附近的 `self.defs[self.cur] = (...)`。
- 結果檔的 `Results` 排在 `TestDefinitions` 之前,但 `_choice_trx_read` 是整份解析完才用 `st.defs.get(tid)` 查,所以定義先正規化不影響查找順序。
- `_TrxStream` 只有一個使用者,在 `file: scripts/lumos:29753`。
- 模組層的正規化函式在呼叫時才解析,放在 `_TrxStream` 之後或之前都行。
- 正規化函式不丟例外,符合 `_choice_trx_read` 的「不丟例外」慣例。

## 二、命名與錯誤處理

### 超長名字退路是靜默的,又新增一個「設計者定」的數字,跟讀結果檔既有慣例不同
severity: minor
blocking: 否。這是錯誤處理的形狀不一致,結構本身是對的,所以是 minor。
引句:「名字長度超過正規化上限常數(名字照實作定,值 4096 字元,設計者定)時,不掃描,改取第一個 `(` 或 `<` 之前的那段」
file: `scripts/lumos:29738` 到 `29742`。`_choice_trx_read` 的說明寫明「數字上限沿用合併快篩讀 JUnit 結果檔的那幾個常數,不另訂」。
file: `scripts/lumos:29761`。其他上限(單檔大小、合計大小、巢狀深度、結果筆數)碰到都會記進 `limits`,再由 `_choice_trx_limit_note` 說「超過上限」。
file: `scripts/lumos:29813`。原因是第二次找錯 m2:不講是上限,人會去查篩選。

新規則的超長與不成對退路都只悄悄截短,最後落 `no-match`。說明只教「核對綁定名」,不會說名字太長被截了。

建議是二選一:
- 讓超長走 `limits`,記一個新鍵並在 `_choice_trx_limit_note` 加一句。
- 在計劃裡寫明為什麼這一種不告知,並說明為何不沿用既有常數。

### 「長度上限照 `_tg_skip_generic` 限長的做法」跟那支函式的實際行為不同
severity: minor
blocking: 否。命名與退路的對照不一致,結構沒問題。
引句:「長度上限照 `_tg_skip_generic` 限長的做法」
file: `scripts/lumos:58401`。該函式超過 `_TG_MAX_GENERIC_CHARS`(400)就整個放棄、回原位,不截。它用 C 層的 `find` 與 `count`。
file: `scripts/lumos:58280`。常數放在使用處上方,命名是 `_TG_MAX_…_CHARS`。

新規則是「超過就改切第一個括號前」,而且是 Python 逐字元迴圈。兩者只有「有上限」這一點相同,「照做法」的說法會誤導實作者。建議把「照」改成實際只借什麼,例如常數放法與命名樣式。

## 三、第二種做法

### PRIOR-ART 清單漏掉同一區已有的 `_choice_top_level` 與 `_rg_split_args`,「都不是」的斷言部分不成立
severity: major
blocking: 是。新增一套「引號感知的括號深度掃描」,而 PRIOR-ART 那句不成立,依錨定屬第二種做法。判不準,⚠ 交編排者裁:兩者缺 `<>` 與不成對退路,可能確實需要自寫。
引句:「都不是「兩種括號共用深度、引號內不算、拿掉括號段」,不借」

- file: `scripts/lumos:83540` 的 `_choice_top_level`:
  - 它就是「去掉成對括號與字串內容後剩下的頂層字」。
  - 它先用 `_choice_strip`(`file: scripts/lumos:84608`)把 C# 字串與單引號字元字面值遮掉,再用深度計數丟括號段。
  - 它在選擇點 C# 那一批,跟 `_choice_trx_read` 同一區。
  - 它處理 `([{` 與雙引號、單引號,跟「雙引號字串與單引號字元字面值裡的括號不算」重疊。
  - 缺的只有 `<>` 與不成對的退路。
- file: `scripts/lumos:57551` 的 `_rg_split_args(angle=True)`:`([{<` 與 `)]}>` 已經共用一個深度。

所以「兩種括號共用深度」「引號內不算」「拿掉括號段」三個性質,各自都有既有實作,只是沒有一支同時全有。計劃應回答兩件事:
- 能不能擴 `_choice_top_level`(加 `<>` 參數),而不是新寫一份。
- 不能的話,為什麼不能。例如它回的是頂層字元串、沒有退路,而且用 C# 原始碼的逐字字串規則,不是 NUnit 名字格式。

另外,計劃寫「反斜線只在引號內跳過下一個字元」,這是第二套字元字面值規則,跟 `_cs_strip_str_end`(`file: scripts/lumos:7234`)的規則不同。理由要寫:結果檔名字不是 C# 原始碼。

## 四、落點

已讀,與其他段落沒有新的矛盾。
- guard-kill 的 `Systems/guard-kill` 已有選擇點 C# 跑法的 WHY 行(`file: docs/lumos-toolchain-knowledge/Systems/guard-kill.md:96`)。
- `responsibility` 已涵蓋 choice-kill 的 C# 判法,所以「正規化寫在 guard-kill、bound-tests-gate 留連結」合理。
- 〈落點與代價〉例外、〈落地順序〉共用函式那條與〈回退〉第 8 項互相對得上:退回時要還原收定義那一步、刪函式與常數、刪測試、拿掉 guard-kill 那段與選擇點回指那行。
- 判定表第 3 列與第 7 列跟「正規化後同類別」的行為變化敘述一致:`Fx(1)` 與 `Fx(2)` 合成同一類別後走第 3 列綠,不觸發第 7 列。
- S11 預期值表直接交給判定、不經篩選的標註,跟〈實務隱患〉「篩選選不到」不矛盾。

### 落地順序的「改壞兩處」只覆蓋新規則的兩道守衛
severity: minor
blocking: 否。這是測試紀律的覆蓋不足,不是結構問題。
引句:「交代碼審前先改壞兩處確認測試翻紅:拿掉 `(` 那一種括號的處理、巢狀角括號只剝一層」

折入後新增的守衛有:
- 單引號字元字面值。
- 超長上限退路。
- 不成對退路。
- 「只正規化一次」。

這四道在 S11 預期值表與 [S11] 條款都有對應的列,卻沒進落地前改壞確認的清單。這跟 repo 慣例「每道新檢查逐道各改壞一次」(見使用者記憶 mutation-check-each-guard)不一致。建議把改壞清單補齊到跟 S11 列一一對應。

此外,差異外沒有 blocking 級的發現。

不對齊共 4 條,其中 major 1 條。最嚴重 severity: major,blocking 1 條。

我已清掉自己的暫存目錄 `/tmp/lumos-seat-work/CSharp綁定測試讀結果檔/架構對齊-sonnet`。
