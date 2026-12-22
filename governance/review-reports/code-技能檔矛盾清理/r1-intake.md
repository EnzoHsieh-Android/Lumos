# r1 收貨紀錄(code-技能檔矛盾清理)

## 派審前

- 分級 standard。凍結材料 3403 行,超過 1800 行,拆成前後兩包各派一位正確性審查員,另派架構對齊一席(看前半包)。
- 證據包 0 筆。

## 收貨

- 三份報告引句全錨定;refcheck 座標都存在。
- 編號對照:正確性甲 F1–F5 → a1–a5;正確性乙 F1–F6 → b1–b6;架構對齊 F1–F4 → c1–c4。共 15 條,major 4(a1、a2、b1、b2)。
- 重現:
  - a1 HIT:兩份代碼審手冊搜不到略過植入欄位的說明;`loop next` 確實印「現在狀態 plant-canary」與 `canary_type`。
  - a2 HIT:把歷史檔〈步驟 5 — 記錄〉整段貼回參考檔,修前綁定的測試照綠;新測試會紅(逐字長行、停用指令兩道都紅)。
  - b1 HIT:參考檔範本沒有 `--report`,跟入口頁第 7 步不同。
  - b2 HIT:照報告的重現看程式,`_TIER_PARAMS` 輕量上限 2,輕量帳不帶輪次、以筆數計。
- 全折,沒有放行、沒有駁回。b2 的手冊部分折入;工具數法要動到輕量閘的判定,另立 Issue。

## 分組(依根因)

1. 手冊跟指令的實際輸出或必填欄位不同(a1、b1、b2、b3;major a1、b1、b2):逐句照 `loop next` 名單、`canary record` 的必填檢查與上限數法改;設計審與代碼審兩邊同一句一起看。
2. 舊制留兩份、測試守不到(a2、a5、c3;major a2):新增比對長行與停用指令的測試。這支測試當場再抓到五行現行規則同時留在歷史檔,一併改成指路。
3. 改寫後的指路與殘句(a3、a4、b4、b5、b6):節名改成不編號、`W` 講明是幾席、單人殘句改掉、節點還原改寫 RULE。
4. 測試守門與計劃記載(c1、c2、c4):三支讀歷史檔的測試把它列進來源檔判斷;計劃寫明落點與範圍。

## 先查世界

- PRIOR-ART:第 1 組——命令列工具常用測試守住文件與說明一致:mkit 把各子指令的說明輸出存成快照比對(https://docs.rs/crate/mkit-cli/0.3.0/source/tests/help_snapshot.rs )、sqlite-utils 測試每個指令都有寫進文件(https://sources.debian.org/data/main/s/sqlite-utils/3.38-1/tests/test_docs.py )、alint 有旗標清單測試(https://docs.rs/crate/alint/0.9.5/source/tests/cli_flag_inventory.rs )。這一輪先改內容;同形狀的機械檢查放在計劃的第三段做。
- PRIOR-ART:第 2 組——jscpd 用最少行數與最少單元數當重複門檻,支援 Markdown,只抓逐字重複(https://github.com/kucherenko/jscpd )。採用同一種形狀(夠長的行逐字相同就算),不引入依賴;它抓不到換句話說的重述,限制寫進測試說明與驗證紀錄。
- 第 3、4 組是本工具自己的文件指路與測試慣例,沒有對應的外部做法可查。

## 機檢標記

- 機檢:test-gap 正確性甲-sonnet#F2
