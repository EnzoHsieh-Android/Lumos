severity: minor

整合與知識同步席。下面 5 條都是筆記或提示句跟程式對不上,不影響防護行為。在我看的範圍內,沒找到會讓人照著做錯事的 major。

### 1. 審查收斂規則計劃仍說 GIT_EXTERNAL_DIFF 那行管的是 lumos 起的子行程

severity: minor

blocking: 否

引句:「(lumos 自己產生差異的 `git diff` 都已帶 `--no-ext-diff`,`GIT_EXTERNAL_DIFF` 那行實際管的是 lumos 起的子行程)」

依據: file: `docs/lumos-toolchain-knowledge/Projects/審查收斂規則_計劃.md:118`

這一版改寫了同一行的代價格,寫「使用者的測試與掛鉤還原成他自己的環境」,但前半句的括號原樣留著。現在使用者的子行程會拿回自己的 `GIT_EXTERNAL_DIFF`(`_git_user_env`),會叫起掛鉤的 git 也一樣(`_git_hook_env`),所以括號說的剛好相反,同一行自己打架。下一個人照這句,會以為使用者的測試仍受這行保護,或以為還原那段是錯的。

同一行的「lumos 自己叫的 git 都繼承」也說得太滿:`git fetch`、`worktree add`、`checkout`、`pull`、`clone` 走 `_git_hook_env`,只留「不看替身、不看嫁接歷史」兩項。

歸因:有證據的原有漏查。`git grep -c "那行實際管的是 lumos 起的子行程" <版本> -- docs/lumos-toolchain-knowledge` 在 ce132715d、5458bd4d7、6ee44bb14 都是 1。這句在基底版是對的,5458 改了行為卻沒改它,修補版仍在。

### 2. hook信任邊界仍寫不信任目錄的 -c 參數只有固定三項,修補後是八項

severity: minor

blocking: 否

引句:「只用一份 `-c` 參數**(`_git_untrusted_c`),只有固定三項(對齊上面那份具名清單再多關掛鉤目錄)。」

依據: file: `docs/lumos-toolchain-knowledge/Systems/hook信任邊界.md:119`

- `_GIT_UNTRUSTED_FIXED` 現在有 8 項,加了 `log.showSignature` 與四個 `gpg.*`。
- 上一行(第 118 行)的「具名清單關掉兩個已知的獨立設定項」也過期了,`_GIT_UNSAFE_CONFIG` 現在是 7 項。
- 同篇摘要的 WHY 行寫「`_git_untrusted_c` 只留固定三項」。
- `Projects/Android寫法回合結束檢查與改檔前推列_計劃.md:288` 的「現況:…只給固定三項」同樣過期。

同一篇本次新增了摘要與邊界條目,這幾句沒跟著改。

歸因:有證據的修復回歸(修補漏同步)。`git show <版本>:scripts/lumos` 取 `_GIT_UNTRUSTED_FIXED`:ce132715d 與 5458bd4d7 是 3 項,6ee44bb14 是 8 項;筆記句三版相同。

### 3. 派工鏡頭計劃說入口後來多設兩個變數,實際是三個,指過去的那篇也沒列

severity: minor

blocking: 否

引句:「後來入口多設了兩個變數、會跑使用者程式的子行程改成拿回原本的環境,現況看同一篇。」

依據: file: `docs/lumos-toolchain-knowledge/Projects/派工鏡頭可指定目標repo_計劃.md:250`

`_git_entry_env` 比原本四個多動三個:`GIT_OPTIONAL_LOCKS`、`GIT_PAGER`、`GIT_CONFIG_PARAMETERS`。最後一個帶 9 項 git 設定,是這次防護的主體。

「現況看同一篇」指向 `Systems/lumos-cli-lifecycle`。那篇的兩條 WHY 仍只列原本四個變數,只有 d8 的背景提一句「三類設定」。完整內容其實寫在 `Systems/hook信任邊界` 的摘要,接手的人照指路找不到。

歸因:有證據的原有漏查。`git grep -c "入口多設了兩個變數"` 在 ce132715d 無,5458bd4d7 與 6ee44bb14 各 1。

### 4. 回合結束寫法檢查新增的 WHY 行只講「多設兩項」,跟鉤子實際多設的不符

severity: minor

blocking: 否

引句:「收工檢查用的共用 git 防護環境多設兩項:看狀態與看差異都不順手改寫索引」

依據: file: `docs/lumos-toolchain-knowledge/Systems/回合結束寫法檢查.md:36`

`_harden_git_env` 這次新增的有:
- 簽章相關 5 項(修補加的)
- `diff.autoRefreshIndex`
- `diff.submodule=short`
- `GIT_OPTIONAL_LOCKS`
- `GIT_PAGER`

程式註解說的「多的兩項」是改寫索引與子模組簡短寫法,跟筆記寫的兩項也不是同一組。照筆記看,會不知道鉤子也關了簽章程式。

歸因:有證據的修復回歸(修補漏同步)。`git grep -c '"gpg.ssh.program"' <版本> -- scripts/hooks/claude/_hookshared.py` 只有 6ee44bb14 有;筆記句在 5458bd4d7 就在。子模組那項漏寫是 5458 起的。

### 5. 體檢新增那行的「擋住的那些」沒有前文,不熟 git 的人看不懂

severity: minor

blocking: 否

引句:「體檢輸出的結尾也寫了這一句;來路不明的資料夾先別直接在裡面跑 lumos。」

依據: file: `scripts/lumos:5713`

印出的那句是:先說還沒防兩類,接著「擋住的那些也不含 guard kill 這類…指令」。這行之前沒有任何一句講過「擋住了什麼」,體檢本身也沒擋任何東西,讀者不知道「那些」指誰。

建議改成先講結果,例如:「Lumos 只擋掉一部分:別人整包給的資料夾,先別在裡面跑。guard kill 這類會跑專案自己測試的指令完全不擋,只對信任的專案用。」

歸因:有證據的修復回歸。`git show <版本>:scripts/lumos | grep "還沒防它 git 設定"` 只有 6ee44bb14 有這個句子。

### 固定席與 pitfalls 清單

- 固定席:派工詞說鏡頭計算超時,沒有附節點,無可逐條判定。
- pitfalls 風險型樣(`scripts/lumos` 98838 附近開檔):`_git_diff_env` 用 `with open(..., "x")` 開 `index.lock`,檔案會關,不成立。其餘風格提醒沒有逐條看。

### 三問

**① 原問題的修復有什麼行為證據?**
- `-k t_git_entry_env_exceptions_are_fixed`:27 passed、0 failed。它涵蓋例外名單、各指令 `--help` 的提醒句、兩份指令參考都列出每一支。
- `-k t_git_entry_env_hooks_same_items`:2 passed、0 failed。
- `-k t_git_entry_env_doctor_says_whats_left` 在機器測試佇列裡超過 100 秒沒輪到,沒有結果。
- 防護本身擋不擋得住,本席沒有實測,回答未判定。

**② 修補處的正常、錯誤與相鄰呼叫路徑還成立嗎?**
未判定,本席只做文字對程式的核對。靜態看到的部分:
- `docs/指令參考.md` 與 `docs/command-reference.md` 新增段落的指令清單一致,意思一致,也跟 `RUNS_PROJECT` 對得上。
- 筆記引用的測試名都存在。比對時抓到的幾個缺名只是字串片段。
- `派工鏡頭`、`規格閘` 的兩條測試前置 PITFALL 已照新行為改寫。
- 新增的公開筆記與指令參考裡,沒看到攻擊用的具體佈置。

**③ 新發現的同一案例在修前(5458bd4d7)、修後(6ee44bb14)各是什麼?**
- 第 1、3 條:兩版都有。
- 第 2 條:修前筆記與程式相符,修後不符。
- 第 4 條:修前只漏子模組那項,修後再漏簽章那組。
- 第 5 條:修前沒有這句,修後有。

臨時程式副本 `/tmp/lumos-seat-work/code-git入口環境/整合-sonnet/r` 已刪。被審的工作樹我只讀過、複製過,沒改任何檔。
