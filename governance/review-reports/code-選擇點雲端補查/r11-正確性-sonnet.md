severity: major

### F1 遠端有 `master/…` 或 `main/…` 分支、卻沒有同名主線時,雲端一律擋成「git 讀取失敗」
severity: major
blocking: 是
file: `scripts/lumos:100155`
引句:「got = _git_strict_aside(repo_root, "for-each-ref", "--format=%(objectname)", name)」
依據: repro: 小 git 專案(主線只有 `main`,宣告 C#),先跑一次 `choice-ci`;再推一條 `master/1.x` 分支到遠端、fetch,重跑。修前用 faf0ff0ec 的主程式,修後用 f8b88eead 的。
```
git rev-parse --verify -q 'refs/remotes/origin/main^{commit}'          → 離開碼 1(只有 origin/main/sub)
git for-each-ref --format='%(refname)' refs/remotes/origin/main        → refs/remotes/origin/main/sub

pre  沒有 master/ 分支 : rc1「選擇點 1 行沒有有效處置」
pre  多一條 master/1.x : rc1「選擇點 1 行沒有有效處置」(不變)
post 沒有 master/ 分支 : rc1「選擇點 1 行沒有有效處置」
post 多一條 master/1.x : rc1「選擇點沒查成:git 讀取失敗(重試過一次):git rev-parse --verify -q refs/remotes/origin/master^{commit}(離開碼 1)」
```
- **哪個輸入**:遠端有任何 `master/<名字>` 分支但沒有 `master`;或有 `main/<名字>` 但沒有 `main`。例如功能分支叫 `master/wip`,本 repo 的 `_CKC_LAYOUTS` 就列了這種名字。
- **走到哪一段**:`_push_mainlines` 一定會問 `origin/main` 與 `origin/master`。`_git_read_lost` 再用 `for-each-ref <名字>` 確認,而它會比對到 `<名字>/…` 底下的分支。輸出不是空的,就被判成讀取失敗。
- **壞在哪**:只有一條主線的專案,每一次雲端補查都被擋,改什麼都一樣。訊息給的出路(重跑、`git fetch --refetch`)都走不通。
- **歸因**:這次修補造成。

### F2 查計劃首次進 git 日期的 git 失敗,雲端仍然靜默放行
severity: major
blocking: 是
file: `scripts/lumos:17114`
引句:「讀 git 失敗重試一次,還失敗就擋,不當成沒有紀錄」
依據: repro: 同一個小專案,計劃開頭加 `created: 2020-01-01`,生效日在測試執行器裡設 `LUMOS_CHOICE_SINCE_CSHARP=2026-12-30`(計劃實際首次提交是 2026-12-31)。讓指定的 git 回離開碼 128,跑 `choice-ci`。pre 與 post 輸出相同:
```
正常                                              rc1 「選擇點 1 行沒有有效處置」
rev-parse --is-shallow-repository HEAD 一直失敗    rc0 「碰到的進行中計劃都早於生效日…✓ 沒有要擋的」
同上只失敗一次                                     rc0 同上
log --diff-filter=AR 一直失敗                      rc0 同上
```
- **哪個輸入**:要求處置的正式碼改動,加上一份 `created` 早於生效日、實際是之後才進 git 的計劃。照舊計劃複製一份、沒改日期就是這樣。
- **走到哪一段**:`_choice_requirement_langs` → `_plan_effective_day` → `_plan_head`、`_plan_first_days`。這兩支直接呼叫 `subprocess.run`,沒走 `_git_reread`。失敗時回 None,只剩 `created`,於是判成舊計劃。
- **壞在哪**:該擋的改動過了。驗收表「一直失敗要擋、只失敗一次結果不變」兩句都不成立。`r10-intake.md` 寫的「每一支失敗都擋,沒有例外清單」也寫得比實際好。
- **為什麼考題沒抓到**:`_CKG_SCENES` 六個布局都是「沒失敗時放行」。放行的路上走不到查計劃日期這一步,所以這幾支從來沒被弄壞過。
- **歸因**:原有漏查(修前同樣放行)。這次的修補宣稱收掉這一類,實際沒收到。

### F3 布局考題把任何「沒查成」都認成表上的「擋」
severity: minor
blocking: 否
file: `scripts/lumos_tests/test_choice_layouts.py:481`
引句:「if rc == 1 and "沒查成" in out and "自己出錯" not in out:」
依據: repro: 取布局 `{mode: decl, base: 1, from: develop}`,把 `_choice_ci_told` 換成一律回 `({}, "git-failed")`,再跑 `_ckx_run`。
```
正常                        [('擋', '擋')]   _ckx_why(x) = []
判定改成一律回讀取失敗       [('擋', '擋')]   實際訊息:沒查成·環境:git 讀不到主線那一版的平台設定
```
- **壞在哪**:修前要求訊息含「主線上還有」、「讀不懂」或「合進這條分支」。現在只要是擋就算對。`_ckx_why` 回空清單的那些列,擋錯原因也照綠。
- **歸因**:這次修補造成。別的考題可能仍抓得到這個改壞,所以只列小。

### F4 `_CKX_FAIL` 這張預期表沒有任何地方讀
severity: minor
blocking: 否
file: `scripts/lumos_tests/test_choice_layouts.py:65`
引句:「_CKX_FAIL = {"": "照原表", "config": "擋", "history": "擋",」
依據: file: `scripts/lumos_tests/test_choice_layouts.py:65`,grep `_CKX_FAIL` 只有這一行定義。
- **壞在哪**:實際的答案寫在 `_ckx_expect` 裡。改這張表不會讓任何考題變色。
- **歸因**:這次修補造成。

## 上一輪三題收掉了沒
| 組 | 案例 | 修前 | 修後 | 結論 |
|---|---|---|---|---|
| G1 | 預設分支設定寫壞,分支拿掉宣告、只改測試檔 | rc0「✓ 沒有要擋的」 | rc1「設定寫壞了,先修好」 | 這個案例已修復 |
| G2 | 維護線照訊息②逐字補宣告 | 訊息沒有②(只驗到照擋) | 指令 rc0,沒帶進 `n/next.txt`,重跑變成一般逐行檢查 | ②走得通;①這次我沒重跑,未判定 |
| G3 | 查設定歷史的 `log` 一直失敗 | rc1(late) | rc1(late) | 我取的布局分不出修前修後,未判定;其他 git 呼叫見 F2 |

- **原本正常的路徑**:只驗了「單一 `main`、沒有 `master/` 分支、改正式碼」,修前修後都是「1 行沒有有效處置」。其餘未判定。
- **沒跑完的**:`t_choice_ci_exit_commands` 與 `t_choice_ci_main_broken` 直接呼叫,在 58 秒限制內沒跑完(當時機器負載約 150),沒有通過或失敗的結果。全部布局、`-k`、整套測試都沒跑。
- **排除規則**:沒找到會讓答案不一樣的排除布局。「自動產生的檔頭沒有欄位寫錯」的理由不精確,因為 gen 模式的專案平台欄位一樣可能寫錯;但寫壞預設分支時兩種寫法判法相同,所以不列發現。
- **維度清單**:缺「遠端分支名跟主線候選名有前綴關係」這一維,F1 就在這裡。也缺「git 失敗發生在需要判要不要求的路上」,F2 就在這裡。
- **repo 狀態**:我沒改任何檔。臨時目錄已刪。

## 圖譜固定席
- **`pitfalls-code-loop`(RISK)**:這包修補沒動代碼審分級、留痕或 CI 流程檔,不影響。
- **`lumos-cli-lifecycle`(re-inject 合約)**:沒碰 re-inject,不影響。
- **`bound-tests-gate`(合約測試逐支真跑)**:沒改它的判定。`_lens_git`、`_nodehome_cat_blobs`、`_nodehome_cat_sizes` 是共用函式,讀碼看 `_GIT_STRICT` 是空的時只跑一次、原樣回,不影響。
- **`guard-kill`(離開碼優先序、JSON 單行)**:沒碰;共用的 git 包裝同上。
- **`測試執行器`、`專案檢查總表`**:這包沒改執行器或總表,不影響。
- **`測試假綠形態`(還原翻紅要配前置斷言)**:新考題有「沒有失敗時放行」的前提斷言。但前提只涵蓋放行路徑(F2),布局考題認答案放寬了(F3)。
- **`lumos-cli-read`(search 排除 superseded)**:沒碰 search,不影響。
- **只列名的其餘節點**(`loop-convergence-recording` 到 `judge-severity-gate`):這包只動選擇點雲端判定、git 讀取包裝、考題與兩篇筆記,讀 diff 沒看到改到它們描述的行為;我沒有逐篇打開。
- **新增殘留**:沒有新增。diff 裡沒有新的殘留索引或問答列。
- **證據包**:0 筆。

最高等級:major(F1、F2)
