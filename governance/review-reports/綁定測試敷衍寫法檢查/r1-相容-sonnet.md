severity: major

## 實測(不是 finding)
- 我拿 `/Users/enzo/harness/lumos-android-lab` 現有的測試實跑 `_tg_functions` 與 `_tg_has_assertion`。範圍是 `app/src` 底下 11 支 Kotlin 測試檔、58 支測試函式。
- 括號全部配得平,`_tg_has_assertion` 判無斷言的是 0 支。
- 我另用近似的正則粗估新四條:`assertEquals(x, x)` 與 `assertTrue(true)`、單獨成句的 `assertThat(r)`、`private`、`= runBlocking` 沒寫 `: Unit`。全部 0 命中。
- 該專案測試裡沒有 mockk(`every {`、`coEvery`),`tq/mock-echo` 沒有可命中的對象。
- 計劃裡 70 個 `[test:名]` 都能對到唯一的 `fun 名`。
- 結論:這個專案上線時預期冒出 0 條。它是 AI 在規格閘底下寫的受控實驗專案,不能代表一般專案。
- 計劃的 RETIRE-IF 沒有基線數字。這份可以當第一個基線:上線首日 0/58。

## I1 抽成 `_tg_fn_findings` 之後,紅燈版鏈 `_tg_rb_chain` 會把新四條轉成重複的 `tq/redbase-weakened`
severity: major
blocking: 是

照字面實作:新規則放進 `_tg_fn_cands`,`_tg_rb_chain` 照舊呼叫它。`_tg_rb_chain` 只跳過 `tq/no-assertion` 和 `tq/catch-no-fail` 這兩條,其餘候選一律改寫成 `tq/redbase-weakened`。

- `file: scripts/lumos:57229-57232` 是這段迴圈。
- 新規則只看 `cur` 本身,不比 `prev`。鏈上有 N 步就各判一次,每步的 `tok` 不同,指紋就不同。
- 具體場景:規格閘判紅時存下的紅燈版是骨架 `assertThat(result)`。作者推送前補成 `assertThat(result).isEqualTo(15)`。
  - 鏈是「紅燈版1 → 紅燈版2 → 推送版」。中間那份仍有 dangling 的步驟會列一條 `redbase-weakened`,訊息寫「被改弱了」,但實際是改強了。
  - 每條各要一次放行,語意也錯。
- 既有的 `tq/no-assertion` 就是因為同一個原因才被排除在外。
- 這會直接改變既有的紅燈版鏈行為,違反〈不做〉第 5 項「不改 test-guard 既有規則的判法」。計劃沒提到這條鏈,S5 也沒覆蓋。

建議改法:
- 把新四條放在「只判單一版本」的 `_tg_fn_findings` 裡,`_tg_rb_chain` 用的比對函式不要吃進它們。或者讓 `_tg_rb_chain` 的排除集合改成「所有不看 prev 的規則」,由 `_tg_fn_findings` 匯出同一份集合,不要散落硬寫。
- 補一條測試:紅燈版是 dangling 骨架、推送版已補強,結果不得出現 `tq/redbase-weakened`。

引句:「判讀抽成不看改動前版本的一支(`_tg_fn_findings`),推送前比對仍只判新寫或改過的測試」

## I2 範圍 4「指紋同 test-guard 候選」會讓既有放行被規格閘誤套
severity: major
blocking: 是

`_tg_cand` 的指紋是 `sha256(規則 NUL 檔 NUL 身分 NUL nth)`,裡面沒有「哪一道閘」。

- 規格閘直接用同一份指紋去查 `.lumos/lint-waivers.json`,就會把早前推送時放行的項目,在規格閘整個放掉。
- 具體場景:TDD 骨架 `fun t_x() { repo.load(1) }` 當初被 test-guard 報 `tq/no-assertion`,作者附理由「骨架,下一步補」放行了。之後這支測試被綁到新計劃的條款。S14 的「已放行」讓它永遠通過規格閘,本體仍然沒斷言,放行當時的理由已不成立。
- 反過來也一樣:在規格閘放行的,會順帶放掉日後 test-guard 對同一支測試的候選。
- `skip-added` 的 nth 是 `len(before)+k+1`,依改動前同身分的標記數而定。規格閘沒有改動前,nth 該取多少,計劃沒講。這和 test-guard 的指紋對不上時,「按指令放行了還是擋」會不確定。

建議改法(二選一寫進計劃,並加測試):
- 規格閘用帶前綴的身分,例如 `bound\x00` 開頭。只認規格閘自己印出的放行指令,不共用 test-guard 的放行。
- 或明寫共用,並規定放行紀錄必須比照 `choice:` 前綴那樣分開計數。在 S14 補一條:test-guard 舊放行不得讓綁定測試通過。

nth 要定為 1。

引句:「逐支逐條放行走既有 `lumos lint-waive`,指紋同 test-guard 候選」

## I3 推送前的併入點沒指定,容易掉進 `_spec_gate_push_scan` 的 `bad is None` 放行,標題與尾段也有現成的錯配
severity: major
blocking: 是

計劃只說「加進推送前的擋下清單」。`_spec_gate_push_check` 現有兩種併入法:

- `src_bad` 和範圍覆蓋放在 `_spec_gate_push_scan` 之外。
- `_spec_gate_push_scan` 回 None 時(測試跑不了、輕量審也沒擋),`bad, oks = [], []` 會把它整圈放行。

`file: scripts/lumos:17953` 起的 `_spec_gate_push_check` 就是這樣。

- 綁定測試寫法只讀靜態檔,不需要跑測試。若實作者把它放進 scan 那一圈,測試跑不了時就悄悄放行,等於 fail-open。
- 標題函式也有問題,`_spec_gate_push_bad_head` 在新標籤落到最後一個 fallthrough 時會寫成「N 份風險低計劃沒過」,這是錯的。
- 若混了 `src` 標籤,會寫成「風險低計劃的留痕與測試…」。
- `_spec_gate_push_bad_tail` 第一個條件是「不是 SOURCES、CHOICE、SCOPE 開頭就印把條款的測試做綠」。新標籤要加進排除元組,計劃只說「不講把條款的測試做綠」,沒指出是這一處。
- 另外「改到綁定測試所在檔」要找出進行中計劃,在每個消費專案的每次推送都會走。既有記帳(留痕有效、測試全綠)的計劃,會因別人改了同檔的無關測試而被擋。P3 已提,這裡補充:這是新的擋人來源,位置要寫死。

建議改法:
- 照 `src_bad` 的先例,在 scan 之外另開一圈併入,`bad is None` 不影響它。
- `bad_head` 與 `bad_tail` 各補專屬分支,寫進計劃並加測試:scan 回 None 時新標籤仍擋;只有新標籤時標題不得是「風險低計劃沒過」。

引句:「命中加進推送前的擋下清單,原因開頭 `[綁定測試寫法]`」

## I4 test-guard 四條新規則沒有過渡期,和規格閘那道的 2027-01-04 不對稱
severity: minor
blocking: 否

- `lumos` 是 symlink 分發。更新後,新四條對下一次推送就生效,範圍是新寫或改過的測試,沒有生效日。
- 照 `_SCOPE_COVER_SINCE`(`file: scripts/lumos:15341`)的先例,既有計劃有兩週緩衝。
- 專案 `lint_new.gate` 設 block 時,碰到舊測試(本體有任何變動)就被新規則擋。舊測試原本若有恆真斷言、`private`、`= runBlocking` 沒寫 `: Unit`,作者沒造成也會被擋。這和既有 `no-assertion` 的行為一致,但一次加四條,量大很多。
- 實測 lab 是 0,風險低。
- 規格閘那道的「舊計劃只印 ⚠」也沒有退場:
  - 計劃日期早於 2027-01-04 的計劃,綁定測試永遠只有 ⚠。
  - 推送前只重查新計劃,舊計劃推送時完全無訊號。
  - ⚠ 只在有人手動對它跑 `spec-gate` 時才看得到。
- 建議:在 test-guard 的新規則上用 `LUMOS_TQ_BOUND_SINCE` 之類的一個日期閘,生效前只報不擋。或在計劃寫明接受,並把 ⚠ 加進 doctor 的條數,讓舊帳有人看得到。

引句:「新計劃有命中 rc 1,舊計劃印 ⚠ 不擋」

## I5 規格閘新一道的插入點,與風險低的雙向門 `_spec_gate_twoway_gate` 的先後沒定
severity: minor
blocking: 否

`file: scripts/lumos:16721-16760` 的 `_spec_gate_front`,順序是 `prepare` → `twoway_gate` → `no_run` 提早收。

- 計劃寫「`_spec_gate_prepare` 之後、`--no-run` 提早收之前」,但沒說在 `twoway_gate` 之前還是之後。
- 在前:風險低計劃會因為寫法問題先被擋。作者看不到 keeps 與雙向門的訊息,得先修再回頭看。
- 在後:`twoway_gate` 擋下時看不到這一道。
- 另外 `--no-run` 提示(`file: scripts/lumos:3440`)是給作者逐篇診斷用的。新計劃命中時它也回 1,語意從「只驗句式與綁定」(`file: scripts/lumos:86877` 的 help)擴大了,help 與說明文字要同步改。
- 每次 `spec-gate` 都多印一行,含不適用那行。既有測試若逐行比對輸出,要列出要改哪幾支。
- 建議:寫明插在 `twoway_gate` 之後,並補一條不適用行不影響 rc、不影響既有輸出順序的測試。

引句:「插在 `_spec_gate_prepare` 之後、`--no-run` 提早收之前」

最嚴重 severity:major;blocking 共 3 條
