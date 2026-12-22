severity: major

**F1. 收尾步驟會把三條仍然有效的回頭條件一起關掉**

severity: major

blocking: 是。照字面做會讓關鍵字掃描的後續追蹤失效。

引句:「d1 用 `lumos decision-supersede` 標被本計劃取代;還開著的回頭條件標 `[closed:]`」

file: `docs/lumos-toolchain-knowledge/Projects/規格閘不把不做節的詞算進風險_計劃.md:189` 原計劃還開著的回頭條件有四條(185、189、193、195)。

- 185 數輕量審的擋下事件,撤規則後該關。
- 189 是換 Python 版本時更新零寬與可忽略字元表。
- 193 是拿掉漢字間空白造成的誤判。
- 195 是硬換行把危險詞切開。

189、193、195 管的是關鍵字掃描,撤掉不做清單之後掃描照舊。三條一旦標 `[closed:]`,doctor 就不會再提醒。應只關 185,其餘保留或搬到 [[Systems/規格閘]]。

**F2. S6 的比對式漏掉現況說法,也會擋到正確的句子**

severity: major

blocking: 是。現行規則的敘述留著,S6 照樣綠。

引句:「S6 的比對沿用現有手冊守衛的中英兩種說法,再加」

我用唯讀腳本照這段描述在 repo 上試跑。

漏掉的:
- file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:253` 這是門的硬訊號定義本身,仍寫「跳過……以及 2026-10-14 起『## 不做』標題下面緊接著的那一段連續清單」。該行沒有「輕量」,也沒有「危險詞」,抓不到。
- file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:38` 版本沿革寫跳過不做清單,這次試跑同樣沒抓到。

誤中的:
- file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:31` 因「跳過(已排除行)」與「危險詞」同一行而命中。撤掉不做清單那半句後仍會命中。
- file: `scripts/lumos:15337` 門規則版本沿革註解同時含「跳過」與「危險詞」。這是歷史紀錄,卻不在「只放行 S10 那句版本說明」之內。

建議比對式加「不做清單/不做節/## 不做 與 跳過/略過/不算」,拿掉只靠「危險詞」的寬比對,或明列版本沿革為例外。

**F3. S10 的第一個出口對已實作、還在 doing 的計劃走不通**

severity: minor

blocking: 否。另有補法,而且本專案 0 筆。

引句:「出口是把那一句改寫成不含危險詞、或標 `plan_risk: high` 走設計審。」

file: `scripts/lumos:18551` 舊留痕的條款指紋含 `nogo|` 列。拿掉參數後,改寫那一句也對不回去,推送仍報留痕過期。

file: `scripts/lumos:18106` 重跑規格閘時,測試已綠又對不到相符指紋,會走「實作後才跑」被擋,得用空殼補跑。

done 計劃只提醒,還沒實作的計劃重跑即可。第二個出口也要重跑規格閘寫出新的高風險留痕。訊息應把「重跑」與空殼補法寫進去。

**F4. 「只變嚴」與天花板漏掉兩種放寬**

severity: minor

blocking: 否。屬風險敘述不完整。

引句:「不會讓原本要審的變成不用審;唯一變鬆的是範圍 2 拿掉的輕量審」

現在的 `_spec_gate_push_nogo_only` 對推送改到的計劃不看狀態、不看條款。撤掉後只剩預期值表那道接手,但它另有兩個條件:

- 只跑 doing,或這次改到的 done。file: `scripts/lumos:19048`
- 要有新行為條款。file: `scripts/lumos:15912`

所以其他狀態的計劃、沒有新行為條款的計劃,即使在 2026-11-06 之後建立、不做清單有危險詞,也沒有任何一道會抓。舊的非空略過留痕在其他狀態下也不會被擋。〈天花板〉只寫了「11-06 之前且沒有留痕」。

**F5. S5 的測試只設 created 欄位會照樣被擋**

severity: minor

blocking: 否。實作時測試會紅,看得出來。

引句:「S5 與 S9 的測試要把預期值表的生效日設回真值;測試執行器預設把它關掉」

file: `scripts/lumos:15807` `_plan_effective_day` 取 `created` 與第一次進 git 日期的較晚者。測試 repo 的提交日是今天,寫 2026-10-01 仍算生效日之後。S5 的夾具還要回填提交日期,或放一條新行為條款都沒有的計劃(後者就測不到日期那一半)。

**F6. S11 綁的現有測試現在就綠,驗不到新增的釘值函式**

severity: minor

blocking: 否。〈做法〉有明寫要併進清單。

引句:「改了找節或可見行那幾支共用函式而沒升掃描判法版本時,釘值測試應紅。」

file: `scripts/test_lumos.py:92944` `_DOOR_SCAN_LOGIC_FUNCS` 目前沒有 `_h2_section_lines`、`_visible_lines`、`_fence_regions`、`_strip_inline_markup`。忘了加,`t_door_scan_logic_version_pin` 照樣綠。這也跟「其餘實作前應該紅」打架。測試應另外斷言清單含這幾支。

**F7. 要留的測試裡,至少一支不改就會紅,卻沒列在要跟著改**

severity: minor

blocking: 否。跑子集就會發現。

引句:「另外四支名字帶 nogo 或用同一份假計劃、實際守別的東西,也要留:」

file: `scripts/test_lumos.py:92135` `t_light_gate_fails_bad_types` 的第①段斷言推送前 rc1 且講型別不對。那條路只經過要拿掉的輕量審,只有 `loop status --light` 那段能留。

`t_prepush_nogo_light_bad_paths` 的①③④同樣靠推送前輕量審,只有②能留。「守什麼」寫對了,但應明寫哪幾段要拿掉。

**F8. S12 的字面要求與「條款不改」衝突**

severity: minor

blocking: 否。工具本身不會擋。

引句:「而且改到的筆記裡不應有指到不存在測試的綁定」

原計劃 S1 到 S54 的條款行綁著大量要刪的測試,範圍 6 又說條款不改。file: `scripts/lumos:67430` 條款行不是作廢時不查測試存在,所以範圍 6 可以一次推上去,doctor S20 也不會列。但 S12 照字面不成立,應改寫成「doctor S20 與 note-shape 不報(條款定義行除外)」。

**固定席節點**
- [[Systems/design-loop]] 的處置閘第五步合約:處置閘即時判定入口不動,這次修補不破壞。
- [[Systems/lumos-cli-read]] 的 search 排除 superseded 合約:不受影響。原計劃改成被取代後,預設搜尋找不到它,屬合約本意。
- [[Systems/規格閘]]:受 F1、F2 影響。
- [[Issues/輕量設計審紀錄只在本機帳乾淨clone推送誤擋]]:整道檢查撤掉後結案,合理。

其餘抽查的宣稱與程式相符:預期值表閘的生效日與重判門、`_spec_gate_full_row` 拆掉後沒有別的讀者需要整列、`_design_loop_cmd` 與 `_nogo_spec_arg` 另有使用者。本席只讀檔與 grep,沒跑測試,也沒建臨時目錄。

總結:最嚴重是 major,blocking 2 條(F1 收尾會關掉仍有效的回頭條件、F2 S6 的比對漏掉現況說法且會誤中)。
