# r4 收貨紀錄

三席(正確性、資安,加一席上網對照規格與業界做法)都是 claude-sonnet-5-6(逐字稿核對過型號),報告從逐字稿原樣存檔。7 條發現併成 6 條,全部折入,沒有放行也沒有駁回。

| 編號 | 席與報告編號 | 重現 | 處置 |
|---|---|---|---|
| d1 | 世界 F1(major) | HIT:主線新增的檔跟分支的資料夾同名,解的時候刪掉那支檔,判定說看過、記得了通過。反方向與檔案撞捷徑也中 | 折:撞到的檔最後再跟合出來的那一版比 |
| d2 | 資安 F1(major) | HIT:`Makefile` 加一個空字元與解不開的字,新加的指令不在材料裡 | 折:舊版看得懂就照印新版;太大或是影片的,材料寫一行叫席打開看 |
| d3 | 正確性 F1(major)、世界 F2(minor),同一件 | HIT:檔案換成同名資料夾,裡面 3 MB 二進位整份倒進材料 | 折:不再點名,改成比兩棵只有這些檔的樹 |
| d4 | 正確性 F2(minor) | HIT:檔名太多就分批的那道檢查沒有測試 | 折:那道檢查跟著點名一起拿掉 |
| d5 | 世界 F3(minor,席沒有 Windows) | 指令長度 HIT:六百支檔時 5.3 萬字,超過 Windows 的 32,767;Windows 本身沒跑 | 折:同 d3,指令長度不再隨檔數變長 |
| d6 | 世界 F4(minor) | HIT:每 204 位元組一包的廣播影片整支印 | 折:多認一種包長 |

## 照根因分組與出處清單

- 把檔名放進 git 的指令(d3、d4、d5):第二輪用排除、第三輪改點名,兩種都是同一個寫法的兩面。這次整個拿掉。
- 拿撞到的檔名去別的版本找(d1):git 改過的名字哪一版都沒有。
- 新舊只印一邊(d2、d6)。

修補因果:d2、d3、d5 是第三輪修補弄壞的。d2 由資安席、d3 由正確性席在兩版上跑過同一輸入;d5 由編排者量,六百支檔時最長指令修前 733 字、修後 53,053 字。d1、d6 修補前就有。d4 是缺測試,不是行為回歸。

## 先查世界

PRIOR-ART:git 官方文件 `git merge-tree`:檔案撞資料夾是「not representable by conflict markers」的一種,而且「Do NOT assume that each path from Conflicted file info, and the logical conflicts in the Informational messages have a one-to-one mapping」(https://git-scm.com/docs/git-merge-tree )。採用:不靠名字對得上,對不上的跟合出來的那一版比。
PRIOR-ART:Gerrit 判「只是換基底」要三方合併成功而且結果的樹一樣,有衝突就當重做(https://raw.githubusercontent.com/GerritCodeReview/gerrit/master/java/com/google/gerrit/server/change/ChangeKindCacheImpl.java )。採用:撞到的一律列。
PRIOR-ART:git 官方詞彙表:路徑寫法「the pathspec up to the last slash represents a directory prefix」,literal 只關掉萬用字元(https://git-scm.com/docs/gitglossary );`update-index --index-info` 是「designed specifically for scripts」(https://git-scm.com/docs/git-update-index )。採用:用暫時的索引檔組樹,不點名。
PRIOR-ART:Windows 的 CreateProcessW 一行指令上限 32,767 字(https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessw )。
方向:要換 — 「點名」換成「比兩棵只有這些檔的樹」;整體方向(看過的內容綁指紋、之後有變就重看)不變。

機檢:test-gap 正確性-sonnet#F2
機檢:path-boundary 世界-sonnet#F1

## 修後

- 先寫紅測試再改程式,四支照預期紅;修後本功能全部測試綠。
- 改寫時自己另外抓到一個:使用者的 git 同時開兩個索引設定時,暫時的索引檔是空的,材料會少印。固定關掉那兩個設定,再加一道核對,組不齊就判不出。
- 前四輪的材料用新寫法重新產生,一字不差。六千支檔一起搬家 1.3 秒、認得出改名;30 MB 的程式檔 1.3 秒。
- 第三輪修完那一版的獨立考題 100 題:該擋的 68 題全擋,該放的 32 題全放。考題沒有涵蓋 d1 那種同名撞到,是這一輪才補進測試。
