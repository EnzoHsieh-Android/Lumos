severity: major

兩條 major:參考檔的記帳範本照打會被工具擋下;light 寫「最多兩輪」,但兩席各記一筆後其實只跑得了一輪。另有四條 minor。實驗做在自己的臨時 repo,目錄已照指定指令刪除。

跑過的文件守衛子集(`t_reference_residual_lens_docs`、`t_role_cards_guard`、`t_design_loop_manuals_spec_freeze`、`t_arch_target_rule_show`、`t_skill_single_source`、`t_tension_doc_sync`、`t_data_state_lens`、`t_templates_`、`t_nodehome_rules_in_hint`、`t_roster_code_high`)全綠。

## F1 參考檔第 5 步的記帳範本缺 `--report`,照打被擋

severity: major
blocking: 是
引句:「lumos canary record none --loop <id> --severity <worst> --findings <M>」
file: `skills/lumos-design-loop/reference.md:131`

情境:照〈每一輪(照做)〉第 5 步抄範本記帳,工具回 rc2,帳沒記下。範本沒有 `--report`,而 `SKILL.md` 寫「審查席記帳必附報告」。

同一段還有兩處過時:
- `<M>` 定義成「裁決後存活折入的真 finding 條數」,`SKILL.md` 第 7 步說填「存活條數」。
- 第 136 行仍寫「供收斂閘 G2 枯竭錨機械讀取」。G2 屬於已移到 `history.md` 的舊閘。

這段指令本文是既有舊文,不是這次新寫的;但本次清理改過它的標題,沒修到內容。

依據: repro: `lumos canary record none --loop y --severity clean --findings 0 --auditor sonnet --spec <計劃> --reviewed <sha> --tier light --scope-lines 10`
```
擋下:審查席記帳(帶 --loop/--auditor)一定要附 --report 審查報告檔——不附報告的審查帳事後無從重驗;…
rc=2
```

## F2 light 兩席各記一筆,第一輪就把上限用完

severity: major
blocking: 是
引句:「任何一筆出過 major 以上 → **永久不過**(下一條的升級);最多兩輪。」
file: `skills/lumos-design-loop/reference.md:57`

情境:本次改成 light 派通才與架構對齊兩席,`SKILL.md` 要各席各記一筆,且 light 不帶 `--round`。工具在沒有輪次時數的是帳的筆數,上限 2,所以第一輪兩筆就滿了。之後只要計劃檔改過(指紋對不上,閘說「需再過一輪」),`loop next` 回 `cap-reached`,手冊講的第二輪不存在。

依據: repro: 同一編號記通才、架構對齊各一筆(clean),改計劃檔一行,再跑 `loop next x --spec <計劃>` 與 `loop status x --light --gate`
```
[next] x:現在狀態 cap-reached,分級 light,接下來第 3 輪,這輪要 1 人審,最多跑 2 輪
  note: 跑滿 2 輪還沒收斂——停下來,剩下的交給人裁決,別無限燒下去
⛔ LIGHT GATE FAIL(x 沒通過,卡在):spec 於審計後被改動(窗末 result ≠ 當前檔),需再過一輪
```

## F3 「名單上的每一席」會把條件外家席也派出去

severity: minor
blocking: 否
引句:「一輪 = **同一則訊息內平行派 `lumos loop next` 名單上的每一席**」
file: `skills/lumos-design-loop/templates.md:559`

情境:standard 與 high 的 `loop next` 名單含「外家否決」,它標的是「條件席;需要時才派」。照「每一席都派、以名單為準」會叫起外家模型花錢,跟同節第 2 點「預設不派」矛盾。`reference.md:203`〈四、編制〉是同一種寫法。改成「名單上標必派的每一席」即可。

依據: file: `skills/lumos-design-loop/templates.md:564`

## F4 `W` 的定義被刪掉,用的地方還在

severity: minor
blocking: 否
引句:「- **判讀(編排者一次跨 W 份做)**」
file: `skills/lumos-design-loop/templates.md:566`

情境:本次刪掉「W 由 tier 定」那條和〈四〉裡的 W 說明。`templates.md` 仍有「(W>3)資源併發」(第 562 行與 §7.7 表)和「跨 W 份」,`reference.md` B2 仍有「W 寬 panel」。讀的人查不到 W 是什麼,也不知道 standard 要不要派資源席。

依據: file: `skills/lumos-design-loop/templates.md:562`

## F5 節點還原仍叫人新寫非合約的 `KEY:` 行

severity: minor
blocking: 否
引句:「KEY=關鍵事實,**步驟 2 的共用清單落這裡**」
file: `skills/lumos-project-notes/reference.md:1190`

情境:紀律區塊規定「`KEY:` 新寫只用於合約行」,本次也把 Issues 與 FLAG 那兩處的 KEY 改掉了。同一次改寫過的步驟 4 仍叫人把共用清單寫成新的 `KEY:共用面:…`,而且 `summary-add` 會收下,不會擋。

同一行另寫「**DECISION 行要手動加**」,緊接著又說用 `summary-add` 改;`09-節點還原.md` 寫的是「DECISION 行也這樣加」。「手動」容易讀成手改檔案。

依據: file: `scripts/templates/graph-discipline.md:55`

## F6 light 改成兩席後,還有「單席/單人」的殘句

severity: minor
blocking: 否
引句:「此類 spec 的洞藏在**公式邊界與母體定義**,單席＋探針接不住」
file: `skills/lumos-design-loop/reference.md:40`

情境:同一檔下面已改成派兩席,這裡仍以「單席＋探針」描述 light,「探針」也屬停用的 canary 流程。`SKILL.md:56` 的「light 分級不帶 `--round`(單人不分輪」同樣過時,讀的人會以為 light 只派一人。

依據: file: `skills/lumos-design-loop/reference.md:55`

## 圖譜固定席逐條判定

這包只改 skills 底下的手冊,沒動 `scripts/lumos`、掛鉤或測試。
- **`design-loop` 合約(處置閘第五步)**:手冊的條款綁定說法沒有放寬,不破壞。
- **`lumos-cli-read`、`測試假綠形態`、`bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle` 的合約**:守的是程式行為,本次沒改程式,不受影響。
- **`pitfalls-code-loop`、`loop-convergence-recording` 與只列名的節點**:沒發現行為宣稱被破壞;上面幾條是手冊跟工具行為的落差。

## 其他查過、沒問題的

- 新的摘要範例:`lumos lint` 0 錯,`note-shape` 通過。唯一提醒是佔位字 `when-gone:路徑`,照抄才會中。
- `verification` 的狀態值清單跟程式的 `_STATUS_ENUM` 一致。
- `summary-add`、`summary-line`、`append … tags` 照手冊寫法可以跑。
- 指向 `history.md` 各節的段名都存在。
