severity: major

我逐 hunk 讀完 pack-D,並對照了 `scripts/lumos`。所有被引用的 `[test:]` 名稱都在 `scripts/test_lumos.py` 裡找得到。`env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_cs_choice_` 跑出 680 passed、0 failed。csharp規則包的自檢指令也實跑了,結果是「選擇點表 47 列,乾節點規則 3 列,問題 0 個」。

**範圍限制**
- 鏡頭 2 的 manifest 讀不到。`/tmp/lumos-seat-staging/…/manifest-builtin.json` 被 lumos-guard 擋掉(Bash 和 Read 都試過),所以我無法逐條判真隱患或誤報。
- 我改跑 `lumos pitfalls --diff <範圍>`,輸出全是既有的 ruff 複雜度與全形字元噪音,判不出新增隱患。
- 鏡頭 3 沒附固定席節點(LUMOS-LENS 說鏡頭計算超時),我照派工詞沒補算,所以沒有逐節點的「不影響」答覆。
- 我只有一般性核對:各家節點的 `[test:]` 都存在,新增的 `.cs`、`.yml` 都列在 csharp規則包的 about_code,生效日常數沒有跟文件衝突。

---

**1. 預期值表有一列把「被跳過」寫成弱證據,實作與補充 (g) 都是「跑不出結果」**

照這一列驗收的人會判成弱證據,而工具實際記的是跑不出結果。

- 做法:綁 `Total`,壞法那次離開碼 1,結果檔只有 (`Shop.OrderTests`,`Total`,NotExecuted) 和 (`Shop.OrderTests`,`Other`,Passed)。表上預期是弱證據。
- 出錯處:`_choice_cs_judge` 先走 `_choice_cs_no_result`,綁定的那支全被跳過,而結果檔裡沒有任何失敗的結果,所以不會退回歸因。(g) 明說「其餘記跑不出結果、不准判存活」。
- 最小重現(載入 `scripts/lumos` 後呼叫 `_choice_cs_judge`),輸出:`('error', '綁定的測試沒有被執行(全部被跳過或篩選沒選到):結果檔裡綁定的那支有 1 筆、全部被跳過;…別支測試跑了不算', False)`
- (b) 對同一份表的另一列有交代差異,(g) 只說「條款 S15 字面不變」,沒交代這一列被改了。
- 同一輪還有一處跟 (g) 打架:範圍 3 的 `_choice_cs_judge` 判定說明已經走「綁定那支沒被執行」的分支,但〈用詞〉「沒有結果」的定義仍寫成「一份可解析的結果檔都沒有,或全部結果檔合計 0 筆」。

severity: major
blocking: 是
引句:「弱證據(紅了,但沒有一筆失敗的結果算得到)」
file: `scripts/lumos:29676`(`_choice_cs_no_result`)
file: `scripts/lumos:29727`(`_choice_cs_judge` 內 `if why:` 之後回 `error`)

**2. csharp-idioms 型錄的連結指到不存在的筆記**

型錄檔頭寫了 `[[Projects/CSharp型錄與業務選擇點_計劃]]`。`Projects/` 底下沒有這篇,`grep` 全 repo 只有這一處用連結寫法。計劃、總路線與 csharp規則包 都刻意寫成「計劃(還沒開,開了再接回連結)」而不加連結,型錄這一處不一致,點下去會落空。

severity: minor
blocking: 否
引句:「後端業務寫法(冪等、補償、對帳捨入規則等)的列另開 [[Projects/CSharp型錄與業務選擇點_計劃]],不在這一批。」
file: `skills/csharp-idioms/checks-catalog.md:5`

**3. 計劃指向的 Verification 筆記不存在,而且 `updated` 日期過期**

- S14 的 `[manual:照 Verification 筆記的步驟…]` 和〈實測〉的「實作時整理成 Verification 筆記」都指向一篇沒寫出來的筆記。`Verification/` 底下只有 `2026-12-05_CSharp檢查閘實機驗收.md`(第 1 層)。三個月後接手的人照 S14 找不到步驟。
- 計劃 frontmatter 的 `updated: 2026-12-05`,內文卻有 2026-12-06 的實作補充 (a)–(j)。
- `Systems/kotlin規則包` 新增了一行 WHY,`updated` 也停在 2026-12-05。它的 responsibility 沒提這支自檢程式現在兩個語言共用。

severity: minor
blocking: 否
引句:「原始紀錄還沒寫進圖譜,實作時整理成 Verification 筆記」
file: `docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:5`
file: `docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:53`
file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:5`

**4. skill 的設定範例是帶 `//` 註解的 JSON,照抄會讓設定檔讀不了**

`load_platforms` 用 `json.loads` 讀 `.lumos/config.json`。照著 skill 把 `// 單平台` 整塊貼進去,會被印「讀不了,先用預設的單一設定跑」。C# 因此不算宣告,選擇點對 C# 不要求也不判。使用者只會看到一行提醒。範例應該把註解移到區塊外。

severity: minor
blocking: 否
引句:「{ "test_profile": "csharp-xunit",」
file: `skills/csharp-idioms/SKILL.md:165`
file: `scripts/lumos:6577`

**5. guard-kill 既有的 PITFALL 沒標過期,跟新的寫檔保留換行規則相反**

- 舊 PITFALL(「感染觀測與合批編譯讀寫目標檔時若保留原換行…修法:_KillCompileCore 讀寫、還原與 _choice_file_text 照 _kill_merge_apply 用文字模式」)教人用文字模式讀寫。
- 新程式用 `_kill_src_read` 讀位元組、`_kill_src_write` 在整檔 CRLF 時寫回 CRLF,還原寫回原始位元組。
- 舊行沒被標 `[status:superseded]` 或補註。
- 同一篇的新 WHY(第 972 行)寫「一般的破壞測試指令…逐字不變」,下一條 WHY(第 975 行)卻聲明寫檔換行對一般破壞測試指令也生效。兩條有交代但不一致。

severity: minor
blocking: 否
引句:「修法:_KillCompileCore 讀寫、還原與 _choice_file_text 照 _kill_merge_apply 用文字模式」
file: `scripts/lumos:28391`(`_kill_src_write`)
file: `scripts/lumos:31024`(合批編譯套用處)

**6. 「還沒開」這種會過期的話沒有獨立的回頭條件行**

「CSharp型錄與業務選擇點」計劃「還沒開,開了再接回連結」在總路線兩處(表格第 2 層、〈第 2 層拆成兩份〉)和 csharp規則包 兩處(WHY 與「怎麼改」第 4 點)都出現。這兩篇節點裡沒有對應的 `REVISIT:` 行。計劃檔有 `REVISIT:2027-01-31` 只提一句「型錄計劃應該已經開了」,總路線與 csharp規則包看不到。

severity: minor
blocking: 否
引句:「後端業務寫法的列不加在這一批,走 「CSharp型錄與業務選擇點」計劃(還沒開,開了再接回連結)。」
file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:84`
file: `docs/lumos-toolchain-knowledge/Projects/CSharp後端平移總路線_計劃.md:70`

---

**已核對、對得上的部分**
- 生效日常數 `_CHOICE_SINCE_CSHARP = "2026-12-07"`,註解寫「合進主線的隔天」。文件只寫「工具裡的常數」,沒有寫死日期,沒有衝突。
- 計劃 (b)(`--logger trx` 其實照常讀)有交代跟預期值表不同;skill 也照實寫,工具訊息字樣沒有分這兩種,不構成問題。
- `choice_run` 與 `deadline` 的參數名跟文件一致,只有兩個呼叫端傳 `choice_run=True`。
- 開跑前檢查的整詞邊界、四樣會擋的選項、三種提醒字樣(對 C# 還沒生效、只看 Kotlin、C#、略過自動產生的檔)都跟程式一致。
- README zh/en 的 47 列、「不自動換候選」、「合併快篩與覆蓋只有 Kotlin」都對得上。四張 SVG 圖裡都沒有「只支援 Kotlin」字樣,不用重產。

臨時目錄:我沒有在 `/tmp/lumos-seat-work/` 建任何東西(只用了 scratchpad 放一支小腳本)。測試已跑完,結果列在上面。

最高嚴重度:major(第 1 條;其餘為 minor)
