# 代碼審 r2 收貨紀錄(code-測試訊號三條補強)

- 材料:修補差異 r2-repair.patch(修前 95401919 → 修後 c104cafd,734 行);完整改動 r2-snapshot.patch(2508 行,sha256 9d46c53897e4af1b2c71c1afba4c195c5efb13e8b59c8b06ec4b742357a70826);來源綁定 r2-repair-binding.json;配對案例 r2-behavior-cases.json。
- 兩席:正確性-sonnet(clean)、架構對齊-sonnet(minor 1 條)。外家席沒派(預設不派),結論是單家族視角下的結論。
- 機械收貨:兩份 report-normalize 都已正規化;架構席引句全數錨定、refcheck 5/5;正確性席 0 條 finding、沒有引句,refcheck 3/3。

## 處置

| id | 席 | 原報 | 去向 | 做了什麼 |
|---|---|---|---|---|
| A1 | 架構對齊 | minor | 放行 | 理由:文件接線測試的切段輔助函式多了 m=None 預設值,鄰居都由呼叫端傳入;唯一呼叫端每次都明確傳 m,預設值從未用到,不影響行為;要改得再開一輪,成本大於收益,不修 |

## 歸因

| id | 歸因 | 證據 |
|---|---|---|
| A1 | 有證據的修復回歸(形狀不一致,非行為錯) | `git show 95401919e:scripts/test_lumos.py` 的簽名是 `_tsig_docs_problems(d)`;`git show c104cafdc:scripts/test_lumos.py` 是 `_tsig_docs_problems(d, m=None)`,預設值是修補 a1(改走既有切段入口)時加的 |

## 三問(正確性席回答摘要,未判定照留)

1. 原問題修復效果:修後案例 y19–y24、n7b 與席位自己的 19 支探針行為符合設計;修前對照沒實跑(席位沒開修前工作樹),修前結果未判定。編排者在第一輪 intake 的重現表另有修前紅、修後綠的紀錄(r1-intake.md〈重現表〉、〈迴歸與修補後的改壞〉),新席未引用。
2. 正常、錯誤、相鄰路徑:成對反序、字串裡有大括號、if/else 兩邊有斷言、Turbine test { }、assertSoftly 不誤報;collect 只含斷言、if 沒 else、ifPresent 尾隨大括號照報;相鄰測試子集 t_csharp_t5、t_csharp_t4、t_tq_guard_cli_contract、t_tq_guard_new_rules 全綠。
3. 新發現同一案例修前修後:沒有新的行為發現,不適用。
- 未驗範圍(照實留):C# 拿掉鎖連跑與 Kotlin Gradle 實跑席位沒重跑,只讀驗證紀錄;大輸入效能只看既有大輸入測試通過。
- 席位另提一句不成發現的觀察:參考文件那一條開頭仍寫「同步起跑(barrier)」,後半已講清楚不保證全部到齊,文意不矛盾。編排者判同上,不改。
