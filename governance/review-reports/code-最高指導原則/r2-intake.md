# 第 2 輪收貨紀錄(複看第 1 輪的修補)

一席 claude-sonnet-5-6(從逐字稿核對)。引句全部錨到,報告存自逐字稿最後一則回覆,沒有改字。沒有動過 repo。單家族視角:沒有派別家模型。

## 重現

| 編號 | 席 | 結果 | 怎麼重現 |
|---|---|---|---|
| c16 | 單reviewer F1 | HIT | 讀主程式:規格閘推送前那一圈會跑選擇點(`_choice_push_round`),選擇點有逐行放行的指令;表上寫「沒有單次放行」 |
| c17 | 單reviewer F2 | HIT | 主程式列得出 16 個略過用的變數,其中 11 個關得掉某一道關卡;表上只寫了一部分 |
| c18 | 單reviewer F3 | HIT | 修前的掃描名單沒有 `mods` 底下的 `.ts`;修後的前置檢查點名要看得到其中一支 |
| c19 | 單reviewer F4 | HIT | 四支測試拿「原則篇在不在」當略過條件,原則篇被刪就全部略過 |
| c20 | 單reviewer F5 | HIT | 守則整段包進註解,修前回沒有問題 |
| c21 | 單reviewer F6 | HIT | 雲端設定有跑秘密掃描、證據大小、簽章核對三步;表上沒寫 |

歸因:c16 與 c19 是第 1 輪的修補造成的(那格與略過條件都是那次新寫的);其他四條修之前就有。

機檢:test-gap 單reviewer-sonnet#F3,F4,F5
機檢:stale-text 單reviewer-sonnet#F1,F2,F6

## 分組與修法

1. **對照表寫錯**(c16、c17、c21;第 1 輪也有這一組,而且這輪有重大):不再逐格補,換形狀。「單次略過」「雲端再查」改成獨立兩欄,測試直接拿主程式裡的略過變數與雲端設定裡跑的指令來比;多一個變數或多一步雲端檢查沒登記也會紅。規格閘那格另外照程式改。剩下的「證據」「誰能放行」兩欄機器比不了,表的說明照實寫。
2. **測試漏抓**(c18、c19、c20;第 1 輪也有這一組,而且這輪有重大):找抄本不再列副檔名,凡是內容不是二進位的都看;略過條件改看技能資料夾在不在;比對前先拿掉註解與圍欄。

全部折入,沒有放行。

第 1 輪的修正關卡結果與同類關係:兩輪都有「測試漏抓」與「對照表寫錯」。第 1 輪的補法是照點名的壞例逐個加;這輪找到的是同一種成因(名單與手抄會漏),所以改成從來源直接算。

## 逐行改壞

連兩輪都有「改壞了測試照綠」的重大問題,照流程對這次新寫的六支判斷函式逐行改壞(比較對調、且或對調、拿掉一個條件、常數加減一、字串清空、刪一行、正則拿掉一段)。結果見 `r2-mutation.txt`。

## 先查世界

- 組 1 PRIOR-ART: 說明文件的檢查要有明確的來源與失敗條件,而且要去讀真正的來源、不要讀另一份手抄的複本;採用。整張表都自動產生的做法不採用:「證據」「誰能放行」是要人寫的話,程式裡沒有。https://www.gitbook.com/blog/keep-technical-documentation-accurate https://dev.to/dobybaxter127/testing-against-state-drift-guarding-a-config-tool-whose-source-of-truth-lives-somewhere-else-kgf
  方向:對 — 表留著,能從程式算的欄位改由檢查去比。https://www.gitbook.com/blog/keep-technical-documentation-accurate https://docs.superoffice.com/contribute/automated-tests.md
- 組 2 PRIOR-ART: git 判二進位看的是內容前段有沒有 NUL,不看副檔名;採用。它的測試也用含 NUL 的檔驗「不比對」。https://googlers.googlesource.com/jrn/git/+/b8d0f5a00313bc5fb173f77c9a91a94f94a5aa1b%5E%21 https://opensource.apple.com/source/Git/Git-128/src/git/t/t7815-grep-binary.sh.auto.html
  方向:對 — 用測試找抄本沒問題,錯在名單;換成看內容。https://googlers.googlesource.com/jrn/git/+/b8d0f5a00313bc5fb173f77c9a91a94f94a5aa1b%5E%21 https://unpkg.com/jscpd@4.2.0/README.md
