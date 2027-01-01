severity: major

上一輪那條重大在三個原布局(平常併回、整批併版、排除資料夾)已經收掉,第六輪收掉的漏擋沒有漏回來。但還有三種情況會誤擋,其中一種是這次修補新帶進來的。

實驗方法:臨時 C# 專案放在我自己的目錄,裸庫用本機 `fetch` 灌分支,沒有推送任何東西(席位守衛擋下含那類字眼的指令)。下文指令是 `python3.14 <修前或修後的 lumos> choice-ci --diff <舊值>..<頂端> --push-remote origin --pushed-ref <ref> --repo <複本>`。排除資料夾的案例改在行程內叫 `_choice_push_range(site="ci")` 後叫 `_choice_skip_dirs_at`。「修前」是 33d94f27e,「修後」是 82f9d80d5。

### F1 別條主線歷史上有一版設定寫壞,預設分支的排除資料夾整組失效,而且沒有任何提示
severity: major
blocking: 是
file: `scripts/lumos:110848`
引句:「if any(warns for _x, warns in got):」
依據: repro: 上述指令,`--pushed-ref refs/pull/1/merge`
```
布局:master 有一版 choice.skip_dirs 的 why 太短(寫壞),下一版修好並排除 app/src/dbg;
develop(預設)也排除 app/src/dbg;功能分支併回 master,改 app/src/dbg/C.cs
  修前 skip=['app/src/dbg']
  修後 skip=[];_choice_skip_dirs_at 回傳 ([], [])
  修後整支指令 rc=1「選擇點 1 行沒有有效處置」
對照(master 從沒寫壞過)
  修後 rc=0「略過(只在除錯版的資料夾)」
```
- **走到哪裡**:`theirs` 現在是共同祖先以來每一版動過設定檔的提交。其中任一版讀不懂,`_also_mains_keep` 就回空清單。
- **壞在哪**:早就修好的舊錯字會讓兩條主線現在都同意的排除設定失效,直到共同祖先往前移。警告被丟掉,使用者看不出原因。修前只讀那條主線現在的版本,不受影響。
- **連帶**:`source_sets` 走同一支函式。這一項只讀碼,沒有實跑。
- **歸因**:這次修補造成。

### F2 共同祖先有兩個時,擋不擋取決於提交時間,預設分支正式拿掉的宣告仍可能被擋
severity: major
blocking: 是
file: `scripts/lumos:118284`
引句:「base = _choice_ci_git(rr, "merge-base", x, ref)」
依據: repro: 上述指令,`--pushed-ref refs/pull/1/merge`
```
布局:develop 提交 D1 拿掉宣告;master 提交 M1 只改別的檔;
develop 併 M1;master 用 -s ours 併 D1(設定保持舊值);功能分支自 develop 併回 master,改一支 .cs
  共同祖先 2 個
  D1 日期較早、git 挑到 M1:修前 rc=1,修後 rc=0「沒有宣告」
  M1 日期較早、git 挑到 D1:修前 rc=1,修後 rc=1「宣告…被拿掉或換掉了,主線上還有」
```
- **走到哪裡**:`merge-base` 沒帶 `--all`,只拿到其中一個。挑到 D1 時,`ours` 是 D1 加上 D1 之後動過設定檔的提交,裡面沒有任何一版有宣告。master 沿用的舊宣告就被當成它自己加上的。
- **壞在哪**:跟〈看哪一段〉的「預設分支自己拿掉過的,別條主線還留著也不再擋」不符,計劃的已知限制沒有寫這種布局。觸發條件窄:兩條主線要互相併過對方的舊頂端。
- **歸因**:原有漏查(修前兩種日期都擋,這次只收掉一種)。

### F3 整批併版的專案,正式拿掉宣告並發版之後,master 上的推送和熱修仍一直被擋
severity: major
blocking: 是
file: `docs/lumos-toolchain-knowledge/Projects/選擇點雲端補查_計劃.md:368`
引句:「那些行原本就要有紀錄或放行,只是會多列」
依據: repro: 上述指令
```
布局:develop 拿掉宣告 → 整批併成一個提交進 master(master 已經沒有宣告)
  發版本身直接推 master                 修前 rc=1  修後 rc=1「宣告…被拿掉…主線上還有」
  之後 master 上改一支 .cs 直接推       修前 rc=1  修後 rc=1
  再下一次推                            修前 rc=1  修後 rc=1
  從 master 分出的熱修開合併請求        修前 rc=1  修後 rc=1
  再整批發版一次後直接推 master         修前 rc=1  修後 rc=1
  把 master 併回 develop 之後再推       修前 rc=0  修後 rc=0
```
- **走到哪裡**:`_choice_ci_trust`(`scripts/lumos:118269`)讓設定讀 master 舊值或熱修起點跟 develop 的共同祖先。整批併版下那一版很舊,還有宣告。
- **說明比實際好**:已知限制說熱修合併請求「只是會多列」,實際是整個擋下。這次還刪掉了第六輪的「下一次推就不會」,那句本來就不成立,刪掉後沒有任何地方講直接推 master 會一直擋。
- **下一步也走不通**:擋下訊息叫人把「拿掉宣告」單獨進主線,這件事早就做完了。實際解法是把 master 併回 develop,訊息和計劃都沒講。
- **歸因**:原有漏查。

### 上一輪五條

| 上一輪 | 案例 | 修前 → 修後 | 判定 |
|---|---|---|---|
| 併回發版分支被舊設定擋(重大) | 功能分支併回 master 開合併請求 | rc=1 → rc=0 | 已修復 |
| 同上 | 併回後直接推 develop | rc=1 → rc=0 | 已修復 |
| 同上,整批併版 | develop 整批進 master 後拿掉宣告,分支併回;直接推 develop | 兩例 rc=1 → rc=0 | 已修復 |
| 同上,排除資料夾 | develop 後加排除,分支併回 master | `[]` → `['app/src/dbg']` | 已修復(例外見 F1) |
| 發版合併請求跟目標分支比 | develop → master | 修前步驟(origin/HEAD=master)rc=1;修後 rc=0「頂端已在主線…不適用」 | 已撤回 |
| 開向 integ 時對照失效(資安) | integ 拿掉宣告,分支開向 integ | 修前步驟 rc=0;修後 rc=1 | 已修復 |
| git 讀不到沒考題 | `t_choice_ci_mains_unreadable` | 只讀碼 | 考題有逐處覆蓋;改壞會不會紅我未實跑 |
| 訊息仍寫「預設分支」 | 撤回後說法一致 | 只讀碼 | 已一致 |

### 第六輪收掉的漏擋
下列案例修前、修後都是 rc=1「主線上還有」:
- 宣告只在 master,修補分支開合併請求拿掉。
- 宣告只在 master,直接推 master 拿掉。
- 主線被強制推送,蓋掉加宣告的提交。
- master 併過「拿掉」之後又自己加回,推 master 時拿掉。

### 自造布局

| 布局 | 應該 | 理由 | 修前 / 修後 |
|---|---|---|---|
| 平常併回(見上表) | 不擋 | 預設分支自己拿掉的 | 擋 / 不擋 |
| 整批併版後分支併回(見上表) | 不擋 | 同上 | 擋 / 不擋 |
| 整批併版後推 master、熱修 | 不擋 | 兩條主線都沒有宣告了 | 擋 / 擋(F3) |
| 拿掉宣告挑到 master,直接推 master | 不擋 | 兩邊都拿掉 | 不擋 / 不擋 |
| 同上,develop 功能分支 | 不擋 | 同上 | 不擋 / 不擋 |
| 加宣告挑到 master,develop 之後拿掉 | 不擋 | develop 的新決定 | 不擋 / 不擋 |
| develop 還原掉加宣告,master 已併過 | 不擋 | 同上 | 不擋 / 不擋 |
| develop 拿掉又還原,分支再拿掉 | 擋 | 宣告還在 | 擋 / 擋 |
| master 還原掉「拿掉」,熱修又拿掉 | 擋 | master 自己加回的 | 擋 / 擋 |
| 互併兩次,master 設定跟著拿掉 | 不擋 | 兩邊都沒有 | 不擋 / 不擋(兩種日期) |
| 互併兩次,master 沿用舊值,分支不含 master | 不擋 | 同上 | 不擋 / 不擋(兩種日期) |
| 互併兩次,分支併回 master | 不擋 | develop 拿掉、master 沒改 | 擋 / 看日期(F2) |

### 本機行為
`_ALSO_MAINS` 是空的時候,`_choice_skip_dirs_at`、`_srcset_decl_from`、`_choice_told_before` 回傳的東西跟修前一樣,git 失敗警告的過濾只是搬了位置。這是讀碼判定,沒有實跑比對主線 4e8b5e58c。流程步驟的兩份文字改法一致。

### 固定席與證據包
- **`lumos-cli-lifecycle`(re-inject 合約)、`lumos-cli-read`(search 合約)、`guard-kill`(回傳碼與 JSON 合約)**:修補沒有碰這些函式,不影響。
- **`bound-tests-gate`**:沒改合約綁定或 `code-loop check`,不影響。
- **`pitfalls-code-loop`、`專案檢查總表`、`code-loop守衛main-direct盲區`**:流程範本只改 `DEFAULT_BRANCH` 的取值與註解,`new_project.py` 沒動,不影響。
- **`測試執行器`**:只在既有分檔加考題,不影響。
- **只列名的其餘節點**:沒有逐篇打開。修補集中在雲端補查的設定讀取,沒看到會改到它們宣稱的行為。
- **新增殘留**:沒有新增。diff 沒有新的殘留索引或問答列。
- **證據包**:0 筆。秘密掃描標為部分完成,有 1 支檔沒看到。

沒有跑任何測試。臨時目錄已刪,repo 沒有改動。

最高等級:major
