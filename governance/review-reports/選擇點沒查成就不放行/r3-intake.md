# r3 收貨紀錄

preflight-4: ran

(首輪已跑前掃;這一輪只重跑機械檢查。)

## 收貨(6 席,35 條,blocking 15)

代號同前兩輪:cor=正確性、edge=邊界、int=整合、res=資源、rb=回滾、arch=架構對齊。

- 引句全數錨定;路徑檢查沒有不存在的檔;席位沒有改動 repo;六席模型都核對是 claude-sonnet-5-6。
- 重現方式照實分:重跑跳過過期的行由正確性席與整合席各自呼叫函式實跑;挑壞法超時由邊界席實測;目錄連結找不到測試由資源席實跑。編排者讀程式確認四樣:所有讀端共用同一份「仍被條款綁著」的名單、挑壞法的截止時間全部檔共用、舊值找不到時縮成最後一個提交、原計劃條款 S6 後半寫沒裝工具只提醒。其餘讀計劃原文核對。
- 沒有剔除,沒有附理由放行。

| 組 | 發現 | 核對 | 折到計劃哪裡 |
|---|---|---|---|
| 時限怎麼分 | cor-F2 edge-F1 edge-F4 int-F4 res-F1 res-F2 rb-F4 rb-F5 | 採信 | 〈沒查成就擋〉那條統一規則、S10 S24 |
| 重跑看不到過期 | cor-F1 int-F1 rb-F1 | 採信 | 〈守的測試找不到〉做在產生名單處、S25 |
| 子模組與連結照被推版本 | cor-F6 edge-F2 rb-F2 res-F3 arch-F2 | 採信 | 〈讀被推的那一版〉、S27 |
| 去向表缺格 | cor-F3 edge-F7 | 採信 | 〈正向對帳〉的表、S22 |
| 範圍起點 | cor-F4 cor-F5 edge-F3 edge-F5 int-F2 rb-F6 arch-F1 | 採信 | 〈從哪裡算起〉、S23 |
| 候選測試檔 | res-F4 arch-F3 | 採信 | 〈讀被推的那一版〉〈實務隱患〉 |
| 路徑與換行 | edge-F6 edge-F8 | 採信 | 〈正向對帳〉、〈不做〉接受清單 |
| 工作目錄的宣告 | edge-F9 | 採信 | 〈讀被推的那一版〉 |
| 推翻表與回退 | rb-F3 int-F6 | 採信 | 〈被推翻的舊裁定〉 |
| 掛鉤與版本錯開 | rb-F7 int-F3 | 採信 | 〈沒查成就擋〉〈實務隱患〉 |
| 放行的統計 | int-F5 | 採信 | 〈逐檔放行〉 |

機檢:crlf-bom 邊界-sonnet#F8
機檢:unicode-norm 邊界-sonnet#F6

## 先查世界

- PRIOR-ART: 時限怎麼分——Semgrep 對每支檔另設時限,不受其他檔影響(https://semgrep.dev/docs/cli-reference )。採用到底:逐檔那段另計。
  方向:要換 — 前兩輪在「共用時限裡分配」上補,都被排序打穿;改成每支檔只看自己的時限,跟 Semgrep 與 pytest-timeout 同形(https://semgrep.dev/docs/cli-reference 、https://pypi.org/project/pytest-timeout/ )。這一版已經換。
- PRIOR-ART: 過期的紀錄要能重跑——Stryker 增量模式由重跑那一端判沿用或重跑,不是由讀結果的人判(https://stryker-mutator.io/docs/stryker-js/incremental/ )。採用:判斷放在共用的名單。
  方向:對 — 看測試本身在不在,跟 Stryker 與 pytest 沒收到測試算失敗同一方向(https://stryker-mutator.io/docs/stryker-js/incremental/ 、https://docs.pytest.org/en/stable/reference/exit-codes.html )。
- PRIOR-ART: 範圍起點——沿用這個 repo 秘密掃描的「第一次上這個遠端」判法,形狀同 git-lfs(https://docs.rs/crate/git-lfs/0.6.0/source/src/pre_push.rs )。
  方向:對 — 本機看新推的、整條分支在合併請求看(https://git-scm.com/docs/githooks 、https://docs.sonarsource.com/sonarqube-server/latest/user-guide/about-new-code/ )。
- PRIOR-ART: 子模組、去向表、推翻表、統計——是 git 本身的資料結構與本專案的慣例對齊,沒有另外上網查。
