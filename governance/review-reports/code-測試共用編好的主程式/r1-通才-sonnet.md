severity: major

## 發現

### 1. 在虛擬環境或設了 `PYTHONNOUSERSITE` 的機器上,新測試會讓整個執行器中途結束
severity: major
blocking: 是

位置:`scripts/lumos_tests/test_shared_build.py` 的 `_SbBox.__init__`。

引句:「self.where = Path(self.mod._build(str(self.dir), str(self.prog)))」

- **原因**:`_SbBox` 在測試程序裡直接呼叫 `_build`。守門只看平台和版本,沒看 `site.ENABLE_USER_SITE`。這種環境下 `_build` 丟 `SystemExit`。
- **後果**:執行器的迴圈只接 `_SrcOnly`、`TestTimeout`、`Exception`,接不到 `SystemExit`,整個程序當場結束。沒有總數、沒有紅的測試名,排在後面的測試都沒跑。
- **影響誰**:在啟用虛擬環境的終端跑全套或推送的人。含這支測試的那一片會中斷,推送被擋,畫面上只有一句看起來無關的話。
- **跟設計的矛盾**:產品本身把這種環境當成「照平常」(S4),壞的是測試。
- **建議修法**:`_SbBox` 開頭檢查 `site.ENABLE_USER_SITE`,不成立就丟 `_SrcOnly`。注意 `EXPECTED_SKIP_MAX` 預設是 0,全套仍會因略過超標而紅,但至少看得到原因。要在虛擬環境也全綠,沙盒得改用 `sys._base_executable`。
- 順帶:`runner_wiring` 與 `runner_stays_off` 只為了借守門就呼叫 `_SbBox()`,白編一次;守門抽成函式可以一起解決。

依據: repro: `python3.14 -m venv --without-pip <暫存>/venv && <暫存>/venv/bin/python scripts/test_lumos.py -k t_shared_build`(`PYTHONNOUSERSITE=1 python3.14 …` 結果相同)
```
rc=1
lumos 測試(7 案例)
這個 Python 不載入使用者的啟動檔(虛擬環境,或停用了使用者目錄)
```
輸出到這裡就沒了,7 支裡沒有任何一條 ✓、✗ 或總數。

### 2. 結尾可能說「共用了」,實際上沒有任何子程序用到
severity: minor
blocking: 否

位置:`scripts/shared_build.py` 的 `start`。

引句:「where = r.stdout.strip()」

`start` 沒有驗過「之後開的程序真的拿得到」。我重現了兩種情況:

- **直譯器啟動時多印一行**:`where` 變成多行字串。`install` 只取最後一段路徑,所以不出錯;環境變數卻被設成壞值。結尾說共用,子程序實際照平常編。修法是取 `splitlines()[-1]`。
- **`_imp._fix_co_filename` 改名**:只有子程序端的 `_pick` 用到它,而例外被吞掉。結尾照樣說共用。這跟 S4「Python 內部介面不見……結尾講不共用與原因」不符;S4 的測試只拿掉 `SourceLoader`,抓不到。
- **建議修法**:讓編譯的子程序用 `_pick` 自我檢查一次。

我把它評為 minor:兩種都要不尋常的直譯器或未來改版,測試結果仍正確,只是沒變快。改版那種情況,S1 的 `how == "shared"` 斷言會翻紅。

依據: repro: 用 `shared_build.py` 的複本跑小腳本(第一段是把匯入的名字換掉來模擬改名;第二段是用 `PYTHONPATH` 帶一支會印字的 `sitecustomize.py`)。欄位依序是情境、回報句、環境變數尾段、子程序實際結果。
```
ok | 共用一份這次編好的主程式 | 1af1636c35de1a1f6767fc749e6ad4 | direct

noisy | 共用一份這次編好的主程式 | 34173d5644de03396a90339f76fe48 | site hello
direct
```

## 證據包判讀
誤報: E63b4c91edd13, E6a59efe0b6cc, E50e31e9bc517, E0e09c4ecbf07 理由:四處都是 `with open(...)`,正常、例外、提早返回都會關檔。

- **Efd5da2dd1c6e(事件迴圈)**:同意不適用,沒有非同步程式。
- **E876b46d7022a(外呼)**:同意不適用,唯一的子程序有 300 秒上限,逾時的例外有接住。
- **Eec3e726527a6(記憶體)**:同意。整檔讀取只發生在大小相同時,編譯放在子程序。
- **秘密掃描**:這次沒有掃(off),不能當成掃過沒事。

## 固定席節點
- **測試假綠形態(★INVARIANT★)**:不破壞。新測試有前置與對照斷言。
- **lumos-cli-read、design-loop、lumos-cli-lifecycle**:不影響。`scripts/lumos` 只在簽章清單多一行;這支檔不在安裝清單,消費專案不受影響。
- **bound-tests-gate、guard-kill**:合約不受影響。帶 `-k` 的跑法不開共用,改過的主程式一定重編。
- **測試執行器、arch-alignment-lens 與只列名的節點**:我沒有逐篇開來讀。從 diff 看,分片、彙總、離開碼的邏輯沒改,只多一欄和一句話;上面第 1 條是唯一會讓執行器行為變差的地方。

## 其他查過、沒列為發現的
- 系統內建的 3.9 會載入同一份啟動檔(macOS 框架版的使用者套件路徑不分版本號),但版本守門有效,不印字,照平常跑。
- `python3.14 scripts/test_lumos.py -k t_shared_build` 在一般環境是 67 passed, 0 failed。
- 沒跑整套測試;沒改 repo 裡受版控的檔。自己的臨時目錄已刪。
- 系統暫存目錄裡另有一個帶 `gctl-sharedbuild-` 的 `gctl-run-5axz0abq`,從內容看不像我中斷的那兩次,沒有動它。
