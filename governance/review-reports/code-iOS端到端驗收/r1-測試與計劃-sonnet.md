severity: major

我自己造壞 7 處(只複製 `scripts/` 到臨時目錄,每次只跑一支),7 處對應的測試全部照綠。另做一次必紅的對照改壞,`t_ios_e2e_platform_switch` 有翻紅,所以跑的確實是改過的複本。另外,S11/S16 寫的「中斷記成沒判完」在專案有截圖時不成立。

### F1 有截圖的專案中斷後記成「沒過」,不是 S11/S16 寫的「沒判完」
severity: major
blocking: yes

中斷發生在第一支流程途中時,截圖沒跑到,會判成 `fail`,整版結果跟著是 `fail`,紀錄與總表都寫「沒過」。S11 的測試用的是沒有 `visual` 的專案,所以測不到。

S16 的真跑輸出第 4 段本身就是「iOS 端到端驗收:沒過」,跟 S16「依序給出通過、沒過、擋下、沒判完」對不上,計劃卻把它當成手動驗收的證據。

依 diff,整套判定會直接寫入 `rec["runs"] = runs`,所以中斷的結果會蓋掉同一指紋先前的紀錄。這一點是讀出來的,沒有另外重現。判定邏輯是沿用 Android 的,要改的是判定,還是條款與測試,需要作者決定。

引句:「✗ 截圖 home_visual:沒有比對結果(這個畫面沒跑到)」
file: `governance/review-reports/iOS端到端驗收/s16-真跑輸出.txt:59`(另見 `docs/lumos-toolchain-knowledge/Projects/iOS端到端驗收_計劃.md:177`、`scripts/lumos_tests/test_ios_e2e.py:550`)
依據: repro: 在複本的 `test_ios_e2e.py` 尾端加一支測試(`_ie_env(td, files=_ie_visual_files(), visual=["home_visual"], simulator="iPhone 17")`,放 `maestro_sleep`,流程途中送 SIGTERM),再跑 `python3.14 scripts/test_lumos.py -k t_zz_seat_interrupt_with_visual`
```
驗收被中斷:寫下「中斷」、交給 judge 記成沒判完
iOS 端到端驗收:沒過
  ? 這次驗收被中斷
  ? UI 流程 .maestro/login.yaml:這支 flow 沒跑到
  ✗ 截圖 home_visual:沒有比對結果(這個畫面沒跑到)
rc 2 result fail
  ✗ seat: 中斷記成沒判完
```

### F2 裝上後讀雜湊用哪一台模擬器,沒有測試守著
severity: major
blocking: yes

假的 `get_app_container` 只看識別碼,完全不看 UDID。把 `scripts/templates/ios-e2e-run.sh` 的 `installed_sha` 裡 `udid` 改成 `"booted"`,開著多台時三份雜湊可能讀到別台的 App,測試照綠。被保護的是 S8 與 S22 的身分比對。

引句:「if a[3] != "dev.lab.probe" or not os.path.isdir(inst):」
file: `scripts/lumos_tests/test_ios_e2e.py:55`
依據: repro: 改 `simctl("get_app_container", udid, …)` 為 `simctl("get_app_container", "booted", …)`,分別跑兩支
```
m1 t_ios_e2e_app_identity rc=0 12 passed, 0 failed
m1 t_ios_e2e_pick_simulator_ok rc=0 5 passed, 0 failed
```

### F3 「全部跑完再讀」挪到截圖之前,測試照綠
severity: major
blocking: yes

假工具的 `swap_after` 只在跑 Maestro 流程時換 App,沒有「截圖階段被換掉」的案例。把讀 `installed_sha256_after` 那行移到截圖迴圈前面,截圖期間重裝或換掉 App 就抓不到。S8 寫的是「跑到一半被換掉」,計劃〈做法〉寫的是「全部跑完再讀的」。

引句:「st.data["apk"]["installed_sha256_after"] = installed_sha(udid, e2e["bundle_id"])」
file: `scripts/templates/ios-e2e-run.sh:513`
依據: repro: 把該行移到 `for v in screens_to_run(cfg)` 迴圈之前,分別跑兩支
```
m4 t_ios_e2e_app_identity rc=0 12 passed, 0 failed
m4 t_ios_e2e_run_pass rc=0 8 passed, 0 failed
```

### F4 換平台只測了 Android 換 iOS 一個方向
severity: major
blocking: yes

S23 與〈做法〉寫的是兩端「平台不同」就擋。把條件改成只擋 android→ios,iOS 專案改回 Android 就不再走「換了平台」這條,測試照綠。

引句:「swap(root, _ie_cfg(), "to ios")」
file: `scripts/lumos_tests/test_ios_e2e.py:978`(被改的是 `scripts/lumos:65628`)
依據: repro: 條件改成 `_e2e_platform(base_e2e) == "android" and _e2e_platform(e2e) == "ios"`,跑該支
```
m2 t_ios_e2e_platform_switch rc=0 9 passed, 0 failed
```

### F5 巢狀的點開頭資料夾沒有「仍要擋」的案例
severity: major
blocking: yes

計劃只豁免「第一段以 `.` 開頭」的檔。把判斷放寬成任一段以點開頭(例如 `Shared/.config/x.json` 就此放行),S15、S25 兩支都照綠。S25 的案例全是根層的點開頭路徑,缺 `Shared/.x/y` 要擋的反向案例。

引句:「("說明與點開頭", {}, {"README.md": "r2\n", "Notes/x.MARKDOWN": "r\n",」
file: `scripts/lumos_tests/test_ios_e2e.py:848`(被改的是 `scripts/lumos:65399`)
依據: repro: `not f.startswith(".")` 改成 `not any(s.startswith(".") for s in f.split("/"))`,分別跑兩支
```
m3 t_ios_e2e_gate_uncovered_blocks rc=0 16 passed, 0 failed
m3 t_ios_e2e_gate_uncovered_skips rc=0 6 passed, 0 failed
```

### F6 沒有測試確認跑的期間鎖一直拿著
severity: minor
blocking: no

在 `lock = take_lock(udid)` 後面馬上 `drop_lock(lock)`,三支照綠。S9 的案例只驗「看到別人的鎖會擋」。這個改法偏人工,所以我列 minor。

引句:「check("S9 同一台有另一次驗收在跑 → 擋下", _ie_blocked_before_build(root, fake, r, "另一次驗收在跑"), r.stdout + r.stderr)」
file: `scripts/lumos_tests/test_ios_e2e.py:481`
依據: repro: 加上那一行後跑 pick_simulator_refused、run_pass、interrupt
```
11 passed / 8 passed / 4 passed,皆 0 failed
```

### F7 S24 的測試沒有真的跑 git push 掛鉤
severity: minor
blocking: no

它跑的是 `code-loop check`,再把掛鉤原文裡含「逃生路依上面」的那一行接上去。在掛鉤別的行加一句 `echo "Android 端到端驗收 …"`,測試照綠。目前掛鉤沒有別的 Android 字樣,所以我列 minor。

引句:「shown = re.sub(r"\s+", " ", out + esc)」
file: `scripts/lumos_tests/test_ios_e2e.py:761`
依據: repro: 在逃生路那行之前加一行含「Android 端到端驗收」的 echo,跑該支
```
m5 t_ios_e2e_push_hook_wording rc=0 4 passed, 0 failed
```

### F8 「Android 那條 git 寫法不動」沒有測試守
severity: minor
blocking: no

把 `subs` 改成不分平台一律帶 `--ignore-submodules=none`,Android 的子模組判定行為會改變,`t_ios_e2e_android_unchanged` 照綠。S4 列的是設定檢查、指紋與訊息,沒有明列這項。

引句:「check("S4 判定結果不多帶平台欄", d["status"] == "blocked" and "platform" not in d, str(d)[:300])」
file: `scripts/lumos_tests/test_ios_e2e.py:270`
依據: repro: `subs = ["--ignore-submodules=none"]` 後跑該支
```
m6 t_ios_e2e_android_unchanged rc=0 5 passed, 0 failed
```

### F9 簽章說明寫 25 支測試,實際 24 支
severity: minor
blocking: no

`grep -c "^def t_ios"` 得 24,規格閘留痕列的也是 24 支。

引句:「iOS 端到端驗收:新增一支測試分檔(25 支測試)」
file: `governance/anchors/scripts/lumos_tests/test_016_android_e2e.py.json:5`
依據: file: `scripts/lumos_tests/test_ios_e2e.py:1`

### F10 android-e2e-acceptance 的職責句插壞了
severity: minor
blocking: no

「判定、紀錄…照 platform 分」整句插在原本的列舉中間,後面接「、android-e2e waive 放行與 AI 放行待看的通知」,讀起來變成 waive 是「照 platform 分」的對象,或不知道歸誰負責。

引句:「照 e2e 段的 platform 分、android-e2e waive 放行與 AI 放行待看的通知」
file: `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:6`
依據: file: `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:6`

## 條款逐條結論
標「讀」的是讀測試得出,沒有另外改壞。
- S1 驗到(讀)。
- S2 驗到,各鍵都有案例(讀)。
- S3 驗到,含推送前與最外層不受影響(讀)。
- S4 指紋是寫死的字面、訊息與紀錄欄位有驗;Android 子模組寫法見 F8。
- S5 驗到,含腳本轉印(讀)。
- S6 大致驗到;所有 iOS 案例都只有一支流程、一張截圖,「每支」是靠判定那邊擋。
- S7 驗到(讀)。
- S8 有缺口,見 F2、F3。
- S9 擋下的幾種有驗;持鎖見 F6。
- S10 驗到(讀)。
- S11 條款與有截圖時的行為不符,見 F1。
- S12 驗到(讀)。
- S13 兩個方向都有(讀)。
- S14 驗到(讀)。
- S15 主要案例有驗;點開頭邊界見 F5。
- S16 手動條款,附的輸出第 4 段是「沒過」不是「沒判完」,見 F1。
- S17 驗到(讀)。
- S18 驗到(讀)。
- S19 驗到(讀)。
- S20 驗到(讀)。
- S21 驗到(讀)。
- S22 安裝、流程、截圖有驗;裝上後讀取那一台見 F2。
- S23 只有單向,見 F4。
- S24 沒跑掛鉤,見 F7。
- S25 驗到列出的案例;反向邊界見 F5。
- S26 驗到(讀)。

〈預期值表〉各列在 `test_ios_e2e.py` 大致找得到同樣的預期。例外是 S11 那一列「紀錄是沒判完」,只在沒有截圖時成立。〈依據來源〉引用的站內筆記我抽查到的都在,外部網址沒有查。〈做法〉的共用函式清單與測試的 `_IE_SHARED` 一致。

## 固定席判定
派工附的 LUMOS-LENS 說這次沒有固定席節點。以下是我自己對改到的三篇筆記的判定:
- `Systems/android-e2e-acceptance`:Android 的指紋、紀錄欄位與訊息有測試守,沒看到破壞它宣稱的行為;職責句見 F10。本機總表那行已改成分平台。
- `Systems/codex-harness`:只改開場掛鉤提醒行的字樣,不影響它宣稱的行為。
- `Systems/ios-e2e-acceptance`:「三份雜湊」與「挑機」那幾條的守衛有 F2、F3 的缺口。

證據包的 `pitfalls-stack` 六題是棧別提問,沒有指到具體位置,上面的發現沒有引用它們。

派工詞提到的 `.warming` 鎖,我在快取目錄裡沒看到,沒有動任何東西。我只刪了自己的臨時目錄,以及自己兩次紅燈測試留下的兩個 `gctl-run-*`。repo 裡沒有改檔。

總結:最高嚴重度為 major,需要處理的是 F1 到 F5。
