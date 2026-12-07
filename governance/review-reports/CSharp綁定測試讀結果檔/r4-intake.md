# r4 收貨紀錄(CSharp綁定測試讀結果檔)

破例第四輪(帳上已記 `cap-decision extra-round`,跑滿回顧已 `--record`),只審第三輪折入差異。編制:編排者 0b 原裁示三席(架構對齊、正確性、資安),編排者指出設計審編制沒有資安席(資安留給實作分支的代碼審),0b 回覆同意;實際派架構對齊、正確性兩席。編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核。

## 席位收貨(兩席全部交回後一次寫入)

審材:`r4-snapshot.md`(sha256 bffce7df054ad4d6d491c2bf6c701845f91399d95a2d7f6a16a2ec09aba0ef49,395 行;LUMOS-SPEC `3a5b1cc730c1ececb8349152278035d24e474459`),另附 `r4-delta.patch`(282 行)。兩席全新、全部 sonnet;外家未派,結論是「只有同一家模型審過」。

席位與報告:正確性 4 條(major 0)、架構對齊 3 條(major 0)。共 7 條,major 0(r3 28/2)。

圖譜鏡頭:每席派工前一刻暖鏡頭,逐席依序派;兩席逐字稿都有「lumos 自動附加」段(各 2 處)。

收貨四道:
- report-normalize:兩份都已是正規化格式。
- quote-check:兩份全數錨定。
- refcheck:正確性 missing 0;架構對齊 missing 5,都是釘版本寫法 `scripts/lumos@cdd0f361d:<行>`(refcheck 不解析釘版本),編排者用 `git show cdd0f361d:scripts/lumos` 逐行核對,29581 是 `_choice_run_row`、29791 是 `_ChoiceCsRun`、29859 是 `TreatNoTestsAsError` 子字串比對、84297 在語言表 C# 那列,`_ChoiceCsRun.run` 傳 `keep_re=self.row["keep_re"]` 屬實。
- seat-check:派工單沒列材料清單,vacuous 豁免(只觀測)。

臨時目錄:兩席交齊後編排者確認迴圈臨時目錄是空的、`lsof +D` 沒有程序開著,用字面路徑刪掉 `/tmp/lumos-seat-work/CSharp綁定測試讀結果檔`。

編號:C=正確性,A=架構對齊(F 序號);數字照各席報告的條目序號。

### 判讀

- C1:語言表那列被拿掉時,本版拿掉 `_RAN_EVIDENCE` 的 `read_results` 之後沒有依據認出平台是 C#,照字面會退回 `_ran_evidence_check` 的 `Passed:` 判法。觀察成立;判準:列不在時以 profile 名等於語言表原本那列的 `profile` 值判(寫明常數放哪),仍走 fail-closed。
- C2≈A2:`_cs_trx_run` 參數清單漏 `keep_re`(兩邊不同)、`cmd`、`cwd`、`timeout`,以及「`started` 為 None 不傳」「上層目錄不存在退回系統暫存區」兩項既有行為。觀察成立。
- C3:`hints` 在 `red`、`unfilterable` 分支印哪個通道,正文(同分支其他提示,即 stderr)與 S8(stdout)矛盾。擇一寫死。
- C4:截斷量長度的回呼量不到 `_append_governance_log` 自己補的 `ts`、`commit`。判準:寫明怎麼量實際帳行。
- A1:「取語言表那一列」的條件在本篇散在多處,沒有共用取列函式。
- A3:新補進 `lands_in` 的兩篇(規格閘、代碼審修正關卡)範圍 2 沒寫要寫回什麼。
- 正確性席另附不編號疑點:泛型測試類別在 `.trx` 的 `className` 長相沒有樣本,列入落地前必驗。
- 重複報的同一件:C2≈A2。

### 先查世界

本輪沒有 major,沒有連兩輪出現且本輪有 major 的組;repo 內查證,沒有對外查。

### 處置

7 條全折。第四輪 major 0,迴圈收斂;不再開第五輪。

### 代決(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核)

1. 設計審不派資安席(0b 同意)。
2. 7 條 minor 全折;泛型類別名稱形狀補進〈落地順序〉落地前必驗。
