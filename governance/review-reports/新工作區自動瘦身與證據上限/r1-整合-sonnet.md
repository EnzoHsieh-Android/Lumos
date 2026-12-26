severity: major

## F1 瘦的工作區切到舊程式時,有三條路不會還原成完整的

severity: major

blocking: 是,舊程式不認得「沒取出」,照 spec 自己的說法會安靜給錯答案。

引句:「從別的工作區再開一個時,git 會把稀疏設定與記號一起抄過去:抄來的是 `slim` 就重算」

在臨時 repo(git 2.54)實跑:
- **從瘦的工作區 `git worktree add` 一個舊提交**:新工作區裡 `governance/` 整個不在,該提交的設定是 `{}`。範圍 2 寫新工作區只看切出來那個提交有沒有 `review_evidence`,沒有就結束,所以抄來的稀疏狀態留著。這和上面引的「抄來是 slim 就重算」矛盾。
- **瘦的工作區跑 `git reset --hard <舊提交>`**:仍是瘦的,`core.sparseCheckout=true`。
- **`git rebase`**:spec 說 git 不會再叫這兩支掛鉤,實測會叫 `post-checkout`(flag=1,此時 `rebase-merge` 存在),照 spec 會略過。變基到沒開關的舊底,或停在舊提交上解衝突時,舊版 lumos 就在瘦的工作樹裡跑。

建議:
- 新工作區的前置判斷改成「開關字樣、稀疏已開、有記號」任一成立就進主程式。
- reset 與 rebase 這兩條 git 掛鉤補不到,要另有守門,例如推送與提交掛鉤發現「瘦,但 HEAD 沒開開關」就擋下並還原。
- 驗收條款 S5 要加這三個案例。

## F2 掛鉤路徑是相對路徑的專案,切到舊分支根本沒有掛鉤可跑

severity: major

blocking: 是,範圍 3 的保護在工具自己安裝的預設配置下不成立。

引句:「掛鉤執行的是掛鉤旁邊那一份主程式,不是剛切出來的那一份。」

- lumos 裝進專案時設的就是相對路徑:`scripts/lumos:47815`,`git config core.hooksPath scripts/hooks`。
- 相對路徑下,掛鉤與它旁邊的主程式都是剛切出來的那一份,上面這句不成立。
- 實跑:瘦的工作樹切到沒有 `post-checkout` 的分支,沒有任何掛鉤執行,`governance/review-reports/old1` 仍不在磁碟。
- 結果:消費專案開了開關後,切到導入前的分支,舊版 lumos 面對缺檔的工作樹。

建議:
- 掛鉤路徑不是指向樹外的絕對路徑時,不自動瘦,`slim` 指令也擋下並說明;
- 或改由 `.git` 底下的固定副本執行。
- 「資安」那條「這份沒有改變它」也要改寫:工具現在會在切分支時主動執行樹內程式。

## F3 照回退步驟拿掉 worktreeConfig,還瘦著的工作區會安靜關掉補取

severity: major

blocking: 是,照字面做會讓證據安靜消失。

引句:「整個 repo:把開關拿掉;每個瘦的工作區跑一次 `lumos evidence full`;再 `git config --unset extensions.worktreeConfig`。」

實跑:在瘦的工作樹上 unset 之後:
- `git config core.sparseCheckout` 回 rc=1;
- 檔案仍不在磁碟,`ls-files -t` 仍是 `S`,`git status` 是乾淨的。

`scripts/evidence_sparse.py` 的 `Tree.sparse` 需要這個設定為真。假了就 `hidden()` 回空集合,不補也不擋。

漏掉一棵很容易:
- 「把開關拿掉」只改到那一條分支。其他分支的 HEAD 仍開著,掛鉤還在,新開的工作區又會瘦。
- 範圍 4 的使用者自有稀疏(含 Orca 的)也靠這個擴充,unset 會一起弄壞。
- 安裝版 `lumos` 或舊分支沒有 `evidence` 子指令。

建議:
- 回退第一步是停用掛鉤。
- 用 `git worktree list` 逐棵確認沒有任何稀疏取出與 `S` 檔之後才 unset;只要還有任一棵就不要 unset。最好做成會自己檢查的指令。
- `Tree.sparse` 遇到「規則檔在、索引有 S 且檔不在」時應擋下。

## F4 主目錄更新前,手動瘦身的指令不存在,提交防漏也沒接上

severity: major

blocking: 是,照 spec 指示操作會撞牆,而且有漏交報告的路。

引句:「在那之前要在工作區裡自己跑 `lumos evidence slim`。」

- `lumos` 是指向主目錄的軟連結(`~/.local/bin/lumos -> /Users/enzo/harness/lumos-toolchain/scripts/lumos`)。主目錄不動,就沒有 `evidence` 這個子指令。
- 共用掛鉤也在主目錄,所以範圍 7 的提交前檢查與第 13 道閘在本機都不存在。
- 實跑:瘦的工作樹在取出範圍外放一份新報告,`git add -A` 回 rc=1 只印提示,其他檔照樣進索引,接著 `git commit` 成功,報告不在提交裡。
- `evidence_sparse` 只保護 lumos 自己寫的路徑,手寫或子代理寫的報告不受保護。

建議:
- 改寫成 `python3.14 scripts/lumos evidence slim`,並要求該分支已併入新主線。
- 主目錄更新前不建議手動瘦;或 `slim` 偵測到生效中的 `pre-commit` 沒有這道檢查就擋下。
- 「生效時間」一段要列出大小閘與提交檢查也不生效。

## F5 安裝新掛鉤會蓋掉消費專案既有的 post-checkout 與 post-merge

severity: major

blocking: 是,使用者原有行為被換掉,而且開關沒開也一樣。

引句:「新掛鉤 `scripts/hooks/post-checkout`(新增)與 `scripts/hooks/post-merge`(新增):後者只是轉叫前者。」

- `_vendor_toolchain` 對清單上內容不同的檔直接 `shutil.copy2` 覆蓋,只印「換新 N 支工具檔」。
- 解除安裝時按來源同名逐檔刪除(`scripts/lumos` 約 45385 行起)。
- `hooksPath=scripts/hooks` 的專案,git-lfs 的 `post-checkout` 與 `post-merge` 就裝在這裡,團隊自訂的掛鉤也常放這裡。
- 例:跑 `lumos update` 後 LFS 檔切分支不再取回。

建議:目的檔已存在且不是 lumos 的版本時不覆蓋,改為擋下或串接。解除安裝只刪指紋相符的檔。

## F6 新檔要登記的清單 spec 幾乎沒列

severity: minor

blocking: 否,多數有既有測試會翻紅,屬文件完整度。

引句:「閘名登記進既有的幾張表」

實作前應列明:
- `_VENDORED_TOOLKIT`(`test_009` 釘整個 tuple)與 `_VENDORED_TREE_FILES`。
- `pre-commit` 與 `post-commit` 兩份豁免白名單。
- `ANCHOR_FILES`:兩支掛鉤有 `test_021` 逼著登記;`scripts/evidence_slim.py` 沒有任何測試逼,最容易漏,而它會被自動執行。
- 模組指紋常數,比照 `_EVIDENCE_DIGEST`。
- `EVIDENCE_NEEDS`/`EVIDENCE_FREE`、`EVIDENCE_PUSH_HOOK`、指令的說明表。
- `_PUSH_GATES`、`_PP_REF_GATES`,以及 `test_055` 寫死的「12 道」。
- `_HOOK_API_PIN`。

另外兩點要寫明:
- 介面版本加一後,主目錄一更新,其他工作區(現有十幾棵)併主線前推送會全部被擋。
- `pre-commit` 的新檢查必須放在幾個提早 `exit 0` 之前,只提交報告的提交不會走到後段。

## F7 主程式自己開的臨時工作樹也會被瘦

severity: minor

blocking: 否,目前沒找到會因此安靜變鬆的讀者。

引句:「新開的工作區(前一個提交全是 0,而且是 `git worktree add` 開出來的)套用瘦身並寫記號。」

- `_isolated_worktree`(`scripts/lumos:35957`)用普通的 `git worktree add --detach`,供破壞測試、修正關卡、新增告警使用,掛鉤會照樣觸發。
- 每棵多 2 到 3 秒;從完整主目錄開時仍先寫 2 GB。
- 消費專案的測試若直接讀舊證據,基準線會紅。
- 從瘦工作區開時,即使 `hooksPath=/dev/null` 也會繼承稀疏狀態。

建議:工具自己開的樹用環境變數或 `-c core.hooksPath=/dev/null` 表明不瘦,並寫進 spec。

## F8 推標籤的路徑不在大小閘裡

severity: minor

blocking: 否,只影響版本庫大小,spec 自承只防不小心。

引句:「雲端在合併請求與推主線兩種事件都跑」

`pre-push` 的非分支路徑只跑安全證據一道,雲端的標籤事件只跑 `security_tag`。帶 6 MB 新證據的提交打標籤推出去,兩邊都不查。

建議:標籤路徑一併跑大小閘,或在「不做」寫明。另外「比主線大」要指定:主線候選有多個時取哪一個。

## F9 post-checkout 在取單一檔時也會觸發

severity: minor

blocking: 否,後果是多花時間或把剛取回的檔又收掉,要用時會再補。

引句:「記號是 `slim` 的工作區,切分支與併主線之後重算名單。」

實跑:`git checkout -- c` 也呼叫掛鉤,第三個參數是 0。spec 沒寫要看這個參數。`evidence_sparse` 的訊息和 `guard kill`(`scripts/lumos:38979`)都會用這種指令。建議明寫 flag=0 直接結束。

## 逐節結果

- 白話、需求原話、重述、為什麼、名詞、協調者裁示:已讀,無 finding。
- 範圍 1、8 的上限數值,範圍 9、不做、依據來源:已讀,無另外的 finding。
- 驗收條款與預期值表:缺 F1、F2、F3、F5 的案例。
- 交叉引用(前一份計劃、git-hooks 那篇 Issue):都存在。
- 現有 17 棵工作樹相對 `Lumos/main` 沒有新增證據,大小閘目前不會卡住任何一棵。

## 風險類

- **併發**:spec 已承認收回與讀取的競爭,同一把鎖的設計我沒找到另外的問題。
- **效能**:見 F7;949 個迴圈的規則量我沒有重量。
- **資源**:臨時工作樹仍會先寫滿再收(F7)。
- **回退**:見 F3。
- **資安**:見 F2 末段。
- **相容**:見 F5、F6。
- **個資、金流、對外寄送**:無,只動本機工作樹與 git 設定。

## 固定席筆記

- **`Systems/審查證據補取`**:「補不到就整支擋下」會被 F3 破壞,F1、F2 讓沒有補取能力的舊程式面對瘦工作樹。它寫的退回方式(每棵 `sparse-checkout disable`)與本 spec 的回退(另外 unset 擴充)不同,後者更危險。新增子指令要登記那條見 F6。
- **`Systems/loop-convergence-recording`**:不影響。大小閘只建議用 `loop evidence-xz`,沒改它的帳格式、收件範圍與解壓上限。

實驗用的臨時資料夾(我這一層)已刪除,repo 沒有改動。

總結:最嚴重等級 major,blocking 共 5 條(F1 到 F5)。
