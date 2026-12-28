severity: major

第一輪的兩個原問題,在我跑的輸入上都已修好。這次修補另外帶進一個新的多記情況(F1),F2 是修改合併提交的舊漏記。

### F1 修改上一筆時把程式檔改名成非程式檔,正常提交被記成跳過
severity: major
blocking: 是
引句:「CHANGED="$(git -c core.quotePath=off diff-tree --no-commit-id --name-only -r "${_base[@]}")"」
歸因:有證據的修復回歸(只限修改上一筆這條路;一般提交改名的同類誤記修前就有,與這次修補無關)
依據: repro: 拋棄式 repo 掛 `git show <提交>:scripts/hooks/{pre-commit,post-commit}` 兩版。先正常提交 `tool.py`(30 行)加 `docs/x-knowledge/a.md`,再跑 `git mv tool.py tool.py.example && git commit --amend --no-edit`,不加 `--no-verify`。
```
修前 1784442fa: amend rename, NO skip: rc=0 0 -> 0
修後 927fee39c: 記下了:這次 commit 有 1 個程式碼檔沒帶筆記改動,已寫進跳過紀錄(不擋,只留痕)。
               amend rename, NO skip: rc=0 0 -> 1 {... "code_file_count": 1, "code_files": ["tool.py"]}
修後加 -M:      amend rename, NO skip: rc=0 0 -> 0
```
敘述:
1. 提交前檢查用的 `git diff --cached --name-only` 預設會偵測改名,只列出新名 `tool.py.example`。它不是程式檔,所以放行。
2. 提交後掛鉤用的 `diff-tree` 是底層指令,不偵測改名,會同時列出被刪的 `tool.py` 和新名,於是判成「有程式、沒筆記」。
3. 修前比的是整筆提交:`tool.py` 在父提交不存在,看不到它被刪,所以不記。改成跟 `HEAD@{1}` 比之後才看得到。
4. 結果是一次正常、通過檢查的提交被寫進跳過帳,違反條款 S6「那次與之後的正常提交不記」。
5. 計劃〈範圍〉第 3 點說「跟提交前檢查看同一份差異」,治理帳那篇的 WHY 說兩邊分類「必須和提交前同口徑」,這個輸入下兩句都不成立。
6. 觸發面窄:要把程式檔改名成非程式檔或排除路徑,例如 `.py` 改成 `.py.example`。
7. 修法方向:`diff-tree` 加 `-M`,我在副本上驗過,修改與一般提交兩種都變 0。使用者設 `diff.renames=false` 時兩邊又會不一致;改用跟提交前同一個 `git diff --name-only` 可一併對齊,這一點我沒實跑。
8. 現有測試 `t_skip_amend_compares_like_precommit` 沒有改名案例,需要補一條。

### F2 修改一筆合併提交、加程式並跳過,不會記
severity: minor
blocking: 否
引句:「if [[ -n "$_merge" && -z "$_reason" ]]; then exit 0; fi」
歸因:有證據的原有漏查
依據: repro: 做一筆沒衝突的合併後 `git add c.py && git commit --amend --no-edit --no-verify`。
```
修前: amend merge add code (pre-commit would block): 0 -> 0
修後: amend merge add code (pre-commit would block): 0 -> 0
(不加 --no-verify 再改一次:rc=1,提交前檢查會擋)
```
敘述:
1. 修改後的提交仍有兩個父提交,沒有記號時直接離開,不看這次修改加了什麼。
2. 提交前檢查明明會擋這次改動,跳過卻不記。
3. 技能手冊 08 與治理帳那篇只寫「合併收尾」記不到,事後修改合併提交不算收尾,讀者看不出這種也記不到。
4. 修法:`commit (amend)` 時不套用合併的早退,或在已知限制補一句。

## 三問

**① 原問題有沒有行為證據**

用兩版掛鉤各跑一次:

| 情況(帳的筆數) | 修前 | 修後 |
|---|---|---|
| 跳過只有程式的提交,再正常改訊息 | 1 → 2 | 1 → 1 |
| 同上,`--amend --no-edit`(同一秒與隔一秒) | 多記 | 不多記 |
| reflog 過期清光後改訊息 | 1 → 2 | 1 → 1 |
| 連結工作樹的子資料夾改訊息 | 1 → 2 | 1 → 1 |
| 修改上一筆(帶筆記)、只加程式並跳過 | 0 | 記 1 筆,只列新檔 |

- **原問題一**:修好了。另外把 `1784442fa` 版的提交後掛鉤放回副本跑 `t_skip_amend_compares_like_precommit`,紅 5 條,其中含「第一個提交」改訊息那條。
- **原問題二**:修好了。在副本刪掉「只認兩種原因」那行,跑 `t_skip_record_failure_is_said`,紅 4 條(半截、別的內容)。

**② 正常、錯誤與相鄰路徑**(修後版實跑)

- **結果符合預期**:
  - 互動式變基停在 `edit` 時修改加程式,記 1 筆;修前漏記。
  - 連續修改兩次,第二次只改訊息,不多記。
  - 修改時刪掉一個程式檔並跳過,只列被刪的那支。
  - `--allow-empty` 只改訊息不多記;`-C HEAD` 加程式並跳過有記。
  - `--fixup=amend:` 是一筆空的新提交,不記。
- **修改時把筆記拿掉**:修後不記,修前記。提交前檢查在這個輸入下也放行(只剩刪筆記、沒有程式),所以兩邊一致,不列發現。
- **「有帶筆記就提早離開」移到逐檔判斷之前**:原本兩個分支都是 `exit 0`,我讀碼判斷記與不記的結果沒有改變。
- **`/bin/bash` 3.2**:`_base` 一定非空;空陣列取切片 `"${a[@]:0:10}"` 在 `set -u` 下實測不報錯。
- **操作紀錄關掉**(`core.logAllRefUpdates=false` 且沒有舊紀錄):改訊息仍會多記。計劃〈做法〉已寫「分不出來就照原本的條件判,寧可多記」,不列發現。
- **沒實跑**:變基或挑揀衝突後再修改、`git symbolic-ref` 之類造成 `HEAD@{1}` 落後的情況。後者我試的兩次輸入沒有構成有效重現。

**③** 兩條新發現的修前、修後結果見各條。

## 文件

- 中文 README 指向技能手冊 08 的連結,目標檔存在。
- README 中英、ARCHITECTURE 改成「推送跳過不記、提交跳過多半會記」,跟掛鉤行為相符。
- 不符的地方是 F1、F2 提到的「同口徑」與「合併收尾」兩處說法。

## 固定席筆記

我依附加清單上的合約摘要與這次改到的檔判斷,沒有逐篇開全文。

- **測試假綠形態**:新測試有前置斷言,兩個原問題我也做了還原翻紅,沒有破壞那條合約。缺的是 F1 的改名案例。
- **reversibility-governance-ledger**:「同口徑」那條 WHY 在改名情況不成立(F1),已知限制漏了修改合併提交(F2)。
- **bound-tests-gate、pitfalls-code-loop、loop-convergence-recording**:這次修補沒動它們宣稱的 `code-loop` 判定,不影響。
- **lumos-cli-read**:沒動 `search` 的排除邏輯,不影響。
- **測試執行器、提交檢查併跑**:這次修補在測試側只加改跳過紀錄的案例,提交前掛鉤的放行出口沒有改行為,不影響。
- **code-loop 守衛 main-direct 盲區**:推送前掛鉤的判定沒有因這次修補改變,不影響。
- **其餘只列名的節點**(安裝器、卸載、授權與歸屬等):這次在那些檔看到的是註解改字,沒看到行為變更。

實驗資料夾已刪。測試紅時留下的兩個 `gctl-run-*` 暫存也刪了。我沒有改 repo 根的任何檔。
