# r2 收貨紀錄

preflight-4: ran

(首輪已跑前掃;這一輪只重跑機械檢查:引用、模糊措辭、規格閘格式。)

## 收貨(6 席,48 條,blocking 26)

代號同 r1:cor=正確性、edge=邊界、int=整合、res=資源、rb=回滾、arch=架構對齊。

- 引句全數錨定;路徑檢查沒有不存在的檔;席位沒有改動 repo;六席模型都核對是 claude-sonnet-5-6。
- 重現方式照實分:長期分支重看舊行由回滾席實跑;條款狀態由資源席直接呼叫函式實跑;新標籤從空樹算、慢檔拿不到完整時限、殺掉的紀錄只比條款文字,這三樣編排者讀程式確認。其餘讀計劃原文核對,沒有另外跑。
- 沒有剔除,沒有附理由放行。

| 組 | 發現 | 核對 | 折到計劃哪裡 |
|---|---|---|---|
| 從分岔點算起 | cor-F2 cor-F3 edge-F1 edge-F4 int-F3 int-F4 res-F1 rb-F1 rb-F2 | 採信 | 撤掉,改回現有算法;〈從哪裡算起〉、S23 S24 |
| 新標籤 | edge-F3 int-F1 | 採信 | 〈從哪裡算起〉、S23 |
| 範圍悄悄縮小 | edge-F5 rb-F6 | 採信 | 〈從哪裡算起〉、S23 |
| 慢檔放行 | cor-F4 edge-F2 int-F2 res-F2 | 採信 | 〈沒查成就擋〉單檔時限、S10 |
| 守的測試部分找不到 | cor-F1 cor-F6 edge-F6 int-F5 res-F3 rb-F8 | 採信 | 〈守的測試找不到〉、S22 S25 |
| 子模組與符號連結 | edge-F8 res-F4 | 採信 | 〈讀被推的那一版〉、S27 |
| 設定檔 | cor-F7 cor-F8 edge-F7 edge-F9 int-F9 rb-F4 | 採信 | 〈讀被推的那一版〉、S7 S9 |
| 記通過前的預判 | int-F6 rb-F5 | 採信 | 〈單次略過〉末段、S26 |
| 單一檔的分類 | cor-F5 cor-F10 edge-F13 | 採信 | 〈沒查成就擋〉的表、S10 |
| 找測試與等待時間 | res-F5 res-F6 | 採信 | 〈讀被推的那一版〉〈單次略過〉 |
| 回退與上線 | rb-F3 rb-F7 rb-F9 | 採信 | 〈回退〉〈被推翻的舊裁定〉〈實務隱患〉 |
| 登記表與說明 | cor-F9 edge-F12 int-F7 int-F8 | 採信 | 〈測試用設定〉〈被推翻的舊裁定〉 |
| 帳 | edge-F10 arch-F1 | 採信 | 〈帳〉 |
| 直接推主線分兩次加檔頭 | edge-F11 | 採信 | 〈不做〉接受清單 |

機檢:git-range 邊界-sonnet#F3,整合-sonnet#F1
機檢:exit-code 正確性-sonnet#F5

## 先查世界

- PRIOR-ART: 範圍起點——git 附的推送前掛鉤範例看遠端舊值到新值(https://git-scm.com/docs/githooks );SonarQube 比對目標分支的分析在合併請求那一站(https://docs.sonarsource.com/sonarqube-server/latest/user-guide/about-new-code/ )。採用:本機看新推的,整條分支交給雲端那一份。
- PRIOR-ART: 標籤——git-lfs 在遠端沒有那個 ref 時拿遠端其他 ref 當排除範圍(https://docs.rs/crate/git-lfs/0.6.0/source/src/pre_push.rs )。採用。
- PRIOR-ART: 慢檔——Semgrep 對單一檔另設時限(https://semgrep.dev/docs/cli-reference ),逾時就跳過那支檔。採用另設時限;不採安靜跳過,這裡要擋或放行留帳。
  方向:對 — 兩輪都被點名的是「單檔與整批共用一個時限」,分開計時就是 Semgrep 與 pytest 逾時外掛的形狀(https://semgrep.dev/docs/cli-reference 、https://pypi.org/project/pytest-timeout/ )。
- PRIOR-ART: 守的測試——Stryker 增量模式只在殺掉它的測試還在、沒變時沿用結果(https://stryker-mutator.io/docs/stryker-js/incremental/ )。採用「還在」那一半;「沒變」現在只提醒,維持。
  方向:對 — 兩輪問題都在「拿名字文字當成測試存在」,改看測試本身在不在,跟 Stryker 與 pytest 沒收到測試算失敗同一個方向(https://stryker-mutator.io/docs/stryker-js/incremental/ 、https://docs.pytest.org/en/stable/reference/exit-codes.html )。
- PRIOR-ART: 設定檔、預判、登記表、回退、帳——是本專案自己的慣例對齊,沒有另外上網查。
