severity: major

## b1 S5 的環境變數那一組與 S6 的關閉開關,表裡寫的造法做不出來
severity: major
blocking: 是 這三處照表的字面用 `_csr_gk` 造會讓開關失效,設計沒有講要走 `choice-kill` 那條路,也沒有講直接呼叫 `cmd_guard_kill` 時新參數的預設值
- spec 段落:〈預期值表〉S5、S6;〈範圍〉2 的「沿用沒有被關掉」
引句:「正常指令加 `LUMOS_SKIP_CHOICE_CS_REUSE=1`;正常指令加 `--no-reuse-build`」
- 設計自己寫「在 `_choice_kill_body` 讀合併快篩開關的同一處讀一次,當參數往下傳到 `cmd_guard_kill`」。環境變數和旗標都只在 `choice-kill` 本體處理。
- S1、S2、S3、S9 的輸入描述(兩處壞法、各兩支測試、假 dotnet)是 `_csr_gk` 直接呼叫 `cmd_guard_kill` 的形狀。照字面的人會把同一套輸入加上 `env={"LUMOS_SKIP_CHOICE_CS_REUSE": "1"}` 交給 `_csr_gk`。環境變數沒人讀,S5 第四組與 S6 的「關掉那次 0 次」會假紅。
- `--no-reuse-build` 要交給 `_csr_ck`(`cmd_choice_kill(**kw)`)的參數名,設計沒給,也沒給 `cmd_guard_kill` 接的參數名。
- 兩處也沒講直接呼叫時沿用預設開還是關。`merge=None` 的既有慣例是預設關,S1、S2、S3、S9 又得預設開才造得出來。兩個實作者會做出不同預設。
- 走 `_csr_ck` 時,壞法是從原始碼的選擇點自己產生的,兩支測試來自 `_CK_CLAUSES` 的 alphaCase 與 bravoCase。S2 的「M1、M2」要改用 `_csr_repo(2, dotnet=True)`,設計沒寫。
- 佐證:`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:102075`(環境變數在 `_choice_kill_body` 讀)、`/Users/enzo/harness/lumos-cs-build-once/scripts/test_lumos.py:185608`(`_csr_gk` 不經過 `_choice_kill_body`)、`/Users/enzo/harness/lumos-cs-build-once/scripts/test_lumos.py:185628`(`_csr_ck`)

## b2 S3 的 M2b 用現有的 `_csr_recipes` 造不出來,照字面造出來的案例是空轉的
severity: major
blocking: 是 照字面造會得到永遠綠的測試,守不住「壞的那次不設記號」這條防線
引句:「M2b 跟 M2 改同一支檔、同樣的原文與壞版,只是另一處的編號」
- `_csr_recipes(groups=(1,2,3))` 的 old/new 由組號算成 `a{g} > b{g}`,所以 g3 的原文是 `a3 > b3`。「另一處的編號」照字面容易被做成 g3,它的壞版跟 M2 不同。
- 這樣 M2b/a 不論實作有沒有在逾時或編譯錯誤後清記號都不會帶旗標(文字不等於記號),五組的「M2b/a 不帶」永遠成立。只剩對照組在驗,而對照組驗的是 M2/b。
- 要造對,得手動複製 M2 的配方字典,把 `group` 與 `invariant` 改成不同值。`invariant` 若相同,`_kill_recipe_id` 會把兩條當同一身分。`group` 若相同,M2 被判停後 M2b 會被略過。設計沒寫這些造法。
- 假測試指令的行為是依(測試名、壞版編號)查表,所以 M2b/a 與 M2/a 的行為必然相同。設計沒寫,但不致命。
- 對照組要成立,M1 必須也綁 a、b 兩支,好讓基準先量齊。不然 M2/b 第一次遇到基準,會把記號清掉,對照組的「M2/b 帶旗標」做不出來。S3 沒寫 M1 綁幾支。
- S3 逾時那一組沒說要把 `LUMOS_KILL_TIMEOUT_FLOOR` 壓低,預設的 20 秒會讓測試睡很久。S4 有寫,S3 沒寫。
- 「第 N 次」造法:`_kill_after_write` 每個壞法有寫檔一次、還原一次,共兩次。M2/a 寫檔是第 5 次,M2/b 寫檔是第 7 次,而且 M1 要兩支測試才算得出來。S3 與 S9 都沒說怎麼指到那一次。
- 佐證:`/Users/enzo/harness/lumos-cs-build-once/scripts/test_lumos.py:185557`(`_csr_recipes`)、`/Users/enzo/harness/lumos-cs-build-once/scripts/test_lumos.py:185492`(假測試指令依壞版編號查行為)、`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:36895`(`_kill_revert` 也呼叫 `_kill_after_write`)、`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:33540`(`_kill_recipe_key` 用 invariant、file、old 算身分,實際行號以 `_kill_recipe_id` 附近為準)

## b3 S4 量不到〈範圍〉3 兩個宣稱,而且第三組最後一句沒有觀察手段
severity: minor
blocking: 否 只是條款覆蓋與觀察手段不足,不會讓實作做錯
- spec 段落:〈範圍〉3、〈預期值表〉S4
引句:「沒有多的呼叫、結果裡沒有 M2/b 那一列、原始檔內容等於原版」
- 隔離工作樹在 `cmd_guard_kill` 結束時就被收掉,測試跑完後讀不到「原始檔內容」。要看得到得用 `keep_worktree`、或在 `_kill_revert` 或 `_choice_cs_halt` 掛替身,設計沒講。
- 停止條件那一組可用 `should_stop=lambda: len(b.calls) >= 7` 這種寫法造出來(先確認呼叫序號)。這個寫法沒寫進設計。
- 〈範圍〉3 說沿用逾時要「記號清成空」,沿用沒結果退回重跑要「重新設記號」。S4 兩組都沒有後續的 M2b 測試去量這兩件事,實作漏做也全綠。
- 佐證:`/Users/enzo/harness/lumos-cs-build-once/scripts/test_lumos.py:182389`(既有 `should_stop=lambda: len(b.calls) >= 2` 寫法)、`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35178`(收樹在 `finally`)

## b4 S10 的函式沒有名字也沒有簽名,表裡也缺條款宣稱的 tab 與行尾案例
severity: minor
blocking: 否 輸出值我逐條實算過,表裡七條都對,只是沒給名字、簽名與案例
- spec 段落:〈預期值表〉S10、〈範圍〉2
引句:「直接呼叫插旗標的那支函式,輸入七條指令」
- 沒講函式名、收展開後的指令還是收 `run_cmd`、回傳字串或 None。另外「一個以上的空白或 tab」的 tab 案例沒有一列,是 `[ \t]+` 還是 `\s+` 沒人驗。
- 我實算的結果:`dotnet\ttest`、`dotnet test`(行尾)、`dotnet test;echo`、`dotnet  test  ` 都會插成合理的結果。`"dotnet" test` 與 `dotnet\ntest` 不沿用,方向是少省。
- `dotnet test.cs` 這類 `test` 後面接 `.` 的寫法會被插成 `dotnet test --no-build.cs`。這條很罕見,不要求處理,只提一句。
- 佐證:`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:34175`、`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:34782`

## b5 S5 只量 `=1`,沒量「其他值與沒設一樣」,分片子程序帶旗標也沒有條款
severity: minor
blocking: 否 條款漏量,不是行為矛盾
- spec 段落:〈範圍〉2 的「沿用沒有被關掉」、〈驗收條款〉S5
引句:「恰好是 `1`(其他值與沒設一樣)」
- 範圍 2 另寫了「分片子程序的指令照 `--no-merge` 的寫法把旗標帶下去」。S5 沒有 `LUMOS_SKIP_CHOICE_CS_REUSE=0` 或 `true` 的列,實作成「有設就關」也全綠。
- 分片子程序帶旗標沒有任何一列在量。照 `--no-merge` 的先例,這件漏掉會被分片悄悄開回去。
- 佐證:`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:102075`(「只認 1」那一行)、`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:101684`(分片參數帶 `--no-merge`)

## 已查過、無發現
- 〈範圍〉1「前五件都成立才記」清單 6 項,前五項是條件、第六項是何時清。〈範圍〉2「前五件都成立就沿用」清單 6 項,前五項是條件、第六項是說明。兩處計數對得上,沒有互相打架。
- S3 條款列五種,表也是五組,逐一對得上。S5 條款與表各五組對得上。S1 條款與表對得上。
- S10 七條指令的預期輸出,我用 `_DOTNET_CMD_RE`、`[ \t]+`、整詞 `test`、`_CHOICE_CS_OPT_R` 逐條實算,與表完全一致,包括 `dotnet  test`、`dotnet.exe test`、`/usr/bin/dotnet test`、`-- a b`。
- 編譯錯誤那一組的造法成立:`_CS_COMPILE_ERR_RE` 認得 `src/A.cs(3,5): error CS1002: ; expected` 這一行。不論離開碼是 0 或 1,`_choice_cs_judge` 都回編譯錯誤判定,`stop_group_on` 的 `compile_error` 會讓 M2/b 被略過。逾時組的 `timed_out_weak` 也在 `_CHOICE_STOP_ON` 裡。
- 「不寫結果檔」與「零筆」兩組的判定是 error,不在停組集合裡,所以 M2/b 照跑,與表一致。
- S11 讀回事件走 `_ck_gov(root, kind="choice-kill")` 這個現成的讀法,可行。
- S4 第一組與第二組的造法可行:`_kill_run` 的 spy 與 `_choice_cs_judge` 的替身都能掛,而且判定函式拿到的是原指令。
- 基準會清記號、基準在 M1 時就量齊的前提,與 S1 表裡「M1/a、M1/b 之前各有基準呼叫」一致。
- 假 dotnet 的記錄 `CSR_DOTNET_LOG` 可以靠順序認出 M2/b 是第 7 次呼叫。暖身一次加基準一次共兩次,算進去就對。
