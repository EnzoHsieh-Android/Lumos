severity: minor

## F1 ⚠ 新增 PITFALL 的重現步驟照本專案的跑法重現不出來
severity: minor
blocking: 否
引句:「[repro:TMPDIR 指到空資料夾,依序跑 t_run_cmd_lumos_token 與 t_spec_freeze_rejects_bad_path]」

照字面最自然的做法是用 `-k` 各跑一次,這樣紅不了:

- 執行器每個程序都在 TMPDIR 底下另開一個自己的 `gctl-run-*` 根(file: `scripts/test_lumos.py:58357`、`scripts/test_lumos.py:58360`)。
- 第一次建的 `.git` 落在第一個程序的根裡,不在第二次那個根的上層,第二支看不到它。
- `-k` 只收一個子字串,這兩支沒有夠窄的共同字串可以一次選中。

要重現,得讓兩支在同一個程序、同一個暫存根裡跑,例如直接載入模組依序呼叫(這會繞過執行器的隔離,TMPDIR 指到空資料夾才有意義)。步驟沒寫這一點,所以標 ⚠。同檔的鄰居有的直接附完整指令(file: `docs/lumos-toolchain-knowledge/Systems/測試執行器.md:27`)。

這一條是讀執行器程式推出來的,我沒有實跑重現。

## 三問

**1. 分層與依賴方向:一樣。**
- 改動只在一支測試裡,沒有新的呼叫層次。
- `root = v.parent` 再 `git init`,跟鄰居相同(file: `scripts/test_lumos.py:447`、`:12719`,以及 `_nl_vault` 與 `_evx` 那兩個鋪設函式的 `root = v.parent`)。
- 仍照原本做法用 `subprocess.run(["git","init","-q",…])`。

**2. 命名與錯誤處理:一樣。**
- 變數名 `v`、`root` 沒變。
- `.lumos` 的 `mkdir()` 拿掉 `exist_ok=True`。根改成私有新資料夾後不需要它,鄰居也有同樣寫法(file: `scripts/test_lumos.py:4314`、`:16193`、`:20044`)。
- 行尾白話註解符合檔內慣例。

**3. 第二種做法:沒有引入。**
- 修法就是專案裡既有的「`mkvault()` 上一層當專案根」。
- PITFALL 行帶 `[出處:]`、`[根因:]`、`[repro:]`,必有欄位齊全,`[觸發:]`、`[不適用:]` 的寫法也與鄰行一致(file: `docs/lumos-toolchain-knowledge/Systems/測試執行器.md:41`)。
- 「要自訂資料夾名時在上兩層底下另開一個」對得上既有的 `_mk_spec_gate_repo(mkvault().parent.parent / name)`(file: `scripts/test_lumos.py:88423`、`:88780` 起一串)。
- 帳本檔與簽章基準的更新沿用既有格式。

## PITFALL 事實核對
- **層級正確**:`mkvault()` 回傳 `mkdtemp()/"kg"`(file: `scripts/test_lumos.py` 的 `mkvault`,約第 298 行),所以上一層是私有資料夾,上兩層是暫存夾。
- **「共用」的範圍**:指的是同一個程序(同一片)的暫存根,由 `_isolate_environment` 設定。
- **根因**:與程式一致。
- **順序**:測試依名字排序執行(`sorted(globals().items())`),`t_run_cmd_lumos_token` 排在 `t_spec_freeze_rejects_bad_path` 前面,方向吻合。

## 固定席節點
- **測試假綠形態**(還原翻紅釘要配前置斷言):沒被破壞。這次沒有新增或改動任何釘子與斷言,只改假專案放在哪裡。
- **授權與歸屬**(兩條):沒被破壞。沒碰 `_VENDORED_TOOLKIT`、檔頭或任何被複製的檔案。
- **lumos-cli-read**(search 排除 superseded)與 **design-loop**(處置閘第五步):沒被破壞。`scripts/lumos` 沒改。
- **arch-alignment-lens、測試執行器、test-quality-handbook**:沒被破壞。執行器入口的程式沒動,測試執行器只多了一行 PITFALL(見 F1)。
- **回頭重讀指紋計劃(★RISK★)及其餘只列名的節點**:它們牽連的只是 `scripts/test_lumos.py` 這支檔,這次只改一支測試的資料夾,沒碰它們管的行為。只列名的那些我沒有逐篇打開。

這次沒有跑任何測試,也沒有建臨時目錄,所以沒有東西要清。

不對齊共 1 條,其中 major 0 條。
