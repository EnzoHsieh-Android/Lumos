severity: minor

審查結論:沒有 blocker 或 major,4 條 minor。改成「待辦」的核心效果,我在臨時專案上重現得到。

**實際走過的結果(C#)**

| 情境 | 推送前檢查結果 |
|---|---|
| 原樣的新專案 | 過 |
| 計劃是待辦,加一支有 `if` 的程式 | 擋「無規格」 |
| 改成進行中、沒寫條款 | 放行(已知限制) |
| 寫了條款、沒補預期值表 | 被預期值表那道擋,跟開頭第 5 步講的一致 |

- 字串替換在目前的骨架上會命中。`lumos set`、`append`、`spec-gate` 三個指令都打得動。
- `python3.14 scripts/test_lumos.py -k t_newproj_first_plan_is_not_a_spec` 是 10 過 0 敗,本機有 ast-grep,兩半都跑到。

**改成 todo 之後會不會少提醒**
- 待決問題提醒只看這次推送碰到的計劃檔,不看狀態。
- 總表「敏感路徑」那列仍顯示「等人決定」。
- 〈依據來源〉的健檢涵蓋 todo 與 doing。
- 只認 doing 的地方(規格閘的留痕提醒、超過天數沒留痕的提醒、用落點找計劃)對沒寫條款的空計劃不會漏擋;後兩處我只讀了程式,沒實跑。

### a1 scripts/new_project.py:27
severity: minor
blocking: false

引句:「就是程式裡有條件判斷這類選擇、卻還沒走完上面幾步。做完這幾步,這一段就刪掉。」

位置是 `PLAN_NEXT` 的最後一段。失敗場景:使用者的第一個提交(骨架原樣)就會收到筆記形狀檢查的提醒,點名這行工具自己產的字是「還沒有/尚未」的現況句,並要求改寫成 `REVISIT:` 行。新專案什麼都還沒做就被自己的範本唸。只提醒,不擋。把「卻還沒走完」換個說法就能避開。

依據: repro: 隔離 HOME 下 `git init` → `lumos init --no-pull --stack csharp --name p` → `git add -A` → `git commit -qm "chore: 建立專案骨架"`
```
提醒:這次提交新寫了 1 行「還沒有/尚未…」的現況句,沒有寫成回頭條件行(note_shape.negation=warn,不擋)…
  docs/p-knowledge/Projects/第一個功能_計劃.md:27  > 推送被擋「無規格」,就是程式裡有條件判斷這類選擇、卻還沒走完上面幾步。做完這幾步,這一段就刪掉。
commit=0
```

### a2 scripts/lumos_tests/test_new_project.py:1978
severity: minor
blocking: false

引句:「0 < tell.find("〈驗收條款〉") < tell.find("lumos set 第一個功能_計劃 status doing") < tell.find("lumos spec-gate 第一個功能_計劃")」

位置是 `t_newproj_first_plan_is_not_a_spec`。失敗場景:測試只守三個字串的先後,只實跑第 3 步。我在臨時 clone 裡一次做了三處改壞,測試仍全綠:
- 刪掉第 2 步(請人答題)。
- 第 4 步換成不存在的指令 `lumos land`。
- 刪掉「一條都沒寫就改成進行中…等於沒人把關」這句已知限制的警告。

第 4 步少了或寫錯,之後只改程式、沒動計劃檔的推送,會因為計劃沒連到那支檔而被擋「無規格」(這個後果是讀程式推的,沒實跑)。S16 條款沒要求守第 4 步,所以列 minor。建議把開頭每一條 `lumos …` 指令都抽出來實跑。

依據: repro: 改壞後跑 `python3.14 scripts/test_lumos.py -k t_newproj_first_plan_is_not_a_spec`
```
10 passed, 0 failed
```

### a3 scripts/new_project.py:24
severity: minor
blocking: false

引句:「4. 寫明落在哪篇筆記:`lumos append {PLAN_NAME} lands_in Systems/名稱`」

失敗場景:照字打會成功,rc=0,`lands_in` 多出一項不存在的 `Systems/名稱`,沒有任何提示,那個改動也沒連到任何筆記。原骨架的寫法是 `Systems/<名稱>`,看得出是佔位。五步裡也沒提那篇 Systems 筆記要先建(`lumos new system … --code …`);不建的話,提交程式時會先被「每支檔有家」擋下。建議寫成 `Systems/<名稱>`,並帶一句先建家。

依據: repro: `lumos append 第一個功能_計劃 lands_in Systems/名稱`
```
✓ append Projects/第一個功能_計劃.md: lands_in 多了一項 Systems/名稱
rc=0
```

### a4 scripts/lumos:48435
severity: minor
blocking: false

引句:「開頭講下一步,結尾加一節測試從哪裡抄。狀態改成待辦:還沒有條款就標進行中,會頂替成規格」

題號 be-api-compat,位置是 `_init_project_table`。失敗場景:舊版初始化過的專案,那份空的 `doing` 計劃留在原地。重跑 `init --stack` 時因為檔案已存在而整段跳過,不改、也不提醒。總表不會提到它,這類專案仍然帶著同一個洞。不蓋使用者的檔是對的;若要補,印一句「第一份計劃是進行中但沒有條款」即可。這條是讀程式得出,沒用舊版實跑。

依據: file: `scripts/lumos:48435`

---

**固定席節點逐組判定**
- **專案檢查總表(家)**:不影響各列判法、狀態值與分母;新增的 PITFALL 與實測行為一致。
- **測試假綠形態(★INVARIANT★)**:不破壞。新測試在有 ast-grep 時,正反兩面都有對照;沒有時在其他斷言跑完後才丟 `_SrcOnly`,訊息寫明哪半沒驗到。
- **授權與歸屬(★INVARIANT★)**:不影響,沒動白名單、授權檔或檔頭。
- **lumos-cli-read(★INVARIANT★)**:不影響,沒動 search。
- **bound-tests-gate(★INVARIANT★)**:不影響,沒動閘的邏輯。
- **測試執行器、arch-alignment-lens、test-quality-handbook**:不影響,只在既有分檔加一支測試。
- **只列名的其餘節點**:沒有逐篇讀。diff 沒改主程式與掛鉤,我沒看到會牽動它們的地方。

**其他**
- `skills/csharp-idioms/SKILL.md` 的「沒有那份就 `lumos new project`」這條路,產出的仍是沒條款的 `doing` 計劃。那句「先寫驗收條款」只掛在前半句,屬已知限制的範圍,不另列。
- 兩份手冊的其他說法,跟我走到的行為一致。
- `be-authz` 不適用,這次沒有端點。
- 我的臨時資料夾已照指定指令刪除,我沒有改 repo 裡的任何檔。

總結:四條發現,最高等級是 minor,都不擋。
