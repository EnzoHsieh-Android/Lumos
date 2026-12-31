severity: minor

### F1 接主線後,`<指紋> --ack --all` 的確認問句把要逐筆看的放行叫成「新增告警放行」
severity: minor
blocking: 否
引句:「if targets[0].startswith(pre)), "新增告警放行")」
file: `scripts/lumos:58466`
依據: repro: `python3.14 ackprobe.py <版本>/lumos <空目錄>`。放行檔照序放三筆 AI 放行 `plain1`、`secret:a1a1:…`、`vuln:GHSA-…`,再呼叫 `cmd_lint_waive(key="secret:…", ack=True, ack_all=True)`,確認問句用假的回 y。腳本在 `/tmp/lumos-seat-work/code-csharp-starter-guards/r4-資安/ackprobe.py`。

```
合併後 6be892302
asked ['把 2 條 AI 放的新增告警放行標成看過嗎?[y/N] ']
acked ['plain1', 'secret:a1a1:a1a1:a1a1:a1a1']
分支上一代 ca8dd2a09
asked ['把 2 條 AI 放的放行(其中有要逐筆看的)標成看過嗎?[y/N] ']
acked ['plain1', 'secret:a1a1:a1a1:a1a1:a1a1']
主線上一代 e673aa37d
asked ['把 3 條 AI 放的新增告警放行標成看過嗎?[y/N] ']
acked ['plain1', 'secret:a1a1:a1a1:a1a1:a1a1', 'vuln:GHSA-aaaa-bbbb-cccc']
```

1. 攻擊路徑:
   - 誰:使用者本人,或替使用者組指令的 AI。
   - 從哪:`lumos lint-waive <指紋> --ack --all`。
   - 送什麼:一把要逐筆看的鑰匙(秘密掃描、介面契約、資料庫升級、套件漏洞或起點檢查),同時帶 `--all`。
   - 拿到什麼:問句只看 `targets[0]`。放行檔裡一般告警排在前面時,問的是「新增告警放行」,不會出現「確定不是真的秘密」這類說明,按 y 後那筆秘密放行一起標成看過。
2. 分支原本遇到混合會寫「其中有要逐筆看的」,手動解衝突時取了主線那一版,這個行為沒了。
3. 鑰匙要人自己打進指令,所以只算縱深防禦。不帶指紋的 `--ack --all` 不受影響。
4. 修法方向:`targets` 裡混了不同類時換成混合的說法。

歸因:有證據的修復回歸(接主線時丟了分支的行為)。查證指令是 `git -C <複本> show ca8dd2a09:scripts/lumos` 與 `show e673aa37d:scripts/lumos` 各存一份,跑上面同一支腳本,結果如圍欄所貼。

### 三類逐項
- **① 提示注入:** 已看,無。這批沒有新的自由文字進到派工詞或 hook 附加段。`--list` 新印的到期日有過 `_out_clean`。
- **② 讀寫與執行越界:** 已看,無。
  - 掛鉤三段新閘都用固定指令、變數有加引號,`bash -n` 通過。
  - `ApiGuardTests.cs` 的 `Where()` 只拿原始檔路徑往上找資料夾名,不讀寫那些位置的內容。
- **③ 一步繞過:** 只有 F1。

與這次改動無關(主線原本就這樣),minor:`_write_config` 會替 C# 專案開 `ef_guard`,但既有雲端檔缺那一步時,`_write_ci` 與 `_ci_state` 都不點名。

### 證據包
- 誤報: E77d7b2e4d305, E9ecbb3e60fc9 理由:兩處 `open` 都在 `with` 裡,離開區塊就關檔。
- 秘密掃描標「部分沒檢查」(一支檔太大或讀不到),我沒查出是哪一支。

### 固定席筆記
- **bound-tests-gate、pitfalls-code-loop、main-direct 盲區:** 不影響。`code-loop check` 那段呼叫與判定沒改,掛鉤只多三道閘的接線與計數。
- **guard-kill、lumos-cli-lifecycle、lumos-cli-read:** 不影響。這批沒碰殺傷力回傳碼、重新注入紀律區塊、搜尋濾網。
- **測試假綠形態、測試執行器:** 測試改動是道數、份數的期望值與合併兩邊現場。我沒做改壞驗紅。
- 超出上限只列名的節點我沒逐篇看。

### 上一輪三問(資安席範圍)
1. **上一輪修的:** 守門測試往上找根、`.gitignore` 三種寫法、關掉的閘不點名、舊版提醒,讀碼沒看到資安問題。行為是否修好我沒實跑。
2. **接主線手動解的地方:**
   - 丟了一個行為,就是 F1。
   - 放行檔九份的索引、`rewrite` 參數、資料庫升級理由檢查都接對。
   - 掛鉤 ef-guard「只有 3 放行」與另兩道「只有 1 擋」沒接反,`_PP_REF_GATES` 順序與 lumos 的表一致。
3. **夾帶無關改動:** 資安範圍內沒看到。`t_efg_bundle_shipped_and_pinned` 改成工具清單沒有 `.cs`,加上專案裡的 `.cs` 剛好兩支起始檔;多出任何一支仍會紅,讀碼判斷不是放鬆。

### 沒驗的
- 沒跑 `dotnet`,也沒跑任何 `test_lumos.py` 測試。
- 沒實推走一遍掛鉤。
- 命令總數 122 沒逐一點算,中英文件說法沒逐句對程式。
- 共用的 `ApiGuardTests.cs` 用連結方式被兩個測試專案引用時,兩邊放行名字是否會相同,我只讀碼想過,沒實測,不列發現。

版本庫工作樹沒有改動。臨時目錄 `/tmp/lumos-seat-work/code-csharp-starter-guards/r4-資安` 留給編排者刪。

最高等級:minor
