severity: minor

這次修補沒有開出能讓外人利用的洞。完整改動裡也沒有找到密鑰、信箱、本機帳號路徑,或藏在文字裡要 AI 照做的指令。只有一條守衛類的小事。

### F1 只列指紋的核對方式,資料夾少了檔仍印「指紋相同」

severity: minor

blocking: 否

引句:「return bool(now) and set(now.values()) <= set(saved["sha256"])」

依據: repro: `python3.14 seal.py write d m.json`(d 裡放兩個檔),把 m.json 的指紋改成 `{"sha256":[…]}` 清單存成 l.json,移走 d/b,再跑 `python3.14 seal.py check d l.json`

```
封存 2 檔
指紋相同 (封存 2 檔,這個資料夾 1 檔)
rc=0
```

file: `governance/eval/design-check-compare-2026-12/seal.py:24`

- **攻擊路徑(非刻意):** 主人或照順序操作的 AI,在 `design/v2` 裡誤刪或搬走一個封存過的檔,再照 README 跑 `seal.py check design/v2 seals/1-questions.json`。
- **拿到什麼:** 回傳碼 0 和「指紋相同」,缺檔要靠人讀後面括號裡的檔數才看得出來。
- **限度:** 說明文字寫的是「每一檔都在清單上」,所以子集放行是寫明的行為。`1-questions.json` 一份清單同時蓋題目與第二版設計稿,也需要子集比對。這不會造成資料外洩或執行程式。

### 重點項目逐一看過(沒有發現)

- **`seal.py print`:** 只印一行總指紋,不印檔案內容。
- **`same-input`:** 只在指定的輸出資料夾裡寫 `input.sha`,路徑全由執行的人給,沒有外來來源。
- **`run_android.sh` 的複製與指紋:** 複製來源固定在本 repo,目的地是執行者給的工作資料夾,沒有 shell 插值外來字串。
- **`build_ios.sh` 與 `run_ios.sh` 的 `built.sha`:** 建置開頭先刪舊指紋,成功後才重寫。畫面程式改過沒重建會被擋下。
- **`table.py` 的註記錯誤訊息:** 看不懂的設計稿註記會原樣印到終端,AI 讀得到。目前的設計稿是自製的,掃過註記沒有指令類文字,README 也寫明不要拿去驗正式專案,所以不列發現。

### 三類檢查

- **①提示注入:** 掃過兩份 `design.json` 的名稱、文字與註記,沒有藏指令。治理帳裡的 `sudo` 是檢核規則的正規式原文。
- **②讀寫與執行越界:** 已看,無。range 內沒有新增捷徑檔,也沒有 hook、安裝腳本或 CI 的改動需要列。
- **③非刻意就能繞過的守衛:** 只有 F1。
- **公開 repo:**
  - 新增行裡沒有信箱,也沒有 `/Users/…` 或 `/home/…` 路徑。
  - 25 個二進位檔都是 PNG,沒掃到文字中繼資料區段、信箱或本機路徑。
  - 沒看到前公司專案名稱或內容的跡象。

### 密鑰命中逐條(9 筆全是誤報)

只抽出命中的鍵值比對,沒有讀上一輪席報告的內容。

- 誤報: E8f021075630f, E40d22ff1b429, Ef0f68b72fec1, E5b6eec8f9218, Ef66d157cecee 理由:值是 16 位十六進位的 lint 告警識別碼(`"key": "13b8c054b96e24fa"`),不是憑證。
- 誤報: E83c9e6102e86, E242fb9301625, Eb1d3fe376058, E7cde4788537b 理由:值是 `Tokens.kt` 與 `Tokens.swift`(設計變數檔)的 SHA-256 指紋,因檔名含 token 被命中。

### 其他證據

- **資源類(Ea93140f0bbe0 至 E16e85d367f13)與棧別題(E0f0c12916df8 至 E0538c3c2876d):** 屬效能與資源面,不在資安範圍。
- **表態記錄:** 其中與資安有關的是 `infra-path`「唯一的刪除是自己建的連結」。`build_ios.sh` 那行是 `rm -f`,刪 `built.sha` 與 `App` 連結兩項,沒有遞迴,說法大致成立。

臨時目錄 `/tmp/lumos-seat-work/code-設計稿驗收試驗/資安-sonnet` 已用指定的字面指令刪掉,repo 沒有改任何檔。

最高等級:minor
