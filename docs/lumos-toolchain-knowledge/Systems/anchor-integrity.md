---
type: system
status: done
created: 2026-07-02
updated: 2026-12-25
self_audit: sonnet/2026-08-21
about_code_stamp: batch-2026-08-23/2026-08-23/be1575ecbbcb
tags:
  - type/system
  - status/done
  - risk/守衛面
  - scope/guards-gates
verified_by:
  - "[[Verification/2026-07-02_anchor-integrity]]"
  - "[[Verification/2026-08-21_L4交叉審計30節點清帳]]"
  - "[[Verification/2026-09-03_派工鏡頭注入驗收]]"
  - "[[Verification/2026-09-04_Codex完全支援S1hook適配驗收]]"
  - "[[Verification/拆測試總檔_歷史合併重演與搬移比對_2026-12-24]]"
summary: |-
  WHY:派工鏡頭的掛鉤也列成錨點 [出處:2026-09-03 加入錨點清單] [因:它會改寫子代理收到的輸入,被人改了審查席拿到的材料就被動過手腳,跟測試執行檔與 git 掛鉤一樣是裁判]
  KEY:守「驗證器本身被悄悄改成一律通過」——測試綠/hook 放行的前提(批改程式沒被動過)從盲信變成可機械核對宣稱;外部實證=八大評測被 conftest 鉤子破
  KEY:刻意不守 scripts/lumos 本體(天天迭代→盲簽疲勞);分層=baseline 守驗證器、測試守被驗物
  KEY:loop 入口比 pre-push 嚴——missing baseline 視同失敗(無人看顧無人眼兜底);pre-push 維持 rc0+警示(漸進採用)
  KEY:[2026-07-28]調研 gap 候選(arXiv 2607.05743:「檢查時刻vs使用時刻」分離=agent 執行安全通病)——anchor verify 在 pre-push 本機驗、測試實跑在稍後雲端 CI,中間空窗無人看;候選解=CI 端跑測試前自算受護檔雜湊寫入該次執行紀錄、放行時比對「當時真正跑的是哪一版把關程式」;未排程(與既有天花板「真解留 future CI」同向,此為具體形狀)
  KEY:誠實天花板——同 repo 守衛悖論:決意繞過者可連守衛一起改;買到的是無痕篡改被封死(必留 baseline diff/缺 approve 事件/bypass 軌跡其一),非不可繞。baseline 自身無自我保護(手改 json 靠對帳抓,v1 人工);core.hooksPath 一行可指走整個 hooks 層(loop 入口 shell 直呼=第二條路,真解留 future CI)
  DEP:[[lumos-refcheck]](vault-free 同型)｜_append_governance_log(寫者宣稱已改:doctor --ci + anchor approve)
  TEST:t_anchor 14 checks(無 baseline 警示/approve 建檔+留痕/gov 顯示 note/改檔+缺檔 rc1/--json/重簽容缺/repo 解析 rc2)
  VERIFY:[[2026-07-02_anchor-integrity]]
  WHY:anchor approve 的錨點清單分兩種:工具鏈 repo(有 skills/lumos-project-notes/SKILL.md)用整份 ANCHOR_FILES,消費專案只留安裝表列的檔(跟 _VENDORED_ALL 取交集),工具鏈專用驗證器不再被提醒不存在;測試總檔在安裝表裡但全新專案不放,它不存在也不提醒,是核可指令另加的例外 [出處:[[Issues/消費專案的錨點清單含工具鏈專用檔]]] [因:消費專案第一次 approve 就被提醒 scripts/test_autonomous_loop.py 不存在,那支本來就不會裝進去,提醒變噪音] [不選:只拿掉提醒、清單照舊(消費專案若剛好有同名自家檔會被當錨點)] [test:t_anchor_consumer_skips_toolchain_only_files]
  WHY:lumos 自己的 repo 改成一支檔一份簽章(governance/anchors/),清單檔變成內容固定的指路檔;消費專案照舊單檔 [出處:[[Projects/拆測試總檔_計劃]] 範圍 4] [因:近一個月 116 次接主線,拆帳本後仍有 88 次衝突,51 次只撞簽章清單] [不選:一行一筆(相鄰兩行同時改仍會撞);git 自訂合併程式(網頁合併不跑)] [代價:多一批小檔] [test:t_tsplit_two_branches_merge_clean]
  WHY:刪掉或撤下的檔留一份指紋是空值的墓碑,不直接刪簽章 [出處:[[Projects/拆測試總檔_計劃]] 範圍 5] [因:不留的話,分檔連簽章一起刪、再多一個提交,驗簽就分不出是核可過還是不小心] [test:t_tsplit_retired_file_has_exit] [test:t_tsplit_tamper_each_blocked]
  WHY:線上檢查推主線時用 --base 帶推送前的舊頂端,讀不到就擋;核可也收同一個 --base [出處:[[Projects/拆測試總檔_計劃]] 設計審 r1、r2] [因:推主線時分岔點就是頂端自己,一次推多個提交時簽章在中間消失比不出來;核可不收的話擋下之後補不出墓碑] [test:t_tsplit_vanished_needs_base]
  WHY:lumos 自己的 repo 只要有測試分檔(或分檔資料夾裡有不認得的東西)就照一檔一份驗,不信清單檔自己宣告的版本 [出處:2026-12-24 代碼審 r1 正確性席] [因:清單檔改回單檔版、簽章資料夾刪掉時,分檔沒人簽而驗簽照過] [test:t_tsplit_parts_force_split]
  PITFALL:一檔一份模式漏接「掛鉤資料夾多了沒登記的檔」那道檢查,多一支自動執行的掛鉤驗簽照過 [出處:2026-12-24 代碼審 r1 三席] [根因:新模式另寫一條驗法,沒逐項對照單檔模式查了什麼] [觸發:替同一件事加第二種模式] [不適用:消費專案(沒換模式)] [test:t_tsplit_tamper_each_blocked]
  PITFALL:舊清單裡的檔名直接拿去組簽章檔路徑,絕對路徑或往上跳會寫到 repo 外面 [出處:2026-12-24 代碼審 r1 資安席] [根因:換模式時清單內容從「比對用的鍵」變成「寫檔的位置」] [觸發:換模式或補墓碑時讀到舊清單] [不適用:工作目錄裡列出來的簽章檔(列資料夾得到,不會往上跳)] [test:t_tsplit_old_list_bad_names]
  PITFALL:用全域的舊版 lumos 在換過的 repo 重簽,會把指路檔改寫成單檔清單 [出處:[[Projects/拆測試總檔_計劃]] 設計審 r1] [根因:舊版無條件覆寫清單] [觸發:repo 換成一檔一份而安裝版沒更新] [不適用:消費專案(沒換模式)] [修法:用 repo 裡那份 scripts/lumos 再核可一次] [test:t_tsplit_old_tool_told]
  PITFALL:推送掛鉤把 git 印在標準錯誤的警告當成「簽章有改動」,內容乾淨也擋下;查不出來時又接著記了一筆通過 [出處:2026-12-24 代碼審 r2 五席] [根因:為了印失敗原因把兩種輸出混在一起收,再拿有沒有字當判準] [觸發:用輸出是不是空的來判有沒有改動] [不適用:只看離開碼的檢查] [test:t_tsplit_prepush_unsaved_signature]
  PITFALL:有登記的掛鉤簽章壞掉或不見時,驗簽說它「沒登記」 [出處:2026-12-24 代碼審 r2 五席] [根因:拿「簽過的」當名單去比,該比的是「該簽的加上簽過的」] [觸發:接上只認單檔清單的舊檢查] [不適用:真的沒寫進名單的掛鉤] [test:t_tsplit_known_hook_message]
  REVISIT:2027-02-15 簽章資料夾整個算簿記檔、只看路徑,消費專案剛好有同名資料夾時裡面的程式改動不進分級;看有沒有真的發生,有就改成只認 .json(代碼審 r2 資安席,原有做法、附理由放行)
  WHY:簽章時專案本來就沒有測試總檔、也沒簽過它,就不提醒不存在;簽過之後不見照樣提醒 [出處:[[Projects/開新專案一次帶齊檢查_計劃]] 範圍 4] [因:全新安裝不再放那支檔,每次簽都唸會變噪音] [不選:從防竄改名單拿掉(已經有它的專案就沒人守)] [test:t_newproj_suite_not_shipped_fresh]
decisions:
  - content: 方案 A baseline hash+顯式 approve;否決 RHB 環境硬化(方案 B)與純 diff 標記送審(方案 C)
    id: d1
    context: 本機單人工作流沒有 agent 摸不到的執行面,硬寫隔離=自欺;marker 對 agent 零成本自貼、無內容 hash 底線
    why_chosen: 機械、確定性、零依賴;無痕篡改被封死到只剩「連守衛一起改」,人 review 有明確紅旗;B 留 future 真 CI(baseline 屆時直接複用)
    decided: 2026-07-02
    valid: true
  - content: 錨點集合 v1 固定列舉 5 檔,不含 scripts/lumos 本體
    id: d2
    context: lumos 是自主 loop 天天迭代對象,收進 baseline=每天 approve→盲簽疲勞,守衛立刻形同虛設
    why_chosen: 分層——baseline 守驗證器(runner+hooks),測試守被驗物(lumos 行為);改壞 lumos 由 test_lumos.py 抓,前提「runner 沒被動」正是 baseline 守的
    decided: 2026-07-02
    valid: true
about_code:
  - governance/autonomous-loop.sh
  - scripts/hooks/pre-push
  - scripts/lumos
related:
  - "[[Projects/派工鏡頭注入_計劃]]"
---
# anchor-integrity

`lumos anchor verify/approve`——**錨點完整性守衛**(vault-free):測試 runner 與把關 hooks 的 sha256 baseline + 顯式 approve 留痕。

## 一檔一份(2026-12-24)

lumos 自己的 repo 每支該簽的檔各有一份 `governance/anchors/<路徑>.json`;該簽的檔 = `ANCHOR_FILES` 裡存在的加全部測試分檔(列資料夾得到,不寫進清單)。規則與怎麼退回見 [[Projects/拆測試總檔_計劃]]〈範圍〉4、5 與〈回退〉;下面講單檔清單的段落,消費專案照舊適用。

## 動機
方法論最底層退路「CI 跑真測試、綠才算數」把測試結果當不可造假真值,但 runner/評分器本身可被悄悄改寫(外部實證:八大權威評測被 conftest 鉤子全破)。lumos 自主 loop 的 agent 摸得到整個 repo,同樣風險。

## 接線
- `scripts/hooks/pre-push`:環境檢查後、vault 閘門前(repo 層,無 vault 也跑);rc1 擋 push,訊息三選一(還原/approve/--no-verify 留痕)。2026-10-14 起「擋」的意思是收集:印完訊息、記下這一筆,後面的閘照跑,全套測試之前統一 exit 1、一次列出全部原因(非零一律記成擋下,128 以上照中斷停下;見 [[Systems/bound-tests-gate]]〈推送前一次列出全部擋下原因〉)。
- `governance/autonomous-loop.sh`:每輪 gap 派 orchestrator 前(污染可能發生在當天中途);errexit-safe;missing baseline 硬擋。
- 改錨點的合法路徑=`lumos anchor approve --note`(重算寫回 + 治理帳 `anchor-approve` 事件,note 進 `lumos gov` 顯示)。

## 相關
- 設計稿:`docs/design/2026-07-02-anchor-integrity.md`(design-loop 3 輪、R1 missed 作廢、R2+R3 收斂;qwen endorsed;辯方 4 次全駁倒假 major)。
- 實作計畫:`docs/superpowers/plans/2026-07-02-anchor-integrity.md`。

## 第六個錨點(2026-09-03,新類別)

`scripts/hooks/claude/dispatch-lens-hook.py` 是第一支被錨的 Claude Code hook。理由:它用 `updatedInput` 改寫子代理的派工詞,與提示注入技術同構、差別只在善意——[[Verification/2026-09-03_派工攔截點實測]] 定為硬約束。其餘四支 claude hook 只注入上下文、改不了輸入,維持不錨。★錨點只罩 repo 裡那份★,`lumos install` 複製到 `~/.claude/hooks/` 的副本在機制外(能改家目錄的人本來就能做任何事)。`ANCHOR_FILES`(加上測試分檔)與 `governance/anchors/` 裡有簽章的檔由 `t_anchor_files_match_baseline` 交叉互證;單檔清單時比的是清單的鍵。

## ★簽名檔本身沒提交,是這道守衛的天生破口(2026-09-06 實際被 CI 咬到)★

**發生什麼**:折完一輪代碼審要推,推送前的閘擋我「把關檔改過沒簽名」。我簽了名、也把改動提交了——但只提交了知識庫那個資料夾,而**簽名檔放在治理資料夾底下**,沒進去。推送過了,CI 紅。

**為什麼會這樣**:兩道閘看的東西不一樣。

- 推送前的那道拿**工作目錄現在的樣子**驗:你剛簽完名,檔案就在那裡,所以綠。
- CI 拿**已經推上去的內容**驗:簽名檔沒進版控,推上去的還是舊的,對不起來,所以紅。

**最坑的地方**:CI 的錯誤訊息會叫你「重新核可並留理由」——照做也沒用,因為問題根本不是沒簽名,是簽了沒提交。訊息把人指向錯的方向,而這種紅燈又特別像「守衛壞了」。

**怎麼修的**:推送前的閘多一道——簽名檔如果處在「改過但沒提交」的狀態就擋下,訊息直接講「沒提交」並給提交指令,不叫人再簽一次。守衛配的是**行為測試不是字串比對**:真的搭一個小 repo、真的把簽名檔弄髒、真的跑那支 hook;而且反向驗過——把這道擋拿掉,兩條斷言翻紅。

## ★清單從 6 個變 10 個,而且多一條「集合要相等」(2026-09-07)★

**發現什麼**:這道守衛原本只逐條比對「清單裡有的檔」。而版控裡 `scripts/hooks` 底下有 8 個檔,清單只列 4 個——**另外四支會自動執行的 hook,內容被改了、或偷偷多一支,守衛一句話都不說**。

四支補進清單(進場提醒、改檔前推合約、收工查圖譜、推送後回報 CI),並加一條:**清單裡的 hook 檔集合,必須等於實際存在的 hook 檔集合**。偷加一支會被點名。

**★這條買到什麼、沒買到什麼——要講清楚,不然會被當成防線★**

- **買到**:「無聲新增/刪除一支 hook」變成**必留一種痕跡**。
- **沒買到**:它不是防線。真正的攻擊者在你 checkout 的那一刻,那支碼**就已經跑過了**。防那一刀的是另一件事——hook 不執行你手邊資料夾裡的碼(見 [[Systems/hook信任邊界]])。

**做的時候踩到一個,值得記**:集合檢查第一版拿版控清單當真相來源,但逐檔比對那半看的是檔案系統。**兩個來源混用會互相打架**——「hook 檔存在但沒 git add」時會誤報成「登記過但檔案不在了」。改成都看檔案系統,而且這樣才對:**沒進版控的 hook 照樣會自動跑,它才是這條要盯的東西**。
