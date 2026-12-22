severity: major

**1. 分層與依賴方向:大致對齊,有一處跨層的資料語意要留意**

- 對齊的部分:
  - 握手的版本號由 lumos 發(`hook-api`),最低版本寫死在掛鉤(`_PP_HOOK_API_MIN`),擋或放仍由掛鉤的回傳碼分支決定。這跟現況一致:掛鉤決定擋不擋,lumos 只負責印。
  - `push-summary` 回非零不改變擋不擋,也跟現況一致。
  - 碰到 128 以上走 `pp_stop_if_signaled`,跟其他閘同一條規則。
- 版本概念:
  - 新的「掛鉤介面版本」是整數,跟既有的 `LUMOS_VERSION` 人讀標籤分開。
  - 這沒有違反既有決定「版本號不是判準」。
  - 對照:`scripts/lumos:285-300`(`_version_text` 的說明)。
- 跨層的點:`code-loop` 那道的第四欄,掛鉤寫的是種類,lumos 才翻成句子。
  - 現況是掛鉤寫句子,lumos 只印。對照:`scripts/hooks/pre-push:127-136`(`pp_record_block` 的 `$3` 註解寫明「一句原因(寫死的…)」)。
  - 這讓同一欄靠閘名分成兩種意思,見下面的 finding 3。

**2. 命名與錯誤處理:大致對齊,有兩處跟鄰居不同(都是 minor)**

- 對齊的部分:
  - 握手失敗時用「擋下:…」開頭印訊息再 `exit 1`,跟 `pre-push:925-` 附近「擋下:建不出暫存檔」同一個寫法。
  - `_PP_` 前綴、`pp_` 函式前綴、`t_prepush_*` 與 `t_push_summary_*` 測試名也都順著現況。
- 不對齊的部分:
  - 參數順序:新的 `pp_record_gate <狀態> <閘名> <ref> <一句>`,跟 `pp_record_block <閘名> <ref> <一句> <重查指令>` 不同(`pre-push:127-136`)。
  - 狀態詞:`block`、`pass`、`skip` 跟治理帳既有的 `blocked`、`passed`、`skipped` 不同(`scripts/lumos:1998` 的 `_GOV_LOCAL_PAIRS`、`scripts/lumos:66575-66581` 的 room-guard 事件)。
  - 計劃的 `skipped` 欄也用了帳裡的詞,檔案格式反而用另一組。
- 小提醒:新子指令 `hook-api` 得登記進 `HELP_WHEN`(`scripts/lumos:108115`),不然 `scripts/test_lumos.py:36541` 的測試會紅。計劃沒提,但有測試兜底,不算不對齊。

**3. 第二種做法**

- 閘名與中文名會有第三份(對照現況):
  - 掛鉤「中斷就停」清單已有 13 筆「短名|中文名」。對照:`pre-push:92-105`。
  - 掛鉤裡每道「這次沒檢查」的 echo 也各自寫了中文名,例如「Room 守衛這次沒檢查」,對照 `pre-push:~797-806` 與 `pre-push:~819-830`。
  - lumos 還有治理帳的 `_KNOWN_GATES`(`scripts/lumos:22234-22285`),短名跟掛鉤不同:`home` 對 `nodehome-check`、`drift` 對 `drift-check`、`reread` 對 `note-reread`。
  - 新增的 `_PUSH_GATES` 又放一份短名到中文名,而且中文名的措辭跟掛鉤現有的不一樣,例如「裁判簽名」對「裁判簽名檢查(anchor verify)」、「每支檔有家」對「每支檔有家檢查」。
  - 計劃明確不併,理由是用途不同。守衛 S8 只核對掛鉤記帳用到的短名,不核對中文名,掛鉤新增的 4 句 echo 中文名漂移了沒人抓。
  - 新增的 echo 中文名沒有任何機制保證跟表同名,這就是原本沒有的第二份「中文名來源」。
- 句子表搬進 lumos(`_CL_KIND_SAY`)方向對,跟「句子只有一份」一致,不算第二種做法。
  - 注意 lumos 已有 `_cl_say_block` 按種類做 if 鏈分派(`scripts/lumos:107235-107247`)。新表是並排的第二個「種類到文字」對照,但用途不同(一句摘要對整段訊息),不判不對齊。
  - 名字跟 `_cl_say_*`(印訊息的函式族)撞前綴:`_CL_KIND_SAY` 是資料、`_cl_say_*` 是印出。
- 握手本身專案裡沒有既有做法可對,只有 `python-launcher` 那段「版本判斷全交給 lumos」(`pre-push:~226`)。新做法是掛鉤自己比整數,判不準是不是更一致,標 ⚠。

**4. 落點:有一處需要補**

- 掛鉤 `scripts/hooks/pre-push` 的家是 `Systems/bound-tests-gate`(about_code 有它,負責範圍寫「推送前掛鉤的閘順序與一次列出全部擋下原因」),選這篇合理。
- 但「句子只在一份」的舊 WHY 也在這篇,不在 `pitfalls-code-loop`:`bound-tests-gate.md:192`,綁著要被刪的 `t_prepush_cl_reason_table_matches_lumos`。
  - 同篇還有第 52、63、186、196 行講 `pp_cl_reason`、探針、簡版彙總。
  - 計劃〈範圍〉8 只明列兩條 WHY 標作廢(`secret-scan`、`contract-diff`),沒點名這幾條。
  - 計劃又把新的「`_CL_KIND_SAY` 是唯一來源」寫進 `pitfalls-code-loop`,那篇只管 `scripts/lumos`、沒寫負責範圍。
  - 結果「句子唯一來源」會一舊一新散在兩篇。
  - 建議新 WHY 寫進 `bound-tests-gate`,舊的第 192 行標 `[status:superseded]` 並指向它;`pitfalls-code-loop` 只留 `LUMOS-BLOCKS` 的輸出契約(它本來就有,`pitfalls-code-loop.md:335`)。

**不對齊的 finding**

finding 1:`_PUSH_GATES` 新增第三份閘中文名來源,而且沒有守衛。
引句:「閘的顯示名與順序只放在 lumos 一張表 `_PUSH_GATES`(短名 → 中文名,上面 12 道)」
引句:「中文名是被中斷時印的名字,用途不同,不併」
file: `scripts/hooks/pre-push:92-105` 中斷就停清單已有同一批閘的中文名,措辭不同
file: `scripts/lumos:22234` `_KNOWN_GATES` 的短名跟掛鉤不同(`nodehome-check`、`drift-check`、`note-reread`)
severity: major
blocking: 是
(建議:守衛把掛鉤各處中文名也納入核對,或讓 echo 與中斷清單的名字改成取自同一處。)

finding 2:`pp_record_gate` 參數順序與 `pp_record_block` 不同。
引句:「新增 `pp_record_gate <狀態> <閘名> <ref> <一句>`,只寫檔、不動兩個純量」
file: `scripts/hooks/pre-push:127-136` `pp_record_block <閘名> <ref> <一句> [重查指令]`
severity: minor
blocking: 否

finding 3:狀態詞跟治理帳既有詞不同。
引句:「狀態只有三種:`block`(擋)、`pass`(沒擋)、`skip`(這次沒檢查)」
file: `scripts/lumos:66575-66581` room-guard 事件用 `blocked`、`warned`、`passed`、`skipped`
severity: minor
blocking: 否

finding 4:第四欄在 `code-loop` 那道改放種類,舊掛鉤的 `code-loop` 擋下行因此失去句子。
引句:「唯一例外是閘名 `code-loop` 的 `block` 行寫擋下種類(〈範圍〉3),由 lumos 翻成句子」
引句:「空字串、`?` 或表上沒有的種類換成「代碼審判定擋下(細節在上面)」」
- 第二條引句內有「」是原文,保留供定位。
- 舊掛鉤寫的三欄 `code-loop` 行第三欄是句子,不在 `_CL_KIND_SAY` 表上,會被換成通用句。
- 這跟〈範圍〉2「三欄的行…句子照印」只對 `secret-scan` 那種例子成立,預期值表沒有 `code-loop` 的三欄案例。
- 這是舊掛鉤配新 lumos 最常見的一筆擋下。
file: `pre-push:127-136`(`$3` 一律是寫死的句子)
severity: minor
blocking: 否
(建議:非空且不在表上的值原樣當句子印,只有空值與 `?` 才換通用句。)

finding 5:落點把「句子唯一來源」寫進 `pitfalls-code-loop`,舊 WHY 留在 `bound-tests-gate`,而且沒列入作廢。
引句:「[[Systems/pitfalls-code-loop]] 寫 `_CL_KIND_SAY` 是擋下句子的唯一來源」
file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:192` 舊 WHY 綁將被刪的測試
severity: minor
blocking: 否

不對齊共 5 條,其中 major 1 條
