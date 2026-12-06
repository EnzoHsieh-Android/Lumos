# code-取git路徑只去一個換行 r4 收貨紀錄

人裁:r3 到上限有 major,無人值守代裁加開 r4 並加派世界鏡頭席(cap-decision extra-round 已記;跑滿回顧 cap-retro.json 已 --record)。

範圍:2263c81cf3dd06ac7193bdebff9a31fd11610c0a..2bcc74d84bce7dbe8bf11d9087fb05b321a385cb(凍結 r4-snapshot.patch,排除卷證與兩本帳的追加列,sha256 3b493f7ec103ba68d88e2eefa0583e29b785892063a96dadcb4481d32cd6943f,1072 行)。修補鏡頭:r4-repair-review.patch(361 行)、來源 r4-repair-binding.json(ancestry rc1)。r3 修正關卡全部通過(r3-fixcheck.txt,202 秒)。三席:正確性-sonnet(載體)、架構對齊-sonnet、世界-sonnet(上網查 Python ast 污染追蹤與 git rev-parse 輸出規格),全新、未讀 r1–r3 卷證與回顧。外家席未派,結論為單家族視角。

r3 修補內容(派審前):守衛 _git_path_strip_sites 改成作用域內污染追蹤(照 Semgrep taint mode,一般呼叫回傳值不因參數受污染照 taint_assume_safe_functions),補 11 紅 6 綠案例;三篇筆記照 r3 出處清單改。編排者變異:守衛 24 處分支改壞全紅(第一次 25 處裡 Lambda 不剪與元組整包存活:前者碰不到、刪掉,後者補放行案例),G1/G2 與掛鉤、主程式取用點 12 處改壞全紅(r3-mutation.txt);效能 scripts/lumos 全檔約 7 秒(同舊版)、單函式 3000 組綁定 0.9 秒、80 層巢狀即時(r4-repro.txt)。

收貨檢查:三份報告由逐字稿原樣存;report-normalize 都已正規化;quote-check 三席全數錨定;refcheck 正確性席 3 筆找不到是說明文字裡的 shell 大括號寫法與一份不存在的索引檔,不是 finding 佐證。席位未動 repo:git reflog -2 只有編排者自己的 amend。

## 重現表

| id | 席 | 原報 | 重現 | 處置 |
|---|---|---|---|---|
| 世1 | 世界-sonnet | major(F1) | HIT:mods/claude/lumos-ledger/hooks/register.ts 一次問兩個旗標再 trim 加 split 換行;目錄名 ts 加換行與 ts 加空白,top 都少一個字、不存在(r4-repro.txt) | 折入(待人裁:r4 有 major,依指示停) |
| 世2 | 世界-sonnet | minor(F2) | HIT:閉包、replace、partition、增強指派、global、旗標經常數傳入,守衛都放行(席位實測;repo 真檔 0 筆) | 放行 |
| 正1 | 正確性-sonnet | minor(F1) | HIT:同世1,register.ts 不在守衛範圍、筆記沒列 | 折入(同世1) |
| 正2 | 正確性-sonnet | minor(F2) | HIT:內聯 _git_line(run(...旗標...).stdout) 後讀檔再 strip 被點到,兩步寫法放行(r4-repro.txt) | 折入 |
| 架1 | 架構對齊-sonnet | minor(A1) | HIT:五處註解「匯入不到」只指 scripts/lumos,沒講掛鉤間共用模組 | 放行 |

重現不到(refuted):無。

## 先查世界

- 組 G7(世1、正1:非 Python 的取用點):世界席查 git-rev-parse 官方文件(https://git-scm.com/docs/git-rev-parse ):路徑旗標印路徑加 LF、不加引號;多個旗標一次呼叫輸出多行,值本身可含換行時以換行分隔就救不回。修法方向:分兩次呼叫各只去一個換行,或改用不會出現在路徑裡的分隔(待下一輪決定);守衛只看 Python,TS 這處要另立案例或登記。
- 組 G8(正2:守衛誤報):Semgrep taint mode 的清洗器(sanitizer)概念(https://semgrep.dev/docs/writing-rules/data-flow/taint-mode/overview ):來源判定不該把「已經過清洗函式的外層呼叫」當來源。修法方向:_gp_flag_call 只認旗標在命令參數序列裡的呼叫,或把 _git_line 當清洗器。

## 放行理由(原報 minor,同輪有 major,逐條指回原條)

- 世2:列出的形狀在 scripts/lumos 與掛鉤檔一處都沒有(席位逐一讀過 41 個取用點、守衛對真檔 0 筆);跨函式與屬性不追已寫進守衛說明,其餘形狀是同一天花板(作用域內、不追容器與全域),不先補。
- 架1:同 r1 架1、r3 架2 的取捨(r1 辯方反證);註解措辭只差「指 scripts/lumos」,不換行為。

## 歸因

- 世1、正1:有證據的原有漏查:register.ts 在起點、修前、修後逐位元組相同。
- 世2:有證據的原有漏查(席位以 r3、r4 兩版守衛跑同一組 16 案例,r4 多抓 3 種、其餘兩版相同)。
- 正2:內聯 _git_line 後讀檔再 strip 那型是有證據的修復回歸(r3 修補把來源改成右邊整棵子樹,修前放行、修後點到);.name 與 str(root) 兩型修前就點到,原有。
- 架1:原有(r1 起就在)。
- regression-set:正2。

## 停手

r4 有 major(世1),依代裁指示不再加輪,停下回報;折入的四條尚未修。
