severity: minor

## F1 iOS 專案在認出平台之前就被擋下時,訊息仍講 Android 與實機

severity: minor

blocking: no

- **哪個輸入**:主線的驗收設定是合格的 iOS,分支提交把 `.lumos/macrobench.json` 改成壞的 JSON(多一個逗號),然後跑 `code-loop check`,走的就是推送那條路。
- **走到哪**:`_e2e_gate_uses` 讀到 `perr` 就直接擋下,這時 `seen["platform"]` 還沒寫,也不會再看主線。所以 `_e2e_gate_evaluate` 不帶 `platform`,`_e2e_word(None, …)` 落到 Android。
- **壞在哪**:純 iOS 專案看到「Android 端到端驗收」和「實機驗收紀錄」。這跟計劃寫的「那一版沒有設定時看主線的」與 S14/S24「不出現 Android、實機」不一致。
- **同一成因**:`seen` 寫入之前的其他擋下(例如判定逾時或內部出錯)也一樣。這幾種我只讀了程式,沒有實跑。
- **不受影響**:擋或不擋的結果是對的,只有字錯。

引句:「seen(字典)記下這次看到的平台,給印訊息用:被推送提交有 e2e 段就照它,沒有就照主線或上一版的。」

file: `scripts/lumos:65571`

依據: repro: 臨時小 repo。main 放合格的 iOS 設定,feat 分支提交壞 JSON,跑 `python3.14 scripts/lumos code-loop check --repo <dir> --branch feat`

```
擋下:Android 端到端驗收——被推送提交的 macrobench.json 3d735f90 的 .lumos/macrobench.json 讀不懂(不是合格的 UTF-8 JSON 物件)
在意的原因:這一版的 App 程式或驗收素材跟主線分岔點不一樣,推上去之前要有一份通過(或有人放行)的實機驗收紀錄。
接下來:
  這一次整道先關掉(會留帳):LUMOS_SKIP_ANDROID_E2E=1 git push
```

## F2 刪掉專案根那一層的檔,既不要求重驗也不擋

severity: minor

blocking: no

- **哪個輸入**:iOS 設定 `app_dirs: [App]`,分支只刪掉根層的 `Base.xcconfig`。`Podfile.lock` 這類根層檔同理。
- **走到哪**:`_e2e_gate_uncovered_ios` 最後那行 `f.partition("/")[0] in tree[0]`,根層檔刪掉後自己就是第一段,不在樹裡,所以被丟掉。它也不在指紋範圍,結果是 `not-required`。
- **壞在哪**:修改同一支檔會被擋,刪掉它卻放過。相依版本或建置設定因此改變時,不會要求重驗。
- **⚠ 這是作者寫明的設計**:計劃〈推送前〉寫「找得到、而且不是專案根」才擋,註解也寫了。理由是「不存在的資料夾寫不進 `app_dirs`」,但計劃自己的 S15 又把根層 `Podfile.lock` 列為會改變 App 的檔。要不要收緊由作者裁;若照舊,建議在使用說明點明這個缺口。

引句:「# 刪掉的檔:第一層資料夾不在了=上層一層都沒留下;根層的檔刪掉也走這裡(沒有上層資料夾)。還在的檔,第一層一定在樹裡」

file: `scripts/lumos:65389`(函式 `_e2e_gate_uncovered_ios`)

依據: repro: 臨時小 repo,base 有 `Base.xcconfig` 與 `Podfile.lock`,feat 刪 `Base.xcconfig`,跑 `python3.14 scripts/lumos android-e2e check --repo <dir>`

```
== delroot 0 {"status": "not-required", "reason": "App 程式、驗收素材與驗收設定都跟分岔點一樣", "fp": "4c0f8592…", "platform": "ios"}
```

## 固定席與圖譜

這次派工沒有附固定席節點(鏡頭計算超時),所以沒有逐條判定可答。我另外 grep 了 `Systems/android-e2e-acceptance` 的 ★ 合約行與 `RULE:` 行,沒有看到命中。那篇的其他內容與其他受波及節點,我沒有逐條核對。

## 沒寫 platform 的 Android 專案

我逐段對 diff 讀過,沒找到超出計劃例外清單的行為改變(沒跑既有測試):

- 指紋算法 `_e2e_cfg_core` 沒動。
- 預設排除、推送前的 git diff 參數、紀錄欄位、總表位置都跟原本一樣。
- 擋下訊息照平台取字後拼出來跟原字串相同。
- 有變的字只有幾處共用標題與站錯資料夾訊息,都在例外清單內。

## 實跑過而且行為符合的

- 沒列到的新資料夾與根層檔會以 `uncovered-file` 擋下。
- Android 換成 iOS 會擋下並說換了平台。
- 刪掉整個根層資料夾、刪掉 `non_app_dirs` 底下的整個套件,都不擋,跟計劃寫的一致。

## 工具清單表態與角色卡

- **棧別表態**:派工詞沒附全文,我從治理帳 `docs/.ledger/governance/20261226T215827804291Z-2a3a47ec.jsonl` 讀。主程式這側沒看到跟表態相反的地方:
  - 新的整棵樹查詢有帶剩餘時限。
  - 總表寫入仍先過 `_repo_path_unsafe`。
  - `infra-shared`、`infra-signal`、`infra-pid`、`infra-portable` 講的是執行腳本。我只讀了腳本,沒實跑,「Linux 上測試也能跑」這句沒有驗。
- **be-api-compat**:`platform` 與 `device` 只有 iOS 紀錄會多寫,Android 紀錄的欄位沒變。舊版 lumos 讀到 iOS 設定會因缺 `apk` 判不合格,不會誤放行。
- **be-authz**:沒有新端點,不適用。
- **併發類題目**:照派工詞判範圍外。

臨時目錄 `/tmp/lumos-seat-work/code-iOS端到端驗收/正確性-sonnet` 已刪。repo 沒有改動。

總結:沒有找到會讓改了的 App 程式在一般情況下漏擋或走不通的洞,兩條發現最高為 minor。
