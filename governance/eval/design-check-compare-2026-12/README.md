# 設計稿驗收兩法比較(2026-12)

> **這是實驗,不是工具。** 主人選了只做裁圖;這裡的程式(尤其是對照表)只留著重算分數,不要拿去驗正式專案,也不要從任何指令或說明指過來。

虛構畫面「收藏清單」,兩種驗收法各在 Android 與 iOS 跑一次。為什麼與結論在圖譜 `Projects/設計稿驗收兩法比較_計劃`。

| 檔 | 做什麼 |
|---|---|
| `contract.md`、`app-interface.md` | 出題席、寫畫面席、寫檢查的人共用的格式 |
| `design/v1/` | 自製設計稿第一版(沒有從 Figma 匯出過) |
| `seals/` | 封存指紋。題目先只放指紋,計分後才放明文 |
| `screen.json` | 新畫面唯一手寫的對應;`water.json` 是前一次的澆水畫面 |
| `table.py` → `run_android.sh`/`run_ios.sh` → `evaluate.py` → `score.py` | 對照表 → 蒐集 → 判定 → 計分 |
| `drift.py` | 設計稿改版,列出哪些標準過時 |
| `selftest.py` | 檢查程式自己的考題 |
| `questions/`、`design/v2/` | 計分後才放的題目、改版答案、寫畫面席的說明、第二版設計稿的資料 |
| `results/` | 分數、判定用的事實、重算分數要用的最小資料(每題每個情境各做法指了哪些元件) |
| `verify-1.md`、`verify-2.md` | 核對席的報告(第一版畫面;計分結果與對話紀錄查核) |

截圖不放進來。

## 封存順序

1. 題目、改版答案、第二版設計稿:只放指紋(`seals/1-questions.json`)。
2. 檢查、裁圖清單、計分與判定程式:提交這一版時還沒看過新畫面。封存後只准修蒐集程式的錯,改了什麼列在 `CHANGES.md`。
3. 第一次交的畫面拿對照表跑,紅的交核對席判;正確版兩個平台各跑三次,之後才封存標準圖的指紋。
4. 跑題目、計分、放明文。

## 重算分數

```
python3.14 score.py questions/cases.json results/score-input-android.json results/score-input-ios.json results/facts.json /tmp/score.json
python3.14 table.py design/v1 screen.json /tmp/t1.json
python3.14 table.py design/v2 screen.json /tmp/t2.json
python3.14 drift.py /tmp/t1.json /tmp/t2.json questions/drift-answers.json
```

## 沒有放進來的

| 沒放 | 為什麼 |
|---|---|
| 每條告警的全文(約 1.1 萬行)、改版列出項目的全文 | 前者能從畫面證據重算,後者跑上面的指令就有 |
| 畫面截圖與元件資料(約 200 MB) | 能用畫面程式重跑出來 |
| 40 題的畫面程式、第二版的圖與圖示 | 協調者的報告資料夾有原檔,指紋在 `seals/`;重算分數用不到 |
| 出題用的三支產生程式 | 結果就是 `questions/` 與 `design/`,指紋在 `seals/1-questions.json` |

設計稿兩份 `design.json` 占約 3.3 萬行:它們是重算對照表與改版清單的來源,而且封存指紋綁著原檔,所以沒有壓縮。
