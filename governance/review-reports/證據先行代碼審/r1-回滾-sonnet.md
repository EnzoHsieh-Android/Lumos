severity: major

我讀完整份 spec,並對照了 `scripts/lumos` 與 `scripts/merge-claude-settings.py`。內部交叉引用(S1–S20、d1–d5、範圍 1–6、〈已裁〉)都對得上,沒有壞引用。以「上線後要退回去」的姿態掃完所有寫帳、凍結、回放的入口,找到 3 條 blocking、2 條 minor。

**F1. 新增的卷證檔不進凍結閉包,舊輪回放與判定制度版本都沒處理**
severity: major
blocking: 是——實作者照現文會做出「回放不可重現」的判定,而〈實務隱患〉的不可逆處理正是押在回放可重現上。
- spec 位置:範圍 1(`rN-evidence.json`)、S8、S20、S17(intake 重現表)、〈回退〉最後一句。
- 引句:
引句:「已寫進帳的降級紀錄留著,處置閘回放舊輪時照當時的帳判。」
- 問題:
  1. 凍結(`--freeze`)只收帳列的 `report_path` 與 `snapshot_path`,見 `scripts/lumos:1424-1439`。`rN-evidence.json` 和 intake 重現表都不在這兩個欄位裡,不進 golden 的 `files`,也沒有 sha 和 git blob 的完整性檢查。
  2. 判定在凍結和回放時是唯讀重算(`_loop_status_disposal(... readonly=True ...)`)。S8、S20、S17 要讀這些檔,回放就讀到現行工作樹上的檔。檔被刪、被改或根本不存在時,同一份凍結輸入會算出不同判定。
  3. 這一類漂移抓不到,因為凍結時沒記它們的 sha。
  4. spec 沒要求在帳列加 evidence 的 path 與 sha 欄位,也沒說要把它收進 `_closure`。
  5. 舊輪(上線前的席報告)沒有 `依據:` 行,也沒有 `rN-evidence.json`。spec 沒定生效日,也沒說缺欄位的舊列怎麼判。對比現有第五步以「首筆帳在 2026-09-09 之後」為生效日、早的不回溯。照 S7、S8 字面,舊輪重算會全部變成「沒依據」。
  6. spec 沒提 `_REPLAY_ENGINE_REV`(現值 `"d5-2026-08-25"`)要不要改版。改了處置閘的判法卻不改版,既有 golden 會用新引擎重算並報「邏輯漂移」紅。改版則舊 golden 全部進入「制度過期不硬算」。要走哪一條,spec 沒裁。
- 佐證:
  - file: `scripts/lumos:1424-1439`(閉包只收 report 與 snapshot)
  - file: `scripts/lumos:20066`(`_REPLAY_ENGINE_REV`)
  - file: `scripts/lumos:41918-41924`(intake 只做讀側完整性掃描,不進閉包)

**F2. S17 的 MISS 路徑被現有逐條放行核對擋死,與「處置閘只加三處」矛盾**
severity: major
blocking: 是——實作者照 S17 做出的判定,與現有核對規則無法同時成立,必有一邊要改。
- spec 位置:S17、〈預期值表〉S17 第二列、d5、〈不做〉第三條。
- 引句:
引句:「寫 HIT 的照原等級判(只能折),寫 MISS 的才當 minor 判;沒有那一列就判不過」
- 引句:
引句:「處置閘只加三處:d1 與 d5 的降級判法(S7、S17)、資安來源判誤報要第二席複核(S11)」
- 問題:
  1. 預期值表寫「重現表寫 MISS → 當 minor 判,附理由放行可過」。
  2. 代碼審的放行走 `_minor_release_check`,其中 `_mr_major_errs` 規定:席報告原報 major 的條目必須被至少一個折入的 id 指到,被放行的 id 指到就報錯。報錯文字是「卻被放行的…指到——只能被折入的 id 指」。
  3. 放行的 id 還要指向原報 minor,否則 `_mr_accept_errs` 報錯;自填等級也不得低於原報(`_mr_own_sev_errs`)。
  4. 所以原報 major 的發現,不管 intake 寫 HIT 還是 MISS,現有核對都只能折,不能放行。S17 的 MISS 分支在代碼審迴圈根本走不通。
  5. 要讓它走通,就得改 `_minor_release_check` 這組規則(例如讓報告條目帶「重現不到」標記後放行)。但這一步不在 spec 的三處改動裡,也沒有對應條款或測試。
  6. 照現文實作,要嘛 S17 的測試過不了,要嘛實作者自行改動 minor解綁 的核對而沒有條款約束。
- 佐證:
  - file: `scripts/lumos:41570-41577`(`_mr_major_errs`)
  - file: `scripts/lumos:41579-41591`(`_mr_accept_errs`)
  - file: `scripts/lumos:41486-41495`(核對規則敘述)

**F3. 回退開關管不到 S10–S13、S17;關掉時處置閘讀不讀設定沒有定義**
severity: major
blocking: 是——判法改錯時,操作者沒有可用的退路,舊輪判定還會隨設定翻來翻去。
- spec 位置:〈回退〉第一條、S11、S12、S13、S17。
- 引句:
引句:「證據包與依據判讀各有一個開關(`.lumos/config.json` 的 `evidence_pack.gate`、`review_basis.gate`,值 on/warn/off)」
- 問題:
  1. 兩個開關只被描述為「派工鏡頭回到附件模式,記帳不再判依據」。
  2. S10(誤報紀錄)、S11(資安誤報要第二席複核,處置閘判不過)、S17(沒依據的 major 要 intake 重現表,沒有就判不過)、S13(`gov --stats` 的前後分段)屬於哪個開關,spec 沒說。
  3. 處置閘在 off 時還讀不讀帳上已有的「沒依據」「誤報」標記,也沒說。
  4. 若 off 後仍讀這些標記:已記了沒依據的 major 的輪次,會一直被 S17 要求 intake 那一列,退不回去。
  5. 若 off 後不讀:`loop status --disposal` 的結果取決於「現在的 config」。同一份凍結輸入在開關 on 時凍、off 時回放就會算出不同判定,跟 F1 的漂移同源。
  6. 開關值寫 on/warn/off,但同 repo 的現有閘用 block/warn/off。`_LINT_NEW_GATE_MODES = ("block", "warn", "off")`,見 `scripts/lumos:47888`。warn 在 spec 裡完全沒定義,不知道它是只印不擋、還是只記不降級。
  7. 迴圈跑到一半切換開關(這一輪記了依據、下一輪沒記)時,spec 沒說怎麼判。
- 佐證:
  - file: `scripts/lumos:47888`(現有 block/warn/off 慣例)
  - file: `scripts/lumos:20066`(判定制度版本常數,與 F1 同一處)

**F4. 證據包快取不設過期、鍵不含工具狀態,一次逾時的紀錄會永遠留著**
severity: minor
blocking: 否——最壞結果是派工詞永遠印「資安沒掃到」,方向安全,不會放行真問題。
- spec 位置:範圍 2、S4、S5。
- 引句:
引句:「鍵只含 repo、base、head 與證據包格式版本,不含表態紀錄、不設過期」
- 問題:
  1. 暖鏡頭那次若遇到工具逾時或「沒裝」,就把這個狀態寫進快取。之後裝好工具或重跑,只要 base、head 沒變,快取就一直命中。
  2. S5 的「補跑指令」只在快取沒有這個範圍時才會被提示。快取命中就不會提示重跑,所以逾時結果不會被修正。
  3. spec 沒說補跑指令是否覆寫既有快取,也沒給清快取的指令。
  4. 證據包同時存兩份:快取(給派工用)和 `rN-evidence.json`(給記帳判依據用),沒說以哪份為準。編號雖由「來源|規則|檔|行」算出而穩定,但來源狀態列兩份可以不同。
- 佐證:
  - file: `scripts/lumos:76662`(`_lens_cache_read` 的 TTL 參數,鏡頭快取現有過期邏輯)
  - file: `scripts/lumos:76677`(`_home_cache_write` 每次原子覆寫,證明覆寫在技術上可行,是 spec 沒指定而非做不到)

**F5. 〈實務隱患〉的不可逆處理沒有對應條款,且通過條件達不到**
severity: minor
blocking: 否——它是上線前人工步驟,可在實作時補寫,不會直接做出壞系統。
- spec 位置:〈實務隱患〉不可逆條。
- 引句:
引句:「依據判讀上線前先在既有卷證上回放(拿過去的席報告跑一次,印出會被降級的條目給人看),確認沒有誤降再開。」
- 問題:
  1. 過去的席報告沒有 `依據:` 行,回放時必然全部被降級。「確認沒有誤降」沒有可操作的判準(誤降 vs 正確降級無從區分)。
  2. 這個回放指令沒有出現在〈範圍〉,也沒有 S 條款或測試綁定。「唯一的不可逆保險」是沒有驗收的。
  3. S13 引用「治理帳第一筆證據包事件」當上線日,但全 spec 沒有定義哪個指令寫這筆事件。任何人手跑一次 `lumos evidence-pack` 是否就算上線日,沒有說明。

**固定席節點判定**
- `Systems/canary-audit` 第二條 INVARIANT(second 純 telemetry,不影響 gate 輸出):不影響。S11 的「複核」寫在席報告的 `複核:` 行,由記帳讀出,不走 `canary second`。實作者要是把它接到 second 通道,就會違反這條不變量。spec 沒寫明走哪條路,這屬於 F3 的未定義範疇。
- `Systems/canary-audit` 第一條 INVARIANT(記帳回報成功即已落盤可讀回):不影響。新增的依據、誤報欄位走既有記帳寫入與讀回。
- `Systems/design-loop` 第五步 INVARIANT(設計審審材必須是 .md,首筆帳 2026-09-09 後生效):不影響。本計劃只加代碼審的依據判法。它順帶示範了「要有生效日、舊輪不回溯」的寫法,F1 第 5 點正是缺這個。
- `Systems/lumos-cli-lifecycle` INVARIANT(re-inject 只覆蓋 sentinel 之間):不影響。spec 只引用 `HOOK_BUDGET` 的數字。我核對過 60 秒外層、乘 0.7 約 42 秒內層,與 `scripts/merge-claude-settings.py:110-114` 一致。
- `Systems/hook逾時預算`、`Issues/hook卸載殘留註冊`:不影響。spec 不新增或搬動掛鉤註冊。
- `Systems/測試假綠形態` INVARIANT:不影響。spec 沒寫翻紅釘。實作時 S 條款的測試要自帶前置斷言,但那是實作責任。

**實務隱患鏡頭逐類**
- 金流:無,只改審查流程。
- 對外送出:密鑰遮罩(S14、S15)的處理站得住。這一類我沒找到 finding。
- 正式環境不可逆:帳只追加、降級紀錄改不回來。F1、F3、F5 都落在這一類:回放不可重現、開關管不到、上線前回放沒有判準。
- 自我治理:S7、S17、S18、S20 與 S11 改的是處置閘自己的判準。F2 是這類最具體的場景:新判準與既有逐條放行核對互相矛盾。
- 併發:多席同時記帳讀 `rN-evidence.json`,檔是記帳前就凍好的,沒有寫入競爭。已讀,無 finding。
- 效能:證據包預先算好、派工掛鉤只讀存檔,沒有進熱路徑的問題。已讀,無 finding。

**各節狀態**:白話、為什麼、範圍 1、2、3、4、5、6、驗收條款、預期值表、實務隱患、回退、已裁、不做、舊否決比對、依據來源都已逐段讀過。有 finding 的見上面 F1–F5,其餘「已讀,無 finding」。

總結:最嚴重等級 major,blocking 共 3 條
