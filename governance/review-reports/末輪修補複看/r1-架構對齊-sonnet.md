severity: minor

## 四問

**1. 分層與依賴方向:跟鄰居一致。**
- 新判斷函式只吃這個迴圈的審查列,分輪用 `_disposal_round_groups`,每輪數字用 `_cap_hint_round`,範圍用 `_cap_hint_scope`。由記通過、派工、提示三個上層呼叫,沒有反向依賴,也沒有跨層直呼。
- 擋點放在 `_codeloop_pass_check_verdict`,跟現有的人裁放行在同一層。
- 對照:file: `scripts/lumos:95854`、file: `scripts/lumos:46870`、file: `scripts/lumos:24061`

**2. 命名與錯誤處理:大致一致,生效日有一處偏離(第 1 條)。**
- 三態回傳跟 `_gated_seats_for` 的 skip、fail、apply 同形。
- 判不了時記通過擋下、派工與提示照現況走,讀不動治理帳當成沒有人裁,都跟既有方向一致。
- 擋下訊息預期走 `_codeloop_refusal`。
- 對照:file: `scripts/lumos:46839`、file: `scripts/lumos:95725`、file: `scripts/lumos:24495`

**3. 第二種做法:沒有看到明確引入。**
- 輪次計算與分級範圍都沿用既有函式。
- 材料沿用整條分支快照;修補差異在範本 §3.1 已有(`rN-repair.patch` 與 binding),複看輪那段接在該節即可。
- 讀最新人裁與縮小名冊兩處寫得不夠定,有各寫一套的風險(第 2、3 條)。
- 對照:file: `scripts/lumos:95844`、file: `scripts/lumos:28631`、file: `skills/lumos-design-loop/templates.md:217`

**4. 落點:兩篇是對的家,但漏了一篇(第 5 條)。**
- 對照:file: `docs/lumos-toolchain-knowledge/Systems/每輪修補差異派工.md:1`

## 不對齊

### 1. 部分時間讀不動時,生效日判法跟所引的鄰居不同
severity: minor
blocking: 否

spec 說寫法照代碼審發現記出處席位那一條。那一條只有在帳上每筆時間都讀得動、而且最早那筆早於生效日時才免除;有任何一筆讀不動就不免除。資安席那一步遇到壞時間也是不放行。spec 寫的是取最早一筆讀得動的時間,只有全部讀不動才照新規則。這樣「一筆讀得動且早於生效日,另有壞時間」的帳會判成不適用,方向跟鄰居相反。建議改成跟鄰居同一條,或寫明為什麼不同。

引句:「最早一筆讀得動的時間在生效日之後。每筆時間都讀不動時照新規則。」
file: `scripts/lumos:24554`

### 2. 派工端讀最新人裁沒指定用哪支
severity: minor
blocking: 否

記通過指定沿用 `_codeloop_pass_accept_risk`,它只回「是否接受風險」。`loop next` 的表要分沒有、再開一輪、接受風險三種,這支給不出來,實作時容易再寫一次「取治理帳最新一筆人裁,看是否涵蓋某輪」。建議寫明抽一支共用函式(底下用 `_retro_gov_events` 加 `_retro_is_decision`),讓記通過與派工都叫它。

引句:「人裁沿用 `_codeloop_pass_accept_risk`。治理帳讀不到時當成沒有人裁,照擋,訊息帶原因。」
file: `scripts/lumos:95844`

### 3. 缺席提醒是第四個呼叫端,spec 只列了三個
severity: minor
blocking: 否

⚠ `_roster_observe` 自己從 `_TIER_ROSTER` 算應派席,說明寫明一份實作服務兩種呼叫、禁抄改。要讓它用縮小名冊,它得知道某一輪是不是複看輪,也就是拿該輪之前的列問判斷函式。spec 說三處叫判斷函式,沒講這第四處,也沒講縮小名冊由哪一支產生。建議寫明:縮小名冊只有一支函式,`loop next` 與 `_roster_observe` 都叫它,後者的判斷同樣走新判斷函式。

引句:「問閘時的缺席提醒會照完整名冊說少了幾席。複看輪也用同一份縮小的名冊去比,不然每次都響。」
file: `scripts/lumos:28578`

### 4. 複看輪拿掉架構對齊席,沒對上既有裁定
severity: minor
blocking: 否

⚠ 名冊與 design-loop 筆記記著人裁:架構對齊每個分級都派,小改動也不准脫離既有架構。那條講的是分級,沒明講每一輪,所以判不準算不算衝突。但 `loop next` 現在每輪都照名冊列這一席,而複看輪正是一次小改動。spec 只寫不要求,沒引那條裁定,也沒說是例外。建議補一句理由或指路,或保留這一席。

引句:「架構對齊席這一輪不要求。」
file: `scripts/lumos:28245`

### 5. lands_in 漏了管手冊與派工範本的那篇
severity: minor
blocking: 否

範圍第 5 項要改代碼審手冊、派工範本修補鏡頭那節、指令手冊。這些檔的家是 `Systems/每輪修補差異派工`(about_code 列了 `templates.md`、code-loop 的 `SKILL.md` 與 `reference.md`、指令手冊 06)。spec 的 lands_in 只列兩篇管 `scripts/lumos` 的筆記,複看輪的派工規則應一併寫進這一篇。

引句:「手冊與筆記:代碼審手冊、派工範本修補鏡頭那節、指令手冊」
file: `docs/lumos-toolchain-knowledge/Systems/每輪修補差異派工.md:1`

不對齊共 5 條,其中 major 0 條
