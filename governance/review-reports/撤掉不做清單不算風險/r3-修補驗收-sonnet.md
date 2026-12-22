severity: minor

上一輪兩條 major 的修法方向都成立:原計劃只關 2027-03-15 那一條;S6 的比對式現在抓得到 `Systems/規格閘.md` 第 253、38 行。其餘六條的檢查結果如下:
- S10 有寫要重跑規格閘與空殼補法,但寫過頭,見 F2。
- 「只變嚴」那句與天花板已補,但新句子有一處不準,見 F3。
- S5 提交日期回填、S11 補斷言、兩支測試寫明保留哪幾段、S12 改寫,照字面做都可行。

**F1. 要「搬」的三條回頭條件,`Systems/規格閘` 早就有了**

severity: minor

blocking: 否。照做只會多出重複的提醒,不會漏掉追蹤。

引句:「原文搬到 [[Systems/規格閘]],原處標 `[closed:]` 並寫明搬去哪」

file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:288` 已有換 Python 版本那條 `REVISIT:2026-12-31`。

file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:293` 已有漢字間空白那條 `REVISIT:2027-01-15`,並多了「2026-10-14 量 0 份」。

file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:304` 已有硬換行那條 `REVISIT:2026-12-31`。

照字面「原文搬到」,同一篇會出現兩套同日期的回頭條件。應改成「那三條在 [[Systems/規格閘]] 已有,原處標 `[closed:]` 指過去;原計劃多出的句子併進既有行」。例如第 189 行後半「若有人回報非中英文計劃…」那一句,第 288 行沒有。上一輪那條發現說「關掉就沒人提醒」,前提其實不成立。

**F2. 「兩個出口」都套上空殼補法,標高風險那個出口用不到**

severity: minor

blocking: 否。多叫使用者做一輪不必要的換空殼,不會讓閘放錯或擋死。

引句:「兩個出口都要再跑一次規格閘;已經實作完、還在進行中的計劃重跑會落到既有的」

file: `scripts/lumos:18169` 只有 `door == "low"` 且紅綠不符時,才走 `_spec_gate_low_not_red`,也就是「實作後才跑」。

標了 `plan_risk: high` 的計劃重跑時門是 high,不會落到那段。只有「改寫那一句」這個出口會。S10 的擋下訊息若照字面寫,會叫走高風險出口的人也去換空殼。

**F3. 天花板的前提句對第三種計劃不成立**

severity: minor

blocking: 否。只是風險敘述,不影響實作行為。

引句:「下面三種計劃沒有有效的風險低留痕時」

file: `scripts/lumos:19084` `full = _live(prel, n) and rec and _rec_plan_risk(rec) == "low"`。

第三種(狀態不是進行中、也不是這次改到的 done)`_live` 為假,就算有有效的風險低留痕,也不會重判。撤掉 `scripts/lumos:19094` 那一支之後,這類計劃有沒有留痕都不會被抓。應把前提句限定在前兩種,第三種寫成「不論有沒有留痕」。

**F4. 「命中 51 行,都是要改的」對不上,也跟放行清單打架**

severity: minor

blocking: 否。這是量測敘述,S6 的測試以實掃為準。

引句:「2026-12-22 在現況上試跑命中 51 行,都是要改的。」

我照 spec 字面用唯讀 python 掃 git 追蹤的檔,排除 spec 列的目錄、WHY、PITFALL、作廢行與測試檔,並拿掉那兩個專有名稱,得 47 行。不排除 WHY 那幾類得 52 行,不拿掉舊審查編號得 50 行。spec 沒寫掃哪些檔,所以我重現不出 51。

「都是要改的」也不成立:命中裡有 `scripts/lumos:15337` 與 `Systems/規格閘.md` 第 38 行,下一句就把這兩行列為放行的版本沿革。

放行清單的兩類夠用,沒看到其他改完仍必然命中的現況行。

另外有些講舊規則的行比對式抓不到,要靠人照範圍 4 清,例如:
- file: `skills/lumos-design-loop/templates.md:75` escalate 那一條。
- file: `scripts/lumos:26990` 註解「規格閘推送前的輕量審也吃這個預設判法」。

**F5. S7 被寫成有「新加的那段」**

severity: minor

blocking: 否。措辭問題。

引句:「S7 與 S11 的現有部分實作前就綠,新加的那段要紅。」

只有 S11 加了新斷言。S7 的測試照範圍 5 只改說明文字,沒有新加的段落,應只寫 S11。

其他核過、與程式相符的宣稱:
- `_DOOR_SCAN_LOGIC_FUNCS` 目前不含那四支函式。
- 生效日取建立日與首次進 git 日期的較晚者,後者讀的是提交者日期。
- `t_light_gate_fails_bad_types` 與 `t_prepush_nogo_light_bad_paths` 哪幾段靠推送前輕量審。
- `t_prepush_spec_gate_done_stale_still_checks_nogo` 的第二段不靠這條規則。

本席只讀檔、grep、唯讀 python,沒跑測試、沒改 repo。中途有一個指令因等待標準輸入卡住,已停掉重跑。掃描用的暫存腳本在 `/private/tmp/claude-501/s/958628525410/scratchpad/s6_seat.py`,沒寫進 repo。

總結:最嚴重是 minor,blocking 0 條。
