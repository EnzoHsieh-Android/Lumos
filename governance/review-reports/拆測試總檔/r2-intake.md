# r2 收貨紀錄

三席,16 條,blocking 7,全部成立、全部折入。編號:c=正確性、b=邊界、h=回滾,數字照各席報告的 F 編號。

| 根因組 | 發現 | 重現 | 處置 |
|---|---|---|---|
| 接舊分支:比對、索引、重跑 | c1 c2 c5 h1 h2 h3 | HIT:在暫存複本寫了一支三方情境實測;兩邊改不同行自動合得起來、衝突加乾淨加新檔之後放棄合併退得乾淨、選錯邊由再比一次抓到 | 折:範圍 7,S14 加列、S25 新增 |
| 舊頂端比出的消失修不回來 | c3 b1 | HIT:照四個舊版本逐步推,推上去之後另外三個都沒有那份簽章 | 折:`approve` 收 `--base`,S23 加列 |
| 舊頂端讀不到 | c6 b2 | HIT:`git cat-file --batch` 對兩種不存在都回同一個字 | 折:四種情況各自寫死,S23 加列 |
| 重寫條件跟判定不一致 | c4 | HIT:對照條文 | 折:同一套判定 |
| 換模式那一次沒比 | b5 | HIT:讀舊清單格式,舊版本沒有資料夾 | 折:改拿單檔清單當指紋來源 |
| 訊息與回退 | h4 h5 b4 | HIT:現行程式沒帶理由就離開碼 2 | 折 |
| 頂層單位定義 | b3 | HIT:總檔有 74 行最外層裝飾器;切檔程式實作本來就包含裝飾器,是文字沒寫 | 折 |

機檢:path-boundary 正確性-sonnet#F6

## 先查世界

- 接舊分支(連兩輪都有 major):PRIOR-ART: Mozilla、Blender、CERN 大規模重排格式時,都是給舊分支一支腳本把修改重放到新形狀,不要人手解。
- 方向:對 — https://bugzilla.mozilla.org/show_bug.cgi?id=929338 、https://gitlab.cern.ch/-/snippets/718/raw/master/rebase_and_reformat.sh
- 簽章消失跟舊頂端比(連兩輪都有 major):PRIOR-ART: 全零代表沒有前一版;強制推送後舊頂端可能抓不到,拿它比會失敗,要明寫怎麼判。
- 方向:對 — https://core.trac.wordpress.org/ticket/61699 、https://redirect.github.com/conventional-changelog/commitlint/pull/3892
- 其餘各組是條文沒寫齊,不涉及外部做法,不另查。

新增機制的理由:`approve --base` 是線上擋下的那種消失唯一的修法,沒有更小的解;`carry --check` 比內容不是新機制,是把沒有衝突時的同一項比對也用在解完之後。
