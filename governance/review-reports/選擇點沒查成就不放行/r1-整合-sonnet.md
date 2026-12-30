severity: major

## F1 守的測試清單是空的時仍然放行,對帳表卻把那支檔算成「查了」
severity: major
blocking: 是 — 照字面實作後,一個打錯的設定就能讓整圈不判而推送通過,違反完成條件
引句:「語法樹掃描與挑壞法都完成」

- **輸入**:宣告了 Kotlin 的平台,改到一行有壞法的正式碼,然後二選一:
  - 把 `platforms.*.root` 寫成不存在的目錄。
  - 在這次提交裡刪掉唯一守的測試。
- **走到哪**:`_choice_guard` 找不到綁得到的測試,`_choice_push_drop_unguarded` 把那個語言的行拿掉,接著 `if not guard["tests"] …: return []`。
- **壞在哪**:推送通過。對帳表裡「查了」的條件只看掃描與挑壞法,所以這支檔記成查了,帳上也寫通過。「不做」只豁免「全靠人驗的條款」,程式卻把它和「綁的測試不在這個平台」混在同一條放行路徑。
- **實跑**:臨時 repo 跑 `spec-gate --push-check`。對照組回 1;`root` 寫錯回 0;刪掉守的測試回 0。後兩次都印「這次的選擇點沒有測試守,只能人驗」。
- **建議**:分開兩種情形。條款全是 `[manual:]` 照舊放行並寫進帳。計劃綁了 `[test:]` 而在被推版本解析不到(平台根不存在、測試刪了或改名、設定讓找測試的程式掃不到)算「沒查成」並擋。「查了」的條件要加上「那些行真的走到判定」,另加條款與預期值列。
- file: `scripts/lumos:116571`
- file: `scripts/lumos:116614`

## F2 拿掉宣告仍要照查,但守的測試和手動入口都看不到那個平台
severity: major
blocking: 是 — S7 照字面做會得到放行,或擋下後沒有任何入口可以處置
引句:「這次才拿掉的宣告不影響這次要不要查,進主線之後才生效。」

- **輸入**:分支提交把 C# 平台宣告拿掉,同時改一支 C# 正式碼(S7)。
- **走到哪**:聯集只用在「有沒有宣告」。「平台設定讀被推版本裡的那一份」,那份已經沒有 C# 平台。`_choice_guard` 因此組不出任何 C# 守的測試。
- **壞在哪**:
  - 照現有流程,接著走 F1 那條「沒有測試守」,回 0。S7 的預期是 1。
  - 實作者若改成在這裡擋,手動入口 `_choice_manual_langs` 仍用工作目錄的 `_platform_declares`。`choice-points`、`choice-kill`、逐行放行都不處理 C#。行被擋下卻沒有入口可處置,`run_cmd` 也已經不在。`Systems/規格閘` 有同型的 PITFALL(生效日推到未來那一條)。
- **建議**:寫明宣告被拿掉時,守的測試、`run_cmd`、手動入口都取可信版本的那個平台設定。S7 加一條「照提示處置後推得出去」的斷言。
- file: `scripts/lumos:111388`
- file: `scripts/lumos:111749`

## F3 沒有圖譜的專案被擋後,單次略過要寫的帳沒有地方寫
severity: major
blocking: 是 — 兩種實作各自違反一條合約:永遠推不出去,或略過不留帳
引句:「先寫帳再放行;帳寫不進去就不略過。」

- **輸入**:宣告了平台、但沒有 `docs/` 的專案。S11 要求掛鉤擋下並印單次略過的寫法,使用者照做。
- **走到哪**:`_gate_event` 在 `docs/` 不存在時回 `None`(不適用)。現有的 `_choice_gate_event` 把 `None` 當寫成功。
- **壞在哪**:
  - 照現有慣例實作,就是放行而且一筆帳都沒有。
  - 照本條款字面把它當寫不進去,就永遠略不過,只剩 `--no-verify`。
- **同一段另缺的一格**:S11 沒寫掛鉤那條路怎麼認 `LUMOS_SKIP_CHOICE=1`。掛鉤「不自己判」,查詢指令要不要回「略過」、由誰寫帳,都沒有規定。S15 的測試只量規格閘那條路。
- **建議**:寫明沒有帳本時的結果,以及掛鉤路徑的略過由那支查詢指令處理。預期值表 S11 加「沒有圖譜且值為 1」一格。
- file: `scripts/lumos:3118`

## F4 略過訊息宣稱雲端仍會擋,但現在沒有任何雲端跑這道
severity: major
blocking: 是 — 照字面實作會對使用者印一句假的保證
引句:「講明不算查過而雲端仍會擋、留一筆帳」

- **輸入**:設 `LUMOS_SKIP_CHOICE=1` 推送。
- **走到哪**:S15 要求印「雲端仍會擋」。
- **壞在哪**:`.github/workflows/ci.yml` 裡沒有 `spec-gate`(出現 0 次),新專案範本也沒有 push-check。雲端補查列在〈不做〉,要另開計劃。原計劃〈做法〉也寫明 CI 不接。使用者或代理看到這句,會以為後面還有一關而放心略過。〈做法〉寫的是「有跑這道檢查的雲端」,S15 與預期值表丟掉了這個限定。
- **建議**:這份的訊息改成「目前雲端沒有跑這道,這次略過之後沒有其他關卡」。雲端那份合併時再改字,並讓 S15 的測試斷言現在這一句。
- file: `.github/workflows/ci.yml:253`

## F5 把審查等級比對的生效日鎖死,等於拿掉已裁定的應急停用開關
severity: major
blocking: 是 — 推翻一條有效決策,卻沒列進〈被推翻的舊裁定〉,也沒有替代出口
引句:「波及的其他閘:預期值表、依據來源、範圍覆蓋、情境題出處、審查等級」

- **輸入**:高風險審查等級比對出錯誤擋。維護者照 `Systems/pitfalls-code-loop` 在本機與 CI 設 `LUMOS_CODELOOP_TIER_MATCH_SINCE` 為遠期。
- **走到哪**:實作後只有執行器認這個值,所以它沒有效果。
- **壞在哪**:決策 d9 寫「設遠期可整個停用」,正文寫「應急回退用它(本機與 CI 設定都設),不改常數、不用 git revert」。設計寫「它們只會變嚴,判法不動」,忽略了這個值本身就是停用開關。`_codeloop_tier_env_key` 的提醒與 `tier-match-since-overridden` 事件變成死路。`FINDING_SEAT`、`REVIEW_BASIS` 的擋下訊息仍叫人 `unset`,`FIX_RECHECK` 的筆記仍寫可用環境變數改。
- **建議**:二選一。把審查等級比對等列為「使用者可用」並保留;或寫進被推翻表、給出新的停用方式,`lands_in` 加 `Systems/pitfalls-code-loop` 與 `Systems/loop-convergence-recording`。
- file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:425`
- file: `scripts/lumos:102860`

## F6 略過那次在專案檢查總表仍顯示「真的跑完並放行」
severity: major
blocking: 是 — 帳上欄位加了,總表的結論仍是錯的
引句:「規格閘的通過紀錄多一欄,逐語言寫」

- **輸入**:有進行中計劃的專案,用 `LUMOS_SKIP_CHOICE=1` 推送,或某語言記成沒查成但被逐檔放行。
- **走到哪**:`_spec_gate_push_record` 仍記 `spec-gate passed`,`checked` 是計劃數。總表的 `_saw` 只看 `checked>0` 與 `undecided`,判成 `ran`。
- **壞在哪**:那一列寫「最近一次真的跑完並放行」。S19 只要求總表「讀得出來」,沒有要求狀態跟著降級,所以多印一句就能過測試。另有兩格沒定義:
  - 沒有碰到計劃時 `checked=0`,那筆會被當成沒看過東西。
  - `scanned` 為假時改記 `fail-open`,不寫通過紀錄,新欄位整個遺失。
- **建議**:寫明欄位裡有「略過」或「沒查成」時,總表那一列是 `failed` 或 `partial`;略過時那筆帶 `undecided`。`fail-open` 那筆也帶這欄。S19 的斷言改量狀態。
- file: `scripts/new_project.py:336`
- file: `scripts/lumos:20336`

## F7 lands_in 漏掉掛鉤行為的筆記,多列一篇沒有改動的
severity: minor
blocking: 否 — 只影響筆記落點,不改程式行為
引句:「Systems/代理繞閘問人」

- `Systems/bound-tests-gate` 的摘要寫推送前規格閘「rc≠1 放行(fail-open…)」。S11 之後這句是錯的,而它是 `scripts/hooks/pre-push` 的家之一,沒列進 `lands_in`。
- `Systems/代理繞閘問人` 管的是 `bypass-ask-hook.py`。它本來就比對 `LUMOS_SKIP_` 前綴,設計沒有改它。
- **建議**:加 `bound-tests-gate`;`代理繞閘問人` 拿掉,或寫明要補哪一句。
- file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:38`

## F8 三份技能仍寫「沒裝 ast-grep 只提醒不擋」,S20 抓不到
severity: minor
blocking: 否 — 說明過期,推送行為仍照程式
引句:「提示文字、技能說明不再教人改生效日」

- `csharp-idioms/choice-points.md` 第 27 行、`swift-idioms/choice-points.md` 第 19 行、`lumos-code-loop/choice-points.md` 第 31 行都寫沒裝時只提醒。
- 代理照著讀,會以為可以不裝。S20 只查生效日建議與兩個新出路的字樣,這三句留著也會綠。
- **建議**:範圍 8 與 S20 加上「沒有只提醒不擋的舊說法」。
- file: `skills/lumos-code-loop/choice-points.md:31`

## 逐節結果
- **白話與用詞、為什麼、需求原話、重述**:已讀,無 finding。
- **範圍、正向對帳**:見 F1。
- **讀被推的那一版**:見 F2。
- **沒查成就擋**:見 F3。
- **逐檔放行**:已讀,無 finding。`choice-file:` 不會被 `choice:` 前綴誤認。`--ack --all` 的確認句、健檢與小結分類,設計已經點名。
- **單次略過**:見 F3、F4。預判與推送共用同一支判定;`choice-points`、`choice-kill` 的離開碼沒有因略過而需要改。
- **測試用設定**:見 F5。`ci.yml` 沒有設任何生效日變數。
- **帳**:見 F6。
- **被推翻的舊裁定**:見 F5。
- **驗收條款、預期值表、依據來源**:相關缺口併在 F1、F2、F3、F4、F6。
- **回退**:已讀,無 finding。
- **附加節點 `Systems/規格閘`**:它寫的「算不出來只提醒」會被本設計改掉,已在 `lands_in`。它記的「被擋下卻沒入口」PITFALL 會以 F2 的形式重現。

## 風險類逐類
- **守衛面**:有。F1、F2 是繞過路徑,F4 讓人誤信有後援。
- **相容與更新**:有。F5 拿掉既有開關。掛鉤與主程式版本不同步那一項,無新增隱患,掛鉤開頭已有版本握手。
- **帳與可觀測性**:有,見 F3、F6。
- **資安**:無新增隱患。放行理由與檔名照既有方式清控制字元,不連網路。
- **併發**:無。暫存目錄各自建立,放行檔沿用既有的鎖;本工具是單人、依序操作。
- **效能與資源**:無阻擋項。多一次改動統計與寫出測試檔,本次沒有另外量測。
- **Windows**:本次沒有實跑。執行器判定要比對暫存目錄與家目錄,實作時兩邊要先解成實際路徑再比(macOS 的 `/var` 與 `/private/var` 同理)。
- **金流、不可逆、對外送出**:無,只多寫帳欄位與放行紀錄。

實驗只在我自己的席位目錄裡跑,跑完已刪。repo 沒有改動。

總結:最嚴重等級 major,blocking 6 條(F1 到 F6),minor 2 條。
