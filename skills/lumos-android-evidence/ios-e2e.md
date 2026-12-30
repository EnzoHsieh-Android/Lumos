# iOS 端到端驗收:在模擬器上跑操作流程與截圖

白話:改了 iOS App 的畫面或功能,推送前要有一份「這一版在模擬器上走過操作流程、比對過截圖」的紀錄,沒有就擋。判過不過、怎麼記、怎麼放行、怎麼按功能挑著跑,規則跟 Android 同一套(指令名也共用,叫 `lumos android-e2e`);這一頁只講 iOS 不一樣的地方。規則單源在 [[Projects/iOS端到端驗收_計劃]]。

專案的 `.lumos/macrobench.json` 有 `e2e` 段、而且寫 `"platform": "ios"` 才適用。設定、流程檔與紀錄放 git 根,指令也在 git 根跑。

## 範圍

- 驗:操作流程(Maestro)、截圖比對。模擬器就算數。
- 不驗:記憶體與效能。那兩樣要實體 iPhone,設定裡寫了相關的鍵會被擋。
- 一個 repo 同時有 Android 與 iOS 兩個 App 時,只能驗其中一個。
- 在 iOS 上沒有效果的 Maestro 指令(例如開關飛航模式)會直接通過;流程後面要接一個看得出效果的檢查,不然是假通過。

## 平常怎麼跑

| 你在做的事 | 跑 |
|---|---|
| 開發中改了某個功能 | `sh scripts/templates/ios-e2e-run.sh --changed`;知道是哪個就 `--feature <功能>` 或 `--case <功能.情境>` |
| 只驗模擬器與工具 | `sh scripts/templates/ios-e2e-run.sh --preflight`;工作目錄有改動時加挑法,例如 `--preflight --changed` |
| 準備推送 | 先提交,再 `lumos android-e2e check` 看會不會擋(`status` 是 `ci` 等於沒判,清掉環境裡的 `CI`、`GITHUB_ACTIONS` 再跑);照它印的跑,要整套就不帶挑法 `sh scripts/templates/ios-e2e-run.sh` |
| 回頭看驗過什麼 | `lumos android-e2e history` |

- 沒有 `--no-perf`、`--no-memory`:iOS 沒有那兩塊。
- 腳本不開關模擬器。沒開時它會印一行可以照抄的 `xcrun simctl boot`,照跑再重來。
- 開著好幾台時,用 `e2e.simulator` 的名字挑;同名的開了兩台,用環境變數指定:`LUMOS_E2E_SIMULATOR=<UDID> sh scripts/templates/ios-e2e-run.sh`。
- 要 Maestro 2.12 以上:更舊的在 Xcode 27 的模擬器上開不起 App。缺工具或要升級時,先列出工具名稱、來源、版本、會改到什麼,人同意才裝;沒同意就明記「未驗+原因」。
- 跑完把它印的紀錄檔 `git add` 提交(`.lumos/e2e-records/`)。
- 新增功能或使用情境:寫驗收句、宣告單向門、補 `features` 對照表的做法跟 Android 相同,見 `SKILL.md`〈新增功能或使用情境時一起補〉;不同的只有要跑的東西:情境裡列 `flows` 與 `visual`,不列 `macrobench` 與 `stability`(寫了會擋)。
- 一次驗收裡只要看過紅(含第一次沒過、正在重跑),同一版先前的通過當下就作廢,中途關掉也一樣,要重跑到過;還沒看到紅就被中斷才留著。
- 紅了先看終端在那支流程後面印的「現場」(逐步記錄、失敗截圖)與「閃退紀錄」(Maestro 自己收的那一份)。

## 設定

```json
{
  "e2e": {
    "platform": "ios",
    "bundle_id": "com.example.app",
    "app": "build/dd/Build/Products/Debug-iphonesimulator/Example.app",
    "build": "xcodebuild -project Example.xcodeproj -scheme Example -configuration Debug -destination 'generic/platform=iOS Simulator' -derivedDataPath build/dd build",
    "simulator": "iPhone 17",
    "app_dirs": ["Example", "Packages/Pay", "Example.xcodeproj"],
    "exclude": ["Example/ExampleTests"],
    "non_app_dirs": ["ExampleUITests", "docs", "governance", "scripts"],
    "flows": [".maestro/login.yaml"],
    "visual": ["home_visual"],
    "visual_threshold": 99.5
  }
}
```

- `simulator` 有 `visual` 時必填:基準圖跟機型綁在一起。
- `build` 要用 `-derivedDataPath` 把產物放在專案裡被 git 忽略的地方。目的地寫 `generic/platform=iOS Simulator`,不要寫死機型,不然會跟腳本挑到的那台對不上。
- `app` 要指到被 git 忽略的建置產物:**腳本每次建置前會先刪掉它**,免得這次其實沒建出來、卻拿上次的舊 App 去驗。沒被忽略、底下有進版控的檔、或路徑經過捷徑就不開跑。
- `build` 接了管線(例如接 `xcbeautify`)時,前面加 `set -o pipefail;`,不然建置失敗會被吃掉;忘了加也不會驗到舊的 App,只是訊息會說「建完找不到 App」或「不是完整的 App」,看不到真正的建置錯誤。
- **`app` 直接指到 Xcode 產出的位置,不要讓 `build` 自己把 App 複製到別處**:編譯失敗時,複製的會是上次那份,腳本分不出來。一定要複製的話,用 `&&` 串、不接管線,前一步失敗就不會複製:`xcodebuild … build && rm -rf build/dist && mkdir -p build/dist && ditto build/dd/Build/Products/Debug-iphonesimulator/Example.app build/dist/Example.app`。
- 流程與截圖流程開頭的 `appId` 要跟 `bundle_id` 一樣,不一樣不開跑;流程中途要開別的 App,寫在那一步 `launchApp` 的 `appId`。
- 不收 Android 的鍵:`package` 改寫 `bundle_id`,`apk` 改寫 `app`,`adb_serial` 改用上面的環境變數。
- **測試資料夾要自己寫進 `exclude`**:不會照名字自動略過(有專案把 App 自己的程式放在叫 `UITests` 的資料夾)。設定檢查會提醒看起來像測試的資料夾;不寫的話,只改測試也要重驗。
- **每個檔都要歸類**:改到的檔不在 `app_dirs`、也不在 `non_app_dirs`,推送時會擋。整條路徑開頭就是點的(`.github/` 這類)與 `.md` 不用列。有兩種刪除不出聲,要自己記得重驗:直接放在專案根的檔被刪掉、整個沒列過的根層資料夾被刪掉。
- **`non_app_dirs` 的一項只管到下一個 Swift 套件為止**:寫 `Packages` 不會免除 `Packages/Pay`(它有自己的 `Package.swift`),要列 `Packages/Pay`。子模組也要列它自己。
- 同一個 Xcode 專案裡的多個目標分不出來,寫太大會漏驗;`non_app_dirs` 只寫確定不進 App 的測試與工具資料夾。
- 改完設定跑 `lumos macrobench --check-config`,回 0 才算寫對。

## 第一次接入

1. 在專案根跑 `lumos update`,執行腳本會放進 `scripts/templates/`;已經有 `scripts/templates/ios-e2e-run.sh` 就跳過。接著忽略產物,`.gitignore` 加這兩行:

   ```
   .lumos/artifacts/
   build/
   ```

2. 開一台模擬器,把 App 建出來、裝上去(後面寫流程與錄圖都要有 App):

   ```
   xcrun simctl list devices available
   xcrun simctl boot 'iPhone 17'
   xcodebuild -project Example.xcodeproj -scheme Example -configuration Debug -destination 'generic/platform=iOS Simulator' -derivedDataPath build/dd build
   xcrun simctl install booted build/dd/Build/Products/Debug-iphonesimulator/Example.app
   ```

3. 寫至少一支操作流程,放 `.maestro/`,要有檢查(例如 `assertVisible`),單獨跑過一次:

   ```
   maestro test .maestro/login.yaml
   ```

4. 要比對截圖的話,裝截圖工具包(`maestro-visual-toolkit`,使用者自己的 git repo;這台機器的 `~/harness/` 底下沒有就先問使用者要來源,不要自己找替代品)、複製它的流程範本改成要驗的畫面;基準圖等人看過畫面點頭之後才錄,代理不自己錄:

   ```
   ~/harness/maestro-visual-toolkit/install.sh --platform ios --device <UDID> --app-id com.example.app
   cp ~/harness/maestro-visual-toolkit/templates/flow.yaml.tmpl .maestro/home_visual.yaml
   .maestro/visual-record.sh home_visual
   ```

5. 寫設定。用下面這行列出專案根那一層,每一項分進 `app_dirs` 或 `non_app_dirs`;`docs`、`governance`、`scripts` 三個先放 `non_app_dirs`(`scripts` 裡有建置會用到的腳本時,改成只列 lumos 那幾項):

   ```
   git ls-tree --name-only HEAD
   lumos macrobench --check-config
   ```

6. 提交以上全部:有沒提交的檔時,執行腳本不開跑。
7. 整套跑一次,把紀錄提交,再推送:

   ```
   sh scripts/templates/ios-e2e-run.sh
   git add .lumos/e2e-records
   ```

   設定合進主線之前,推送不會要求驗收。

## 推送前被擋下

照訊息跑它印的那一行,跑完提交紀錄再推。有兩種重跑解不開:

- **「驗收設定沒涵蓋」**:照訊息列的資料夾歸類。會進 App 的加進 `app_dirs`(要重新驗收),不進 App 的加進 `non_app_dirs`(不用重新驗收)。進不進 App 拿不準就當作會進。
- **「換了平台」**:主線的設定是 Android、這個分支改成 iOS(或反過來)時會擋一次。確定要換,由人決定那一次用訊息印的環境變數關掉。
