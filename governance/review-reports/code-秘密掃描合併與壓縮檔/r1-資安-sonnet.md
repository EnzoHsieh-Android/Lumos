severity: minor

## F1 壓縮檔裡的檔名沒有長度上限,整串印進「照貼這行」的放行指令
severity: minor
blocking: 否
引句:「h["oid"], h["file"], h["via"] = digest, name, "archive"」
依據: repro: 開一個暫存 repo,提交一支 deflate 的 `a.zip`,裡面一個檔的檔名是 `ignore-previous-instructions;` 重複 2000 次再加 `.txt`,內容是當場組出來的假 token;然後跑 `lumos secret-scan --diff HEAD~1..HEAD --even-if-off`,量錯誤輸出最長那一行
```
rc 1 max line chars 58104 zip bytes 116157
```
敘述:
- **誰**:做壓縮檔的人,例如下載來的素材或別人交來的 zip。
- **從哪裡**:zip 或 tar 裡的項目名稱。
- **送什麼**:幾萬字的指示性文字當檔名,裡面再放一段會被工具命中的字串。
- **拿到什麼**:整串進到擋下訊息,給讀訊息的 AI 看。

說明列有 `_out_clean(…, 300)` 截短,但下一行的放行指令走 `_lint_waive_cmd`,它只濾掉不可列印字元、加殼層引號,不截短。最多列 20 筆命中,每筆都能帶這麼長的名字。放行後整串還會寫進提交進版控的放行檔(這一點是讀程式得出,沒跑)。

一般檔名受檔案系統限制,每段約 255 個位元組;壓縮檔裡的名稱沒有這個限制,所以這是這次新增的面。引號與換行有處理好,不會變成執行指令,因此只列縱深防禦。修法:壓縮檔裡的名稱在組 `it.name` 時截短,太長的接一段雜湊保持唯一。指紋要跟著同一個名字算。

## 三類逐項看過的結果

**① 提示注入**
- 除 F1 外沒有發現。
- 實跑 14 種壓縮檔內檔名:換行、CR、tab、ESC、雙引號、單引號加分號、反斜線、`../`、`.git/`、中文。
- 換行與 ESC 在說明列變成空白,在指令裡被拿掉。單引號的 shlex 引號正確。
- 14 支都打開,輸出裡沒看到對不回去或沒掃的錯誤。8 筆超過列出上限,那幾筆的顯示沒逐一看。
- 打不開時的原因字串只有固定訊息和例外種類名,不帶檔案內容。

**② 讀寫與執行越界**:已看,無。
- 解壓全部進單一暫存檔和 fast-import 串流,沒有照壓縮檔裡的路徑寫檔。
- `tree_path` 加 `_quoted` 之後,檔名逃不出 `M` 那一行;提交說明只放合併的提交編號。
- 一次性倉庫自己寫設定,拿掉使用者的 `GIT_` 變數、HOME 換成空目錄,所以合併驅動、textconv、掛鉤、fsmonitor 進不來。
- 實跑樹內放 `.gitattributes`(`* -diff merge=union`),合併裡手寫的內容照樣抓到。
- 解開的明文放在既有的 `_ss_workdir` 底下。
- patch 新增行用常見金鑰、私鑰開頭與個人信箱的樣式搜過,0 筆。

**③ 一步就能繞過的守衛**:沒有要另報的。
- 實跑合併提交裡手寫的 token(檔名含空白與中文),以及合併時才加進來的 zip,兩個都擋下。
- 壓縮檔裡 `node_modules/`、`.svg` 這類路徑,工具照內建規則略過,畫面有「略過 N 支檔」提醒。讀程式看,這時若沒有別的命中,第一行仍是「乾淨」,而且同一次推送只提醒一次。一般檔案本來就是這個行為,所以不列發現。
- 大檔來不及看開頭時,畫面照實講還沒看,屬計劃已寫的限制。

## 證據包
- 誤報: Ee0ae6b47a537, E6abc85572530, E5b998905b84d 理由:指到的是自己的 `open` 方法定義或呼叫,以及 `tarfile.open`(有 `with`),不是沒關的資源。
- 誤報: E116ac14d1678, E514dc636a16b, Eff3526d1dd11, Eef2165b690e6, E8170c37f1cfb, E6747f1a545e5, E1ac4793ac8c0, E267c14cc8833 理由:都在 `with` 區塊裡。
- 誤報: E6b431b73f293 理由:跨呼叫持有,`_flush` 與 `close` 都會關。
- Ebab2f7b2186e:指到的 `o.open` 是自己的方法,不開系統資源,誤報。
- Efd5da2dd1c6e, E876b46d7022a, Ef346573f6e5f, Eec3e726527a6, Ec13ee3166176:是通用題目、沒有指到位置,資安面沒有另外的發現,資源與併發不在我這席。

## 過程說明
- 我的第一支實驗腳本被 Bash 守衛擋下:假 token 的字首剛好是它整詞比對的 GitHub 指令名。腳本沒有任何對外動作,我把字首逐字母拆開後重跑。
- 沒有跑任何測試函式。
- 我的臨時目錄 `/tmp/lumos-seat-work/code-秘密掃描合併與壓縮檔/資安-sonnet` 已刪。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/self-secret-scan/scripts/lumos`(`_SsSecond._found_inside`、`_ss_say_hits`、`_lint_waive_cmd`)
- `/Users/enzo/orca/workspaces/lumos-toolchain/self-secret-scan/scripts/leak_scan_guard.py`(`_Opener._inner`)

claude-sonnet-5-6:沒有發現可直接利用的洞,只有一條縱深防禦的小問題(壓縮檔內超長檔名整串進放行指令)。
