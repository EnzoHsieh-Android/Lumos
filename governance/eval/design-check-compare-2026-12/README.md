# 設計稿驗收兩法比較(2026-12)

> **這是實驗,不是工具。** 主人選了只做裁圖;這裡的程式(尤其是對照表)只留著重算分數,不要拿去驗正式專案,也不要從任何指令或說明指過來。

虛構畫面「收藏清單」,兩種驗收法各在 Android 與 iOS 跑一次。為什麼與結論在圖譜 `Projects/設計稿驗收兩法比較_計劃`。

| 檔 | 做什麼 |
|---|---|
| `contract.md`、`app-interface.md` | 出題席、寫畫面席、寫檢查的人共用的格式 |
| `design/v1/` | 自製設計稿第一版(沒有從 Figma 匯出過) |
| `seals/` | 封存指紋。題目先只放指紋,計分後才放明文 |
| `screen.json` | 新畫面唯一手寫的對應;`water.json` 是前一次的澆水畫面 |
| `table.py`、`crops.py` → `run_android.sh`、`build_ios.sh` 加 `run_ios.sh` → `evaluate.py` → `known.py` → `score.py` | 對照表、裁圖清單 → 蒐集 → 判定 → 扣掉正確版本來就有的紅 → 計分。指令見〈從頭重跑〉 |
| `drift.py` | 設計稿改版,列出哪些標準過時 |
| `selftest.py` | 檢查程式自己的考題 |
| `questions/`、`design/v2/` | 計分後才放的題目、改版答案、寫畫面席的說明、第二版設計稿的資料 |
| `results/` | 分數、判定用的事實、重算分數要用的最小資料(每題每個情境各做法指了哪些元件);`other.json` 是澆水畫面逐題與改版後要重錄的裁圖 |
| `seal.py` | 指紋:封存與核對;同一個輸出資料夾只准放同一批輸入跑出來的證據 |
| `verify-1.md`、`verify-2.md`、`verify-3.md` | 核對席的報告(第一版畫面;計分結果與對話紀錄查核,裁圖部分看的是舊的 49 張清單;照 71 張清單重看裁圖) |

截圖不放進來。

## 封存順序

1. 題目、改版答案、第二版設計稿:只放指紋(`seals/1-questions.json`)。
2. 檢查、裁圖清單、計分與判定程式:提交這一版時還沒看過新畫面。原本說好封存後只修蒐集程式,實際上判定與計分的周邊也改過(加 `known.py`、改退回規則、加防呆);每一處為什麼、影響什麼,列在 `CHANGES.md`。
3. 第一次交的畫面拿對照表跑,紅的交核對席判;正確版兩個平台各跑三次,之後才封存標準圖的指紋(`seals/3-base.json`)。**那批是舊清單的 48 張;正式計分用的 69 張是計分之後才重存的,沒有事先封存**,指紋補在 `seals/5-golden-after-score.json`。
4. 跑題目、計分、放明文。

## 重算分數

只要 Python 3.14。輸出比 `results/score.json` 多一個 `detail` 欄(逐題明細,存檔時拿掉),其他相同。

```
python3.14 score.py questions/cases.json results/score-input-android.json results/score-input-ios.json results/facts.json /tmp/score.json
python3.14 table.py design/v1 screen.json /tmp/t1.json
python3.14 table.py design/v2 screen.json /tmp/t2.json
python3.14 drift.py /tmp/t1.json /tmp/t2.json questions/drift-answers.json
python3.14 seal.py check design/v2 seals/1-questions.json
```

第一版設計稿的 `design.json`、變數檔與畫面圖不在指紋檔裡,它們固定在提交 d7f8e5717(跟題目指紋同一筆,早於任何計分),之後沒有改過。`questions/writer-notes.md` 是寫畫面席後來寫的,也不在題目指紋裡。

## 從頭重跑

多要 Pillow(`selftest.py`、`evaluate.py`、`perfect.py` 用)、macOS、Java 17、Gradle 8.13 與 Android SDK、Xcode 與一台已開機的模擬器。`<畫面>` 是協調者報告資料夾裡的 `research-58-sealed-apps/cases`,指紋在 `seals/4-apps.json`;下面的 `<…>` 都用絕對路徑。

```
python3.14 selftest.py
python3.14 table.py design/v1 screen.json <暫存>/table1.json
python3.14 crops.py <暫存>/table1.json screen.json <暫存>/crops.json

T=content,scrolled,dark,font2,loading,empty,error,disabled,submitting
K=$(python3.14 -c "print(','.join('K%02d' % i for i in range(1, 41)))")

# Android:把 android/ 複製到 <暫存>/android,裡面放 local.properties 指到 SDK。正確版一定要先跑,標準圖只有它會存
./run_android.sh <暫存> <畫面>/android <暫存>/ev-android <暫存>/golden <暫存>/crops.json BASE1 $T both
./run_android.sh <暫存> <畫面>/android <暫存>/ev-android <暫存>/golden <暫存>/crops.json BASE2,BASE3,$K $T both

# iOS
./build_ios.sh <暫存>/ios <畫面>/ios
./run_ios.sh <暫存>/ios <模擬器編號> <暫存>/ev-ios <暫存>/table1.json BASE1,$K $T

# 判定、扣掉正確版本來就有的紅、計分(兩個平台各做一次前兩步)
python3.14 evaluate.py <暫存>/ev-android <暫存>/table1.json screen.json <暫存>/crops.json <暫存>/f-android.json BASE1
python3.14 known.py <暫存>/f-android.json BASE1 <暫存>/fk-android.json
python3.14 score.py questions/cases.json <暫存>/fk-android.json <暫存>/fk-ios.json results/facts.json <暫存>/score.json
```

- 漏掉 `known.py` 不會有錯誤訊息,但對照表的誤擋會多出一大截。
- 換了畫面、對照表或裁圖清單,要換新的輸出資料夾;沿用舊的會被擋。
- **標準圖資料夾不在擋的範圍**(改版後本來就要拿新畫面跟舊圖比)。從頭重跑題目,要用空的標準圖資料夾。
- `drift.py` 的清單是線索,不保證列全。已知列不出來的:裡面有字、左右又有別的元件的容器(標籤、排序、主按鈕)改寬,其中排序的右內距判定程式量得到;元件改到跟鄰居互相重疊時的間距。
- `seal.py check` 遇到只列指紋的清單,只能確認資料夾裡的檔都在清單上,少了哪一檔看不出來,要自己對檔數。
- 判定一個平台約 3 分鐘(四個程序),Android 全部蒐集約 5 分鐘、iOS 約 1 小時 45 分。

## 沒有放進來的

| 沒放 | 為什麼 |
|---|---|
| 每條告警的全文(約 1.1 萬行)、改版列出項目的全文 | 前者能從畫面證據重算,後者跑上面的指令就有 |
| 畫面截圖與元件資料(約 200 MB) | 能用畫面程式重跑出來 |
| 40 題的畫面程式、第二版的圖與圖示 | 協調者的報告資料夾有原檔,指紋在 `seals/`;重算分數用不到 |
| 核對席查對話紀錄的小程式 | 只讀那次的對話紀錄,別人沒有那份紀錄,跑不了;查法與結果寫在 `verify-2.md` |
| 出題用的三支產生程式 | 結果就是 `questions/` 與 `design/v2/` |

設計稿兩份 `design.json` 占約 3.3 萬行:它們是重算對照表與改版清單的來源。第二版有封存指紋綁著原檔、第一版要跟提交時逐字相同,所以沒有壓縮。
