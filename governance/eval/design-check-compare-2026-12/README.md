# 設計稿驗收兩法比較(2026-12)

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

截圖不放進來。
