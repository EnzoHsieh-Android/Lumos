# code-取git路徑只去一個換行 r1 收貨紀錄

範圍:2263c81cf3dd06ac7193bdebff9a31fd11610c0a..c551ee014f350442b2272846c15fc055d350e6f7(凍結 r1-snapshot.patch,sha256 efc914bccb46a75443beae4b54e7a644c55e2e2b2c804e140c3bec3c345461b1,894 行)。tier standard:正確性-sonnet(載體)+ 架構對齊-sonnet;架構對齊席 A1 單席自標 ⚠ 判不準,照路由制加派同門辯方-opus。外家席未派,結論為單家族視角。

派審前編排者自我變異(臨時 clone,23 處改壞):四支掛鉤、impact-hook、逐字複本、scripts/lumos 四處改回 strip 類,守衛拿掉 splitlines/split/BoolOp/decode/fsdecode/walk、改綁判法、模組層、元組配對、掃檔清單,共 20 處翻紅;存活 3 處(綁定先後順序、不進巢狀函式、for 改綁)補了三個放行案例後全數翻紅,併進功能提交 c551ee014 再凍結本輪材料。

派工鏡頭:dispatch-lens 快取在本機一直沒命中(背景計算沒落地,兩次各約 70 秒、輪詢 25 次以上 still_warming),改由編排者手跑 `lumos dispatch-lens <範圍> --no-cache` 把固定席全文貼進兩席派工詞;「這次新增的殘留」段算不出來,正確性席自己翻 diff 答了(只有治理帳 3 行 anchor/delguard 紀錄,無殘留決策)。

收貨檢查:三份報告(含辯方)由逐字稿原樣存;report-normalize 兩席都已正規化;quote-check 正確性席 3/3、架構對齊席 2/2 錨定;refcheck 全部 ok;seat-check 只觀測(各有兩個派工材料沒提到)。席位未動 repo:收貨時 git reflog -5 只有編排者自己的 amend、git status 只有卷證目錄與治理帳。

## 重現表

| id | 席 | 原報 | 重現 | 處置 |
|---|---|---|---|---|
| 正1 | 正確性-sonnet | minor(F1) | HIT:目錄名 cr 加 CR,entry 掛鉤 _repo_root 得到不存在路徑(r1-repro.txt) | 放行,另開 Issues/取git路徑文字模式吃掉CR |
| 正2 | 正確性-sonnet | minor(F2) | HIT:席位逐一試跑假想寫法守衛不點;對真檔 0 筆 | 放行 |
| 正3 | 正確性-sonnet | minor(F3) | HIT:守衛對 probe.stderr.strip() 回報命中(r1-repro.txt) | 折入 |
| 架1 | 架構對齊-sonnet | major(A1,⚠) | HIT:五處各手寫 removesuffix 屬實;辯方 evidence 降 minor | 折入(原報 major 一律折;採辯方最小修法) |
| 架2 | 架構對齊-sonnet | minor(A2) | HIT:refcheck bypass-ask-hook.py:643、:662 ok;lumos-cli-lifecycle 的 WHY 行寫「一律」沒提這處例外 | 折入 |

重現不到(refuted):無。

## 辯方(架1)

辯方-opus 裁決 evidence:_hookshared.py 只是收工點名與收工寫法檢查兩支的共用模組,開場提醒、CI 提醒、改檔前推播、事件寫入器都不匯入它,搬過去要多四條匯入失敗路徑;hook信任邊界那條規則寫的是「可以」走共用模組不是「應該」;removesuffix 是標準庫方法、不是自創工具函式,改完後掛鉤與主程式複本對 git 路徑輸出只剩一種寫法;五處周邊寫法不同是各函式原本的回傳形狀(收工點名鉤子註解已記放行)。辯方指出的真缺口:impact-hook 的 _common 沒有行為測試,建議補案例、不必搬模組。處置閘規定同輪有 major 席時原報 major 一律折,所以照辯方最小修法折入。

## 先查世界

- 組 G1(架1、架2:取路徑去尾寫法與它的測試/文件覆蓋):PRIOR-ART:查「git rev-parse --show-toplevel trailing newline strip output safely」。git 文件與郵件串指出 shell 的命令替換會吃掉所有結尾換行,Stack Overflow 的 Emacs 答案建議只錨在字串結尾去一個換行、不用 trim,因為目錄名可以以空白結尾(https://adamj.eu/tech/2023/08/21/git-output-root-directory/ ,https://lore.kernel.org/all/4F83C589.20609@gmail.com/t/ )。採用:維持只去一個換行;共用位置不另搬(辯方反證),改補行為測試把「兩個名字只差結尾換行的 repo 被當成同一個」釘住。
- 組 G2(正3:結構守衛誤報):PRIOR-ART:查靜態分析對「錯誤訊息整形」的處理;沒有現成工具規則專管 git 路徑輸出。做法照守衛自己的定義收窄:路徑只從 stdout 或直接回傳值來,.stderr 鏈一律不算。排除:用字面判 stderr 變數名(名字可變)——改看 ast 屬性鏈。
- 組 G3(正1:CR 被文字模式改掉,放行):PRIOR-ART:查「python subprocess text=True universal newlines translates \r」。Python subprocess 文件:text/universal_newlines 打開文字模式,行尾 \n、\r、\r\n 都被看成 \n(https://docs.python.org/3.10/library/subprocess.html ,https://cs400-web.cs.wisc.edu/nchou/s/python-3.5.2/amd64_rhel6/lib/python3.5/subprocess.py )。根因在解碼層、修法是改位元組讀取,要動 scripts/lumos 與掛鉤所有取 git 呼叫,超出本議題「去尾寫法」範圍,另開 Issue 帶 REVISIT。

## 出處清單

- G1/架1:impact-hook.py `_sibling_worktree_root` 內 `_common`(唯一沒有行為測試的掛鉤取路徑點;其他四支由 t_hooks_git_root_keeps_dir_name_trailing_newline 真跑)。筆記:Systems/改檔前推播 的 PITFALL 行 [test:] 改指新測試。
- G1/架2:Systems/lumos-cli-lifecycle 的 WHY 行「一律…統一走 _git_line」→ 寫明掛鉤各自 removesuffix、唯一例外 bypass-ask-hook 的 _git_out。_git_line docstring 只講 scripts/lumos 範圍,不用改。Issues/取git路徑去尾寫法剩餘不一致〈進度〉原本已寫明 _git_out 例外。
- G2/正3:守衛 `_gp_peel_step`(屬性鏈往源頭剝的唯一入口;直接接呼叫與綁名字兩條路都經它)。同族:.returncode 不會接 strip,不處理。

## 行為案例(repair / preserve)

- repair:t_impact_hook_sibling_worktree_common_dir_keeps_trailing_newline(impact-hook 改回 strip 或 rstrip 都紅);t_git_path_strip_guard_cases 新增兩個 stderr 放行案例(拿掉 stderr 那條會紅)。
- preserve:t_git_path_strip_guard_cases 原有 10 紅 8 綠、t_hooks_git_root_keeps_dir_name_trailing_newline、t_git_toplevel_keeps_dir_name_trailing_newline、t_lwt_r3_nofilter_verbatim 修後皆綠。

## 放行理由(原報 minor,同輪有 major,逐條指回原條)

- 正1:目錄名含 CR 是解碼層(文字模式萬用換行)的另一個根因,修法要改全部取 git 子程序為位元組讀取,超出本議題去尾寫法範圍;另開 Issues/取git路徑文字模式吃掉CR 帶 REVISIT:2027-03-31。
- 正2:列出的寫法在 scripts/lumos 與掛鉤檔一處都沒有(席位對真檔跑 0 筆、11 個取用點改回 strip 都點得到);守衛 docstring 已寫明不認包裝函式內部,假想寫法不先補。

## 歸因

首輪,無上一輪修補,不填 regression-set。
