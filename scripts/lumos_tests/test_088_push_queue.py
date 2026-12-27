# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_088_push_queue:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 代碼審 r4 邊界席的固定語料:15 個公開專案真實 CI 檔最小節錄,加 12 列負例、正例與合成例;修補前後都跑,斷言人工判定 ──
# 每列:(來源, CI 檔名, 節錄, 人工判定, 預期印 A1, 註解)。人工判定 True=CI 真的會叫起 Android Lint、False=不會、None=判不了。
# 預期跟人工判定不一致的列是天花板,斷言的是現行行為並標「已知判錯」,不假裝判對。節錄抓自 2026-11-06 各專案預設分支。
_ANDROID_CI_CORPUS = (
    ("android/nowinandroid", ".github/workflows/Build.yaml",
     "jobs:\n  test_and_apk:\n    steps:\n      - name: Setup Gradle\n        uses: gradle/actions/setup-gradle@v4\n"
     "      - name: Check lint\n        run: ./gradlew :app:lintProdRelease :app-nia-catalog:lintRelease :lint:lint\n",
     True, False, "lint 任務名"),
    ("android/architecture-samples", ".github/workflows/build_test.yaml",
     "jobs:\n  build:\n    steps:\n      - uses: actions/setup-java@v4\n        with:\n          cache: 'gradle'\n"
     "      - uses: gradle/actions/setup-gradle@v4\n      - uses: reactivecircus/android-emulator-runner@v2\n        with:\n"
     "          script: ./gradlew :app:connectedCheck --stacktrace\n",
     False, True, "只有 connectedCheck(儀器測試,不帶 lint)"),
    ("thunderbird/thunderbird-android", ".github/workflows/quality-checks.yml",
     "jobs:\n  quality-lint:\n    steps:\n      - name: Running Android lint\n        run: ./gradlew lint\n",
     True, False, "./gradlew lint"),
    ("TeamNewPipe/NewPipe", ".github/workflows/ci.yml",
     "jobs:\n  build-and-test-jvm:\n    steps:\n      - name: Build debug APK and run jvm tests\n"
     "        run: ./gradlew assembleContinuous lintContinuous testDebugUnitTest --stacktrace -DskipFormatKtlint\n",
     True, False, "lint<變體> lintContinuous"),
    ("element-hq/element-android", ".github/workflows/quality.yml",
     "jobs:\n  lint:\n    steps:\n      - name: Run ktlint\n        run: |\n"
     "          ./gradlew ktlintCheck $CI_GRADLE_ARG_PROPERTIES --continue\n      - name: Run lint\n        run: |\n"
     "          ./gradlew vector-app:lintGplayRelease $CI_GRADLE_ARG_PROPERTIES\n",
     True, False, "模組前綴的 lint<變體>"),
    ("signalapp/Signal-Android", ".github/workflows/android.yml",
     "jobs:\n  build:\n    steps:\n      - uses: gradle/actions/setup-gradle@v6\n"
     "      - run: ./gradlew ${{ github.event_name == 'pull_request' && 'ciRemote' || 'qaRemote' }}\n",
     True, True, "已知判錯(天花板):ciRemote 在根 build.gradle.kts 依賴 :Signal-Android:lintPlayProdDebug,聚合任務看不到"),
    ("owncloud/android", ".github/workflows/detekt.yml",
     "jobs:\n  detekt:\n    steps:\n      - run: ./gradlew detekt\n  unit:\n    steps:\n"
     "      - run: ./gradlew testDebugUnitTest testMdmDebugUnitTest --continue\n",
     False, True, "只有 detekt 與單元測試"),
    ("android/compose-samples", ".github/workflows/build-sample.yml",
     "jobs:\n  build:\n    steps:\n      - name: Check lint\n        run: ./gradlew lintDebug --stacktrace\n",
     True, False, "lintDebug"),
    ("android/sunflower", ".github/workflows/android.yml",
     "jobs:\n  build:\n    steps:\n      - run: .github/scripts/gradlew_recursive.sh assembleDebug\n"
     "#        run: ./gradlew pixel2api27DebugAndroidTest --info\n",
     False, True, "只有 assembleDebug(註解掉的那行不算)"),
    ("fdroid/fdroidclient(GitLab)", ".gitlab-ci.yml",
     "stages:\n  - lint\n  - test\napp lint:\n  stage: lint\n  script:\n    - ./gradlew :app:lint :app:ktfmtCheck\n",
     True, False, ":app:lint"),
    ("AuroraOSS/AuroraStore(GitLab)", ".gitlab-ci.yml",
     "stages:\n- build\n- lint\nbuild:\n  stage: build\n  script:\n    - './gradlew assembleVanillaDebug'\n"
     "lintChecks:\n  stage: lint\n  script:\n    - './gradlew ktlintCheck'\n",
     False, False, "已知判錯(天花板):stage 名叫 lint,底下只跑 ktlintCheck"),
    ("bitrise-io/sample-apps-android-sdk22", "bitrise.yml",
     "workflows:\n  primary:\n    steps:\n    - script:\n        title: gradlew\n        inputs:\n        - content: |\n"
     "            bash ./gradlew assemble\n    - script:\n        title: gradle assemble & move to DEPLOY dir\n",
     False, True, "只有 assemble"),
    ("nickbutcher/plaid(CircleCI)", ".circleci/config.yml",
     "jobs:\n  build:\n    steps:\n      - run:\n          name: Check and assemble\n"
     "          command: ./gradlew check assemble assembleAndroidTest --stacktrace\n",
     True, False, "./gradlew check"),
    ("microsoft/appcenter-sampleapp-android(Azure)", "azure-pipelines.yml",
     "steps:\n- task: Gradle@2\n  inputs:\n    gradleWrapperFile: '$(Build.Repository.LocalPath)/gradlew'\n"
     "    tasks: 'clean build test assembleRelease assembleDebug assembleAndroidTest'\n",
     True, False, "Azure Gradle 任務的 tasks: 欄位帶 build(r4 修)"),
    ("wireapp/wire-android(Jenkinsfile)", "Jenkinsfile",
     "pipeline {\n  stages {\n    stage('Trigger') {\n      steps {\n        script {\n"
     "          build job: 'android_reloaded_critical_flows', parameters: [string(name: 'TAGS', value: '@CriticalFlows')]\n"
     "        }\n      }\n    }\n  }\n}\n",
     None, True, "判不了:gradle 命令在共用函式庫,現行照印"),
    ("負例:needs: build 加 cache: gradle", ".github/workflows/ci.yml",
     "jobs:\n  build:\n    steps:\n      - uses: actions/setup-java@v4\n        with:\n          cache: gradle\n"
     "      - run: ./gradlew assembleDebug\n  release:\n    needs: build\n    steps:\n      - run: echo done\n",
     False, True, "needs: 是 job 依賴"),
    ("負例:GitLab stage: build 加 cache gradle", ".gitlab-ci.yml",
     "stages: [build]\nassemble:\n  stage: build\n  cache:\n    key: gradle\n  script:\n    - ./gradlew assemble\n",
     False, True, "stage 名不是任務"),
    ("負例:只有基準線檔與 lint {} 區塊", None, None, False, True, "範本第 1、2 步的痕跡,沒有 CI"),
    ("負例:npm run lint 加 assembleRelease", ".github/workflows/web.yml",
     "jobs:\n  a:\n    steps:\n      - run: npm run lint\n      - run: ./gradlew assembleRelease\n",
     False, False, "已知判錯(天花板):別的工具的 lint 字樣也算跡象"),
    ("負例:ktlintCheck detekt assembleDebug", ".github/workflows/ci.yml",
     "jobs:\n  a:\n    steps:\n      - run: ./gradlew ktlintCheck detekt assembleDebug\n",
     False, True, "都不是 Android Lint"),
    ("負例:Bitrise android-build", "bitrise.yml",
     "workflows:\n  primary:\n    steps:\n    - android-build@1:\n        inputs:\n        - variant: debug\n",
     False, True, "android-build 不是 android-lint"),
    ("負例:沒有任何 CI", None, "", False, True, "沒有 CI 設定檔"),
    ("正例:lintDebug", ".github/workflows/ci.yml", "jobs:\n  a:\n    steps:\n      - run: ./gradlew lintDebug\n",
     True, False, "lint<變體>"),
    ("正例:./gradlew check", ".github/workflows/ci.yml", "jobs:\n  a:\n    steps:\n      - run: ./gradlew check\n",
     True, False, "check 帶 lint"),
    ("正例:Jenkinsfile lintRelease", "Jenkinsfile", "pipeline {\n  stages {\n    stage('L') { steps { sh './gradlew lintRelease' } }\n  }\n}\n",
     True, False, "Jenkinsfile 的 sh"),
    ("正例:Jenkinsfile clean build", "Jenkinsfile", "node {\n  sh './gradlew clean build'\n}\n",
     True, False, "build 帶 check 帶 lint"),
    ("合成例:CircleCI gradle orb(orb 文件的寫法)", ".circleci/config.yml",
     "orbs:\n  gradle: circleci/gradle@3\nworkflows:\n  checkout-build-test:\n    jobs:\n      - gradle/run:\n          command: build\n",
     True, True, "command 是 CircleCI run 的通用欄位、不收(代碼審 r5),orb 的 command: build 會多印"),
)


def t_lint_android_ci_corpus():
    """[[Projects/Android現成檢查接上CI與推送前_計劃]] S6:代碼審 r4 邊界席的固定語料(真實 CI 檔節錄加負例)一列一列跑 A1,
    斷言人工判定;天花板那幾列斷言現行行為並標成已知判錯。"""
    m = _lng_module()
    det = "detekt --input {LINT_FILES_CSV} --build-upon-default-config --config a.yml --report sarif:{LINT_SARIF_OUT}"
    import shutil as _sh
    for src, name, text, human, want_a1, note in _ANDROID_CI_CORPUS:
        root = Path(tempfile.mkdtemp(prefix="gctl-andcorp-"))
        try:
            build = 'plugins { id("com.android.application") }\n'
            if text is None:   # 只有基準線檔與 lint {} 區塊
                build += 'android {\n    lint {\n        baseline = file("lint-baseline.xml")\n    }\n}\n'
                (root / "app").mkdir()
                (root / "app" / "lint-baseline.xml").write_text("<issues/>\n", encoding="utf-8")
            (root / "build.gradle.kts").write_text(build, encoding="utf-8")
            if name:
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text, encoding="utf-8")
            adv = m._lint_android_ci_advisories({"kt": [det]}, root)
        finally:
            _sh.rmtree(root, ignore_errors=True)
        got = any(" A1:" in a for a in adv)
        right = human is not None and want_a1 == (not human)
        tag = "判對" if right else ("判不了" if human is None else "已知判錯(天花板)")
        check(f"r4 語料 {src}:預期{'印' if want_a1 else '不印'} A1({tag};{note})", got is want_a1, str(adv))
    print("  ✓ t_lint_android_ci_corpus")


def t_android_build_texts_build_root():
    """[[Projects/子資料夾裡的Gradle根_計劃]] S1、S2、S7:Android 偵測掃描帶 nested_roots=True 時層數從最近的建置根(直接放著設定檔的
    資料夾)起算、認每個建置根底下的版本目錄;不帶時跟原本一樣;提醒在 Gradle 專案放子資料夾時跟放 git 根相同;選指令那一處不跟著換。"""
    import os
    import tempfile
    m = _load_lumos()
    with tempfile.TemporaryDirectory() as _td:   # 認建置根那一支:設定檔要是一般檔(同名的具名管道、資料夾不算)
        os.mkfifo(os.path.join(_td, "settings.gradle"))
        os.mkdir(os.path.join(_td, "settings.gradle.kts"))
        check("S1 設定檔是具名管道或資料夾:不算建置根",
              not m._gradle_has_settings(_td, ["settings.gradle", "settings.gradle.kts"]))
        os.unlink(os.path.join(_td, "settings.gradle"))
        Path(_td, "settings.gradle").write_text("", encoding="utf-8")
        check("S1 設定檔是一般檔:算建置根;檔名不在名單裡的不算", m._gradle_has_settings(_td, ["settings.gradle"])
              and not m._gradle_has_settings(_td, ["build.gradle"]))

    def mk(files, links=None):
        root = Path(tempfile.mkdtemp(prefix="gctl-abt-"))
        marks = {}
        for i, rel in enumerate(files):
            fp = root / rel
            fp.parent.mkdir(parents=True, exist_ok=True)
            marks[rel] = f"mkq{i:04d}z"
            fp.write_text(f'[versions]\n{marks[rel]} = "1"\n' if rel.endswith(".toml") else f"val {marks[rel]} = 1\n", encoding="utf-8")
        for rel, target in (links or {}).items():
            fp = root / rel
            fp.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(target, fp)
        return root, marks

    def read(root, marks, **kw):
        texts = m._android_build_texts(root, **kw)
        return [rel for t in texts for rel, mk_ in marks.items() if mk_ in t]

    base = ["settings.gradle.kts", "build.gradle.kts", "app/build.gradle.kts", "gradle/libs.versions.toml"]
    root, marks = mk(base)
    got = read(root, marks, nested_roots=True)
    check("S1 git 根:讀到 4 支、順序是根的兩支、App、版本目錄", got == ["build.gradle.kts", "settings.gradle.kts", "app/build.gradle.kts",
                                                     "gradle/libs.versions.toml"], str(got))
    check("S1 git 根:開與不開讀到的檔與順序相同", got == read(root, marks), str(read(root, marks)))
    for pre in ("android/", "apps/mobile/android/"):
        root, marks = mk([pre + f for f in base])
        got = read(root, marks, nested_roots=True)
        check(f"S1 放在 {pre}:讀到 4 支,含版本目錄與 App 的建置檔", sorted(got) == sorted(pre + f for f in base), str(got))
        check(f"S1 放在 {pre}:順序照離建置根幾層、路徑", got == [pre + "build.gradle.kts", pre + "settings.gradle.kts",
                                                 pre + "app/build.gradle.kts", pre + "gradle/libs.versions.toml"], str(got))
    root, marks = mk(["android/settings.gradle.kts", "android/feature/search/impl/build.gradle.kts", "android/a/b/c/d/build.gradle.kts"])
    got = read(root, marks, nested_roots=True)
    check("S1 離建置根三層的模組讀得到", "android/feature/search/impl/build.gradle.kts" in got, str(got))
    check("S1 離建置根四層的模組讀不到", "android/a/b/c/d/build.gradle.kts" not in got, str(got))
    root, marks = mk(["a/b/c/d/settings.gradle.kts", "a/b/c/d/build.gradle.kts", "a/b/c/build.gradle.kts"])
    got = read(root, marks, nested_roots=True)
    check("S1 設定檔在掃描根往下第四層:到不了", got == ["a/b/c/build.gradle.kts"], str(got))
    rs = ["/".join(f"r{j}" for j in range(1, i + 1)) for i in range(1, 8)]
    root, marks = mk([f"{r}/{n}" for r in rs for n in ("settings.gradle.kts", "build.gradle.kts")])
    got = read(root, marks, nested_roots=True)
    check("S1 每層都有設定檔:讀到 r1 到 r6 的建置檔", all(f"{r}/build.gradle.kts" in got for r in rs[:6]), str(got))
    check("S1 每層都有設定檔:r7 的讀不到(總深度上限六層)", not any(g.startswith(rs[6] + "/") for g in got), str(got))
    root, marks = mk(["misc/gradle/libs.versions.toml", "build.gradle.kts"])
    check("S1 不在建置根正下方的版本目錄不讀", read(root, marks, nested_roots=True) == ["build.gradle.kts"], str(read(root, marks, nested_roots=True)))
    root, marks = mk(["android/settings.gradle.kts", "android/catalog/libs.versions.toml"])
    check("S1 建置根正下方、資料夾不叫 gradle 的同名檔不讀", read(root, marks, nested_roots=True) == ["android/settings.gradle.kts"],
          str(read(root, marks, nested_roots=True)))
    root, marks = mk(["gradle/libs.versions.toml", "build.gradle.kts"])
    check("S1 掃描根沒有設定檔:它正下方的版本目錄照舊讀", read(root, marks, nested_roots=True) == ["build.gradle.kts", "gradle/libs.versions.toml"],
          str(read(root, marks, nested_roots=True)))
    root, marks = mk(["android/settings.gradle.kts", "android/build/x/build.gradle.kts", "android/.hidden/build.gradle.kts"])
    check("S1 build 與隱藏資料夾照舊跳過", read(root, marks, nested_roots=True) == ["android/settings.gradle.kts"], str(read(root, marks, nested_roots=True)))
    root, marks = mk(["build.gradle.kts", "settings.gradle.kts", "sub/build.gradle.kts", "gradle/libs.versions.toml"])
    got = read(root, marks, nested_roots=True, max_depth=0)
    check("S1 max_depth=0 只讀自己那一層", got == ["build.gradle.kts", "settings.gradle.kts"], str(got))
    root, marks = mk(["android/settings.gradle.kts", "android/build.gradle.kts", "android/gradle/libs.versions.toml"]
                     + [f"android/g/m{i:03d}/build.gradle.kts" for i in range(1, 251)])
    got = read(root, marks, nested_roots=True, max_files=200)
    check("S12 截斷到 200 支", len(got) == 200, str(len(got)))
    check("S12 截斷後留下建置根最上層的檔與版本目錄", got[:3] == ["android/build.gradle.kts", "android/settings.gradle.kts",
                                                 "android/gradle/libs.versions.toml"], str(got[:4]))
    root, marks = mk(["settings.gradle.kts", "build.gradle.kts", "build-logic/settings.gradle.kts",
                      "build-logic/convention/build.gradle.kts", "build-logic/a/b/c/build.gradle.kts"])
    off, got = read(root, marks), read(root, marks, nested_roots=True)
    check("S1 併入的建置:不開時讀不到離 git 根四層的那支", "build-logic/a/b/c/build.gradle.kts" not in off and len(off) == 4, str(off))
    check("S1 併入的建置:開了是不開時的全部再加那一支", sorted(got) == sorted(off + ["build-logic/a/b/c/build.gradle.kts"]), str(got))
    check("S1 併入的建置:最前面三支都離自己的建置根零層", got[:3] == ["build-logic/settings.gradle.kts", "build.gradle.kts",
                                                 "settings.gradle.kts"], str(got[:3]))
    root, marks = mk(["android/settings.gradle.kts", "android/buildSrc/build.gradle.kts", "android/buildSrc/a/b/build.gradle.kts",
                      "android/buildSrc/a/b/c/build.gradle.kts"])
    got = read(root, marks, nested_roots=True)
    check("S1 沒有設定檔的 buildSrc 不另外起算:離 android 三層內的讀到", "android/buildSrc/build.gradle.kts" in got
          and "android/buildSrc/a/b/build.gradle.kts" in got, str(got))
    check("S1 沒有設定檔的 buildSrc 不另外起算:第四層的讀不到", "android/buildSrc/a/b/c/build.gradle.kts" not in got, str(got))
    root, marks = mk(["real-settings.txt", "android/gradle/libs.versions.toml", "android/build.gradle.kts"],
                     links={"android/settings.gradle.kts": "../real-settings.txt"})
    got = read(root, marks, nested_roots=True)
    check("S1 設定檔是符號連結:那個資料夾不算建置根、底下的版本目錄不讀", "android/gradle/libs.versions.toml" not in got
          and "android/build.gradle.kts" in got, str(got))
    outside = Path(tempfile.mkdtemp(prefix="gctl-abt-out-")) / "x.kts"
    outside.write_text("val outsidemark = 1\n", encoding="utf-8")
    for kw in ({}, {"nested_roots": True}):   # 排在前面的檔不合格(連到專案外)時,後面合格的遞補到湊滿上限
        root, marks = mk(["settings.gradle.kts", "app/build.gradle.kts"], links={"build.gradle.kts": str(outside)})
        got = read(root, marks, max_files=2, **kw)
        check(f"S7 上限 2 支、第一支連到專案外({kw or '不開'}):後面兩支合格的都讀到", got == ["settings.gradle.kts", "app/build.gradle.kts"]
              and not any("outsidemark" in t for t in m._android_build_texts(root, max_files=2, **kw)), str(got))
    for pre, n in (("android/", 3), ("apps/mobile/android/", 2)):   # S7:不帶 nested_roots 跟改之前相同
        root, marks = mk([pre + f for f in base])
        got = read(root, marks)
        check(f"S7 不開、放在 {pre}:讀到 {n} 支、沒有版本目錄", len(got) == n and not any(g.endswith(".toml") for g in got), str(got))

    cat = ('[plugins]\nandroid-application = { id = "com.android.application", version = "8.5.0" }\n'
           'kotlin-compose = { id = "org.jetbrains.kotlin.plugin.compose", version = "2.0.0" }\n')
    det = "detekt --input {LINT_FILES_CSV} --build-upon-default-config --config a.yml --report sarif:{LINT_SARIF_OUT}"
    seen = {}
    for pre in ("", "android/", "apps/mobile/android/"):   # S2
        root, _git = _lng_repo("gctl-abt-adv-")
        _lng_declare(root, [det], ext="kt")
        for rel, body in ((pre + "settings.gradle.kts", 'include(":app")\n'), (pre + "build.gradle.kts", "plugins { }\n"),
                          (pre + "app/build.gradle.kts", "plugins {\n    alias(libs.plugins.app)\n    alias(libs.plugins.cmp)\n}\n"),
                          (pre + "gradle/libs.versions.toml", cat.replace("android-application", "app").replace("kotlin-compose", "cmp"))):
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(body, encoding="utf-8")
        _rc, adv = _android_adv(root)
        seen[pre] = sorted(c for c in ("A1", "A2", "A3") if any(f" {c}:" in a for a in adv))
        check(f"S2 Gradle 專案放在 {pre or 'git 根'}:印 A1、A2", seen[pre] == ["A1", "A2"], str(adv))
    check("S2 三種位置印的提醒相同", len({tuple(v) for v in seen.values()}) == 1, str(seen))

    root = Path(tempfile.mkdtemp(prefix="gctl-abt-jvm-"))   # S7 第三列:選指令那一處不跟著別的建置根
    for rel, body in (("settings.gradle.kts", 'rootProject.name = "svc"\n'), ("build.gradle.kts", "plugins { `java-library` }\n"),
                      ("apps/mobile/android/settings.gradle.kts", 'include(":app")\n'),
                      ("apps/mobile/android/app/build.gradle.kts", "plugins { alias(libs.plugins.app) }\n"),
                      ("apps/mobile/android/gradle/libs.versions.toml", cat.replace("android-application", "app"))):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(body, encoding="utf-8")
    check("S7 這棵樹帶 nested_roots 掃得到 Android(對照:下一條不是因為樹裡沒有 Android)",
          any(m._KT_BUILD_ANDROID.search(b) for b in m._android_build_texts(root, nested_roots=True)))
    check("S7 平台根是純 JVM、另有獨立的 Android 建置根:test 不擋", m._gradle_blocked_tasks(["test"], root) == [],
          str(m._gradle_blocked_tasks(["test"], root)))
    check("S7 lumos init 的探測照舊判不是 Android", m._init_android_probe(root)() is False)
    print("  ✓ t_android_build_texts_build_root")


def _detekt_compose_jar():
    """compose-rules 0.4.28 外掛:先看 LUMOS_DETEKT_COMPOSE_JAR(CI 下載後設),再看本機固定目錄;CI 上找不到判紅。"""
    import os as _os
    p = _os.environ.get("LUMOS_DETEKT_COMPOSE_JAR") or str(
        Path.home() / ".local" / "share" / "lumos" / "detekt-plugins" / "detekt-compose-0.4.28-all.jar")
    if Path(p).is_file():
        return p
    if _os.environ.get("CI"):
        check("CI 上一定要有 compose-rules 外掛(.github/actions/test-tools/action.yml 下載釘版本,路徑放 LUMOS_DETEKT_COMPOSE_JAR)", False, p)
    return None


def t_detekt_compose_rules_shared_config():
    """[[Projects/Android現成檢查接上CI與推送前_計劃]] S3:共用設定照 detekt 官方 Compose 頁的六項,標準 Compose 寫法不再被內建規則誤報、
    一般函式照報;compose-rules 那條(linter 目錄範本的寫法)只報外掛規則;外掛不在時不產 SARIF。本機沒 detekt 或外掛跳過,CI 必跑。"""
    import subprocess as sp
    det = _detekt_real_bin()
    base = Path(__file__).resolve().parent.parent
    cfg = base / "configs" / "detekt" / "android.yml"
    ccfg = base / "configs" / "detekt" / "compose.yml"
    if not det:
        check("S3 靜態那半:共用 Android 設定與 compose-rules 設定都在", cfg.is_file() and ccfg.is_file(),
              f"{cfg} / {ccfg}")
        print("    (本機沒有 detekt 1.23.8,略過真跑;CI 下載釘版本會跑)")
        print("  ✓ t_detekt_compose_rules_shared_config")
        return
    td = Path(tempfile.mkdtemp(prefix="gctl-dtcompose-"))
    src = td / "Ui.kt"
    src.write_text(
        "package demo\n\n"
        "import androidx.compose.runtime.Composable\n"
        "import androidx.compose.runtime.mutableStateOf\n"
        "import androidx.compose.ui.graphics.Color\n"
        "import androidx.compose.ui.tooling.preview.Preview\n\n"
        "private const val BrandAlpha = 1\n"
        "const val MAX_ITEMS = 5\n"
        "val Brand = Color(0xFFEA6D7E)\n\n"
        "@Composable\n"
        "fun Header(a: Int = 1, b: Int = 2, c: Int = 3, d: Int = 4, e: Int = 5, f: Int = 6, g: Int = 7) {\n"
        "    println(a + b + c + d + e + f + g + BrandAlpha)\n"
        "}\n\n"
        "@Preview\n"
        "@Composable\n"
        "private fun HeaderPreview() {\n"
        "    Header()\n"
        "}\n\n"
        "@Composable\n"
        "fun Counter() {\n"
        "    val s = mutableStateOf(0)\n"
        "    println(s.value)\n"
        "}\n\n"
        "fun Other() = Unit\n",
        encoding="utf-8")
    # ★走閘真正用的那條路★(代碼審 r1 架構席):照 linter 目錄範本那兩行原文,換掉執行檔、工具鏈路徑與檔名佔位,
    # 交給新增告警閘的 _lint_run_and_parse 跑——驗的是「照範本接,閘看到什麼」,不是另寫一套 SARIF 解析
    import shlex as _shlex
    m = _lng_module()
    doc = (base / "docs" / "lumos-toolchain-knowledge" / "Systems" / "linter精選目錄.md").read_text(encoding="utf-8")
    tline = [ln.strip() for ln in doc.splitlines() if ln.strip().startswith("detekt --input {LINT_FILES_CSV}")]
    main_t = [ln for ln in tline if "--disable-default-rulesets" not in ln]
    comp_t = [ln for ln in tline if "detekt-compose-0.4.28-all.jar" in ln]
    check("S3 linter 目錄有 detekt 推送前範本那一行", len(main_t) == 1, str(tline))
    check("S3 linter 目錄有 compose-rules 那條範本", len(comp_t) == 1, str(tline))
    check("S3 範本那條帶 --disable-default-rulesets 與 --build-upon-default-config",
          all("--disable-default-rulesets" in ln and "--build-upon-default-config" in ln and "configs/detekt/compose.yml" in ln
              for ln in comp_t) and bool(comp_t), str(comp_t))

    def ready(tpl, jar=None):
        c = tpl.replace("$HOME/harness/lumos-toolchain", str(base)).replace("{LINT_FILES_CSV}", _shlex.quote(str(src)))
        if jar is not None:
            c = c.replace("$HOME/.local/share/lumos/detekt-plugins/detekt-compose-0.4.28-all.jar", _shlex.quote(jar))
        return _shlex.quote(det) + c[len("detekt"):]
    lines = src.read_text(encoding="utf-8").splitlines()
    other_ln = lines.index("fun Other() = Unit") + 1
    state_ln = lines.index("    val s = mutableStateOf(0)") + 1
    snake_ln = lines.index("const val MAX_ITEMS = 5") + 1
    claims, ok = m._lint_run_and_parse(ready(main_t[0]), td) if main_t else ([], False)
    check("★前置★ 共用設定那條經閘真的跑出結果", ok is True, str(claims)[:300])
    rules = {c["rule"].split(".")[-1] for c in claims}
    for bad in ("LongParameterList", "UnusedPrivateMember", "TopLevelPropertyNaming", "MagicNumber"):
        check(f"S3 標準 Compose 寫法不報 {bad}", bad not in rules, str([(c['rule'], c['line']) for c in claims]))
    fn_lines = sorted(c["line"] for c in claims if c["rule"].endswith("FunctionNaming"))
    check("S3 FunctionNaming 只報一般函式 fun Other(),不報 @Composable", fn_lines == [other_ln], f"{other_ln} {fn_lines}")
    check("r1 折入 全大寫加底線的頂層常數(Kotlin 慣例)照舊不報",
          not any(c["line"] == snake_ln for c in claims), str([(c['rule'], c['line']) for c in claims]))
    jar = _detekt_compose_jar()
    if not jar:
        print("    (本機沒有 compose-rules 0.4.28 外掛,外掛那半略過)")
        print("  ✓ t_detekt_compose_rules_shared_config")
        return
    claims2, ok2 = m._lint_run_and_parse(ready(comp_t[0], jar), td) if comp_t else ([], False)
    check("★前置★ 外掛那條經閘真的跑出結果", ok2 is True, str(claims2)[:300])
    check("S3 外掛那條報 RememberMissing(在 mutableStateOf 那一行)",
          any(c["rule"].endswith("RememberMissing") and c["line"] == state_ln for c in claims2), str(claims2)[:400])
    check("S3 外掛那條不報任何 detekt 內建規則", all(".Compose." in c["rule"] for c in claims2), str(claims2)[:400])
    _c3, ok3 = m._lint_run_and_parse(ready(comp_t[0], str(td / "nope-all.jar")), td) if comp_t else ([], True)
    check("S3 外掛路徑不存在時閘判成沒跑出結果(走環境不可用)", ok3 is False, "")
    print("  ✓ t_detekt_compose_rules_shared_config")



def t_kt_catalog_unverified_rows():
    """[[Projects/計劃依據來源必填_計劃]] S5:型錄自檢數「還沒逐列查證」的列——來源欄沒有〔查證 日期:網址〕、名稱也沒標(出處不全)。
    只有縮寫、只有網址的都算;有查證紀錄或標了出處不全的不算;數字另印一行,不進 catalog_problems;自檢的退出碼把它算進去([[Projects/小缺口第二批_計劃]] S6 起)。
    判準來源是條款原文;預期值來自造的四列型錄,不拿被測函式算。翻紅釘:有網址就當查過 → ②紅;出處不全也算 → ④紅;
    數字併進問題清單 → ⑥紅;只認四個字不認標記 → ④b紅;完整檢查不印 → ⑦紅;提醒挪到 --json 判斷外面 → ⑧紅。"""
    print("t_kt_catalog_unverified_rows")
    import io, contextlib, json
    m = _ktpack()
    row = "| {rid} | {name} | 壞 | 好 | 後果 | 無 | B | 形狀:x | 告警帶寫法 | 告警帶寫法=批一 | 未測 | {src} |"
    text = "\n".join([
        "| 編號 | 名稱 | 壞寫法形狀 | 標準寫法 | 後果 | 現成規則 | 級 | 情境怎麼認 | 接電方式 | 通電批次 | 實測狀態 | 來源 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
        row.format(rid="API-901", name="只有縮寫", src="AOSG"),
        row.format(rid="API-902", name="只有網址", src="https://developer.android.com/x"),
        row.format(rid="API-903", name="查過了", src="AOSG〔查證 2026-11-06:https://developer.android.com/y〕"),
        row.format(rid="API-904", name="查不到(出處不全)", src="AOSG"),
        row.format(rid="API-905", name="討論出處不全時怎麼寫", src="AOSG"),
        "", "## 情境決策表", ""])
    check("★前置★ 五列都被主表讀到(不是讀表失敗才變少)",
          sorted(m.main_rows(text)) == ["API-901", "API-902", "API-903", "API-904", "API-905"], str(sorted(m.main_rows(text))))
    got = m.catalog_unverified(text)
    check("① 只有縮寫的列算還沒逐列查證", "API-901" in got, str(got))
    check("② 只有網址、沒有查證紀錄的列也算", "API-902" in got, str(got))
    check("③ 有〔查證 日期:網址〕的列不算", "API-903" not in got, str(got))
    check("④ 名稱標了(出處不全)的列不算", "API-904" not in got, str(got))
    check("④b 名稱只是提到出處不全四個字、沒有(出處不全)標記的列照算(跟 catalog_problems 認同一個標記)", "API-905" in got, str(got))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = m.main(["--catalog-only"])
    out = buf.getvalue()
    want = f"還沒逐列查證 {len(m.catalog_unverified())} 列"
    check("⑤ --catalog-only 另印一行,數字跟真型錄算出的一致", any(ln.startswith(want) for ln in out.splitlines()), out[-300:])
    real_check = m.check
    try:
        m.check = lambda sg: ([], [])   # 完整檢查要 ast-grep;這裡只驗輸出段,假的 check 回零條規則零個問題
        buf2 = io.StringIO()
        with contextlib.redirect_stdout(buf2):
            rc_full = m.main(["--sg", sys.executable])
        buf3 = io.StringIO()
        with contextlib.redirect_stdout(buf3):
            m.main(["--sg", sys.executable, "--json"])
    finally:
        m.check = real_check
    out2 = buf2.getvalue()
    try:
        js = json.loads(buf3.getvalue())
    except ValueError:
        js = None
    check("⑧ --json 的輸出維持純 JSON、不混進提醒那一行", isinstance(js, dict) and "還沒逐列查證" not in buf3.getvalue(),
          buf3.getvalue()[-300:])
    n_unv = len(m.catalog_unverified())
    check("⑦ 完整檢查路徑也另印同一行,退出碼照沒查證列數算",
          any(ln.startswith(want) for ln in out2.splitlines()) and rc_full == (1 if n_unv else 0),
          f"rc={rc_full} {out2[-300:]}")
    probs = m.catalog_problems(m.load_rules())
    check("⑥ 數字不進 catalog_problems、退出碼照問題清單加沒查證列算",
          rc == (1 if (probs + m.situation_sample_problems() or n_unv) else 0)
          and not any("逐列查證" in why for _rid, why in probs), f"rc={rc}")
    print("  ✓ t_kt_catalog_unverified_rows")


def t_kt_catalog_unverified_blocks():
    """[小缺口第二批 S6] 型錄有一列沒逐列查證 → 只查型錄與整套自檢兩條路都回失敗、那一列在問題清單裡、總數算進去、--json 也有。
    輸入先確認 catalog_problems 是 0 條(改動前這份複本離開碼是 0),免得靠別的問題變紅。判準來源:計劃依據來源必填_計劃 的到期回頭條件。
    翻紅釘:任一條路沒併 → 那條路紅。"""
    print("t_kt_catalog_unverified_blocks")
    import contextlib, io, json, re
    m = _ktpack(copy=True)
    lib = m.CATALOG.parents[2] / "scripts"   # 只查型錄那條路要載入主程式,複本旁邊放一份
    lib.mkdir(exist_ok=True)
    (lib / "lumos").write_bytes(Path(GRAPHCTL).read_bytes())
    text = m.CATALOG.read_text(encoding="utf-8")
    pat = re.compile("〔查證 \\d{4}-\\d{2}-\\d{2}:[^〕]*〕")
    n = int(re.search(r"逐列查證\(來源欄有[^)]*\):(\d+) 列", text).group(1))
    for rid, c in m.main_rows(text).items():
        raw = next((x for x in text.split("\n") if x.startswith(f"| {rid} |")), "")
        if "出處不全" in c[1] or not pat.search(raw) or not raw.rstrip().endswith(c[11] + " |"):
            continue
        new = raw.rstrip()[:-len(c[11] + " |")] + "PLAN |"
        trial = text.replace(raw, new, 1).replace(f"):{n} 列;沒有的 1 列", f"):{n - 1} 列;沒有的 2 列", 1)
        m.CATALOG.write_text(trial, encoding="utf-8")
        if not m.catalog_problems(m.load_rules()):
            break
    else:
        check("前置:找得到一列拿掉查證紀錄後其他檢查照樣 0 條", False, "")
        return
    check("前置:只有這一列沒查證、其他檢查 0 條", m.catalog_unverified() == [rid], f"{rid} {m.catalog_unverified()}")

    def go(argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = m.main(argv)
        return rc, buf.getvalue()
    rc, out = go(["--catalog-only"])
    check("① 只查型錄:rc1、問題清單有那一列、總數是 1", rc == 1 and any(x.startswith(f"{rid}: ") for x in out.splitlines()) and "型錄問題 1 個" in out, out[-400:])
    check("① 不再說只提醒", "只提醒" not in out, out[-200:])
    m.check = lambda sg: ([], [])
    rc, out = go(["--sg", sys.executable])
    check("② 整套自檢:rc1、問題清單有那一列、總數是 1", rc == 1 and any(x.startswith(f"{rid}: ") for x in out.splitlines()) and "問題 1 個" in out, out[-400:])
    rc, out = go(["--sg", sys.executable, "--json"])
    check("③ --json:rc1、問題清單有那一列", rc == 1 and [x[0] for x in json.loads(out)["problems"]] == [rid], out[-300:])
    m.CATALOG.write_text(text, encoding="utf-8")
    rc, out = go(["--catalog-only"])
    check("④ 原本的型錄 → rc0", rc == 0, out[-300:])
    print("  ✓ t_kt_catalog_unverified_blocks")



def t_kt_catalog_batch4_evidence():
    """[[Projects/型錄接電要附證據_計劃]] S1~S4:〈接電證據〉節每個候選(編號,標籤,檢查)恰好一筆判定,批四標籤以判定擋得到的為準,
    真跑出處的樣本檔要在、檔名恰好是那一列編號。改壞照計劃〈預期值表〉逐列做,各要報一個以〈接電證據〉開頭、指名那一列的問題。"""
    ck = _ktpack()
    lint = ck.B4_TAG_LINT
    text = ck.CATALOG.read_text(encoding="utf-8")
    rows = ck.main_rows(text)
    probs = ck.wiring_problems(text, rows)
    check("S1 真型錄〈接電證據〉0 個問題", probs == [], "\n".join(f"{a}:{b}" for a, b in probs[:15]))
    table, _sec = ck.wiring_table(text)
    keys = [tuple(c[:3]) for c in table]
    cands = {(rid, t, code) for rid, c in rows.items() for t, code in ck.batch4_candidates(c[5])}
    check("S1 每個候選恰好一筆判定", set(keys) == cands and len(keys) == len(set(keys)), f"{len(keys)} 筆、候選 {len(cands)}")
    check("S1 API-3(沒有候選)通電批次照舊", "批四(現成規則)" in rows["API-3"][9] and not ck.batch4_candidates(rows["API-3"][5]), rows["API-3"][9])
    for rid in ("UI-49", "UI-96", "UI-92"):
        check(f"S3 {rid} 判定沒有擋得到 → 不含批四、不新增批一", "批四(" not in rows[rid][9] and "批一" not in rows[rid][9], rows[rid][9])
    check("S3 API-9 不含批四、保留原本的批一", "批四(" not in rows["API-9"][9] and "批一" in rows["API-9"][9], rows["API-9"][9])
    i24 = next(i for i, c in enumerate(table) if c[0] == "UI-24" and c[1] == lint)
    check("★前置★ UI-24 有一筆擋得到的 Android Lint 判定", table[i24][3] == "擋得到", str(table[i24]))
    lines = text.split("\n")
    li = next(i for i, ln in enumerate(lines) if ln.startswith("| UI-24 |") and lint in ln and "擋得到" in ln and i > text[:text.find("\n## " + ck._WIRING_TITLE)].count("\n"))

    def mutate(name, fn, want_rid, want_word):
        cp = _ktpack(copy=True)              # 改壞一律寫進複本、用複本的總檢查讀(代碼審 r1 架構對齊席 b5)
        ls = lines[:]
        fn(ls)
        cp.CATALOG.write_text("\n".join(ls), encoding="utf-8")
        allp = cp.catalog_problems(cp.load_rules())
        got = [(a, b) for a, b in allp if a == want_rid and b.startswith("〈接電證據〉") and want_word in b]
        check(f"S2/S4 改壞抓得到:{name}", len(got) >= 1, str([x for x in allp if x[0] == want_rid][:4]))
        return cp

    def setcol(ls, col, val, at=None):
        k = li if at is None else at
        c = ck._cells(ls[k])
        c[col] = val
        ls[k] = "| " + " | ".join(c) + " |"
    main24 = next(i for i, ln in enumerate(lines) if ln.startswith("| UI-24 |"))
    check("★前置★ UI-24 主表列在〈接電證據〉那筆之前", main24 < li, f"{main24} {li}")
    mutate("刪掉 UI-24 那筆判定", lambda ls: ls.pop(li), "UI-24", "要補判定")
    mutate("UI-24 判定的檢查改成 NewApi", lambda ls: setcol(ls, 2, "NewApi"), "UI-24", "不是候選")
    mutate("UI-24 判定改成擋不到、通電批次不動", lambda ls: (setcol(ls, 3, "擋不到"), setcol(ls, 4, "沒報")), "UI-24", "不一致")
    mutate("UI-24 判定重複一筆", lambda ls: ls.insert(li, ls[li]), "UI-24", "重複")
    mutate("UI-24 等級寫成 Severe", lambda ls: setcol(ls, 4, "Severe"), "UI-24", "固定值")
    mutate("UI-24 擋得到配 Hint", lambda ls: setcol(ls, 4, "Hint"), "UI-24", "矛盾")
    # 代碼審 r1 審查席 a1:下面五道原本拿掉後測試照綠
    mutate("UI-24 出處改成查證、理由不是樣本編不過", lambda ls: (setcol(ls, 6, "\u3014查證 2026-11-08:https://googlesamples.github.io/android-custom-lint-rules/checks/ConfigurationScreenWidthHeight.md.html\u3015"), setcol(ls, 5, "官方頁寫會報")), "UI-24", "樣本編不過")
    mutate("UI-24 擋不到卻沒寫理由", lambda ls: (setcol(ls, 3, "擋不到"), setcol(ls, 4, "沒報"), setcol(ls, 5, "")), "UI-24", "要寫理由")
    mutate("UI-24 判定少一欄", lambda ls: ls.__setitem__(li, "| " + " | ".join(ck._cells(ls[li])[:6]) + " |"), "UI-24", "欄位數")
    mutate("UI-24 判定寫成隨便", lambda ls: setcol(ls, 3, "隨便"), "UI-24", "固定值")
    mutate("UI-24 判定的標籤換成 compose-rules(檢查不變)", lambda ls: setcol(ls, 1, ck.B4_TAG_CR), "UI-24", "不是候選")
    cp_ok = _ktpack(copy=True)
    ls_ok = lines[:]
    setcol(ls_ok, 6, "\u3014查證 2026-11-08:https://googlesamples.github.io/android-custom-lint-rules/checks/ConfigurationScreenWidthHeight.md.html\u3015")
    setcol(ls_ok, 5, "樣本編不過:測試用")
    cp_ok.CATALOG.write_text("\n".join(ls_ok), encoding="utf-8")
    check("★前置★ 查證出處配樣本編不過的理由不報", not [b for a, b in cp_ok.catalog_problems(cp_ok.load_rules()) if a == "UI-24"], "")
    # 代碼審 r1 審查席 a2:批四寫在別的子段、或寫兩個,都要報
    mutate("UI-24 批四寫在行為測試那段", lambda ls: setcol(ls, 9, "行為測試或正向約束=批四(" + lint + ");告警帶寫法=未接(x)", main24), "UI-24", "只准寫在")
    # 代碼審 r2 審查席:位置檢查另兩個條件(批四在告警帶寫法之後的別的子段、整格沒有告警帶寫法)
    mutate("UI-24 批四寫在告警帶寫法之後的別的子段", lambda ls: setcol(ls, 9, "告警帶寫法=未接(x);行為測試或正向約束=批四(" + lint + ")", main24), "UI-24", "只准寫在")
    mutate("UI-24 通電批次沒有告警帶寫法只有批四", lambda ls: setcol(ls, 9, "批四(" + lint + ")", main24), "UI-24", "只准寫在")
    mutate("UI-24 通電批次兩個批四括號", lambda ls: setcol(ls, 9, "告警帶寫法=批四(" + lint + ")、批四(" + lint + ")", main24), "UI-24", "只准一個")
    mutate("多一筆 ZZ-1 的判定", lambda ls: ls.insert(li, "| " + " | ".join(["UI-999", lint, "NewApi", "擋得到", "Error", "x", "\u3014真跑 2026-11-08:UI-999.kt.txt\u3015"]) + " |"), "UI-999", "不在主表")
    env_i = next(i for i, ln in enumerate(lines) if ln.startswith("真跑環境:"))
    cp = _ktpack(copy=True)
    ls = lines[:]
    ls.pop(env_i)
    cp.CATALOG.write_text("\n".join(ls), encoding="utf-8")
    check("S2 改壞抓得到:刪掉真跑環境行", any(b.startswith("〈接電證據〉缺「真跑環境") for _a, b in cp.catalog_problems(cp.load_rules())), "")
    i2 = next(i for i, c in enumerate(table) if c[0] == "UI-2")
    l2 = next(i for i, ln in enumerate(lines) if ln == "| " + " | ".join(table[i2]) + " |")
    def rename(ls):
        c = ck._cells(ls[l2])
        c[6] = "\u3014真跑 2026-11-08:UI-24.kt.txt\u3015"
        ls[l2] = "| " + " | ".join(c) + " |"
    mutate("UI-2 的樣本檔名改成 UI-24.kt.txt", rename, "UI-2", "樣本檔名")
    cp = _ktpack(copy=True)
    (cp.wiring_dir() / "UI-24.kt.txt").unlink()
    check("S4 改壞抓得到:刪掉 UI-24 的樣本檔", any(a == "UI-24" and "樣本檔不存在" in b for a, b in cp.catalog_problems(cp.load_rules())), "")
    check("★前置★ UI-24 樣本檔存在", (ck.wiring_dir() / "UI-24.kt.txt").is_file(), "")
    check("〈統計〉接電證據筆數有被核對", any(lbl == "接電證據" for lbl, _p, _n in ck._stats_expected(text, rows, None)), "")
    print("  ✓ t_kt_catalog_batch4_evidence")


def t_tq_catalog_rows_wired():
    """[S10] 型錄 TEST-39 到 TEST-42 與 TEST-27 的通電批次指到推送前 test-guard 的規則;check.py 的 tq_wiring_problems 驗規則 id
    在 scripts/lumos 的 _TG_WHY 裡(寫錯 id、寫法不對要報;載不到 lumos 講原因);提示級 kt-test-no-assertion 已撤。
    翻紅釘:id 不查 _TG_WHY、提到 test-guard 但寫法不對不報、主流程沒接 → 紅。"""
    m = _ktpack()
    lm = _tqg_module()
    text = m.CATALOG.read_text(encoding="utf-8")
    rows = m.main_rows(text)
    want = {"TEST-27": "tq/no-assertion", "TEST-39": "tq/dangling-assert", "TEST-40": "tq/self-compare",
            "TEST-41": "tq/mock-echo", "TEST-42": "tq/not-run", "TEST-43": "tq/conditional-assert",  # TEST-43:測試訊號三條補強 S7
            "TEST-44": "tq/presence-only"}  # TEST-44:決定分類與等價證據與有值斷言 S13
    for rid, rule in want.items():
        check(f"S10 {rid} 通電批次指到 {rule}", rid in rows and f"推送前 test-guard(`{rule}`)" in rows[rid][9], rows.get(rid, [""] * 10)[9])
    check("S10 真型錄:tq_wiring_problems 0 問題", m.tq_wiring_problems(text, rows, lumos=lm) == [], m.tq_wiring_problems(text, rows, lumos=lm))
    bad = text.replace("推送前 test-guard(`tq/mock-echo`)", "推送前 test-guard(`tq/nope`)", 1)
    probs = m.tq_wiring_problems(bad, m.main_rows(bad), lumos=lm)
    check("S10 規則 id 不在 _TG_WHY 要報", any(r == "TEST-41" and "tq/nope" in w for r, w in probs), probs)
    bad2 = text.replace("推送前 test-guard(`tq/mock-echo`)", "推送前 test-guard(mock-echo)", 1)
    probs = m.tq_wiring_problems(bad2, m.main_rows(bad2), lumos=lm)
    check("S10 提到 test-guard 但寫法不對要報", any(r == "TEST-41" for r, _w in probs), probs)
    check("S10 提示級 kt-test-no-assertion 已撤", "kt-test-no-assertion" not in {r["id"] for r in m.load_rules()}, "")
    mc = _ktpack(copy=True)
    probs = mc.tq_wiring_problems(text, rows)
    check("S10 載不到 scripts/lumos 時講原因", len(probs) == 1 and probs[0][0] == "<tq>" and "scripts/lumos" in probs[0][1], probs)
    src = (Path(GRAPHCTL).resolve().parents[1] / _KTPACK_REL / "check.py").read_text(encoding="utf-8")
    check("S10 主流程兩處(完整自檢、--catalog-only)都接上", src.count("tq_wiring_problems(") >= 3, src.count("tq_wiring_problems("))


def t_kt_catalog_batch4_wiring():
    """[[Projects/Android現成檢查接上CI與推送前_計劃]] S4:型錄自檢照範圍 4 的口徑重算每一列,通電批次寫的第四批標籤要一字不差;
    段裡帶排除註記(check.py 的 _B4_SKIP)或預設關的規則不准被標成已接電。口徑住在 check.py(代碼審 r1 架構席:不在測試裡另立一套)。"""
    ck = _ktpack()
    lint, cr = ck.B4_TAG_LINT, ck.B4_TAG_CR
    tags = ck.batch4_expected_tags
    check("★前置★ slack 規則碼 → Android Lint 標籤", tags("slack:ComposeItemKeyHashCode") == [lint])
    check("★前置★ 內建規則碼 → Android Lint 標籤", tags("內建:TrustAllX509TrustManager") == [lint])
    check("r1 折入 Android Lint:規則碼 → Android Lint 標籤", tags("Android Lint:CommitPrefEdits") == [lint])
    check("★前置★ androidx.套件:規則碼 → Android Lint 標籤", tags("androidx.lifecycle:NullSafeMutableLiveData") == [lint])
    check("★前置★ opt-in 的 compose-rules → 不標", tags("cr:compose:unstable-collections / UnstableCollections(opt-in)") == [])
    check("★前置★ Slack 預設關的穩定性檢查 → 不標", tags("slack:ComposeUnstableCollections") == [])
    check("★前置★ 預設關 → 不標", tags("內建:WrongThreadInterprocedural(預設關)") == [])
    check("★前置★ 待查 → 不標", tags("androidx UnnecessaryLambdaCreation 待查") == [])
    # 代碼審 code-型錄批一列也寫批四 r1 審查席 F1:註記「間接」「相關」「需標註」= 擋不到這列的壞寫法,不算接電;「只管…」照算
    for w in ("間接", "相關", "需標註"):
        check(f"r1 折入 段裡註記「{w}」→ 不標", tags(f"內建:WrongThread({w})") == [], str(tags(f"內建:WrongThread({w})")))
    check("r1 折入 段裡註記「只管…」→ 照算接電", tags("cr:compose:lambda-param-in-effect / LambdaParameterInRestartableEffect(只管 lambda 參數)") == [cr],
          str(tags("cr:compose:lambda-param-in-effect / LambdaParameterInRestartableEffect(只管 lambda 參數)")))
    check("★前置★ 兩家都有 → 兩個標籤",
          tags("cr:compose:mutable-params-check / MutableParams;slack:ComposeMutableParameters") == [lint, cr])
    probs = [p for p in ck.catalog_problems(ck.load_rules()) if ("批四" in p[1] or "接電" in p[1])]
    check("S4 每一列的第四批標籤跟口徑重算一致", probs == [], "\n".join(f"{a}:{b}" for a, b in probs[:15]))
    cat = ck.CATALOG.read_text(encoding="utf-8")
    check("S4 型錄〈輸入與口徑〉寫了這兩個標籤", lint in cat.split("## 來源縮寫")[0] and cr in cat.split("## 來源縮寫")[0], "")
    # 代碼審 code-型錄批一列也寫批四 r2 審查席 F2、架構對齊席 1:排除字樣只住 _B4_SKIP,給人看的兩個出口(自檢錯誤訊息、型錄口徑句)要列齊
    # 2026-11-08 起批四標籤以〈接電證據〉判定為準([[Projects/型錄接電要附證據_計劃]]):排除字只讓候選變少,舊的錯誤訊息那組斷言移到 t_kt_catalog_batch4_evidence
    check("★前置★ 註記「相關」的段不產生候選", ck.batch4_candidates("內建:WrongThread(相關)") == [], str(ck.batch4_candidates("內建:WrongThread(相關)")))
    # r3 審查席 F3:只看口徑句那一行(開頭說明別行也有「待查」,整段比對會被遮住)
    rule_ln = [ln for ln in cat.split("## 來源縮寫")[0].splitlines() if "而且那一段不含" in ln]
    check("★前置★ 型錄〈輸入與口徑〉恰好一行口徑句", len(rule_ln) == 1, str(len(rule_ln)))
    check("r2 折入 型錄〈輸入與口徑〉的口徑句列出每個排除字樣", all(f"「{w}」" in rule_ln[0] for w in ck._B4_SKIP),
          str([w for w in ck._B4_SKIP if f"「{w}」" not in rule_ln[0]]))
    # ★前置★ 自檢真的抓得到:改壞一列的標籤、把不該標的列標上,各要報(沿用 _ktpack(copy=True) 的複本,不碰真檔)
    import re as _re
    rows = cat.splitlines(keepends=True)
    i_tag = next(i for i, ln in enumerate(rows) if _re.match(r"\| [A-Z]+-\d+ ", ln) and f"批四({lint})" in ln)
    i_old = next(i for i, ln in enumerate(rows) if _re.match(r"\| [A-Z]+-\d+ ", ln) and "批四(現成規則)" in ln)
    # 2026-11-08:批一的列登了現成檢查也要寫批四(原本只判已寫批四的列,11 列漏標);拿掉批一後面那段批四要報
    i_b1 = next(i for i, ln in enumerate(rows) if _re.match(r"\| [A-Z]+-\d+ ", ln) and f"告警帶寫法=批一、批四({lint})" in ln)
    i_b1cr = next(i for i, ln in enumerate(rows) if _re.match(r"\| [A-Z]+-\d+ ", ln) and f"告警帶寫法=批一、批四({cr})" in ln)
    for name, idx, a, b in (("標籤改回舊值", i_tag, f"批四({lint})", "批四(現成規則)"),
                            ("不該標的列標成接電", i_old, "批四(現成規則)", f"批四({lint})"),
                            ("批一的列拿掉批四", i_b1, f"告警帶寫法=批一、批四({lint})", "告警帶寫法=批一"),
                            ("批一的列拿掉 compose-rules 那種批四", i_b1cr, f"告警帶寫法=批一、批四({cr})", "告警帶寫法=批一")):
        cp = _ktpack(copy=True)
        mut = rows[:]
        mut[idx] = mut[idx].replace(a, b, 1)
        cp.CATALOG.write_text("".join(mut), encoding="utf-8")
        got = [p for p in cp.catalog_problems(cp.load_rules()) if ("批四" in p[1] or "接電" in p[1])]
        check(f"★前置★ 自檢抓得到:{name}", len(got) >= 1, str(got[:3]))
    # [S2] 資安包前綴([[Projects/Android資安與崩潰靜態檢查補齊_計劃]] 範圍 3:資安包掛在 Android Lint 上、同一個 CI 步驟跑)
    check("S2 資安包:檢查 id → Android Lint 標籤", tags("資安包:LogInfoDisclosure") == [lint], str(tags("資安包:LogInfoDisclosure")))
    check("S2 同一欄拿掉資安包:前綴 → 回空", tags("LogInfoDisclosure") == [], str(tags("LogInfoDisclosure")))
    check("S2 資安包那段寫待查 → 不標", tags("資安包:LogInfoDisclosure(待查)") == [], "")
    # 只靠資安包前綴才判成批四的列(現成規則欄沒有別家前綴):標成別的批四值要報
    i_asl = next((i for i, ln in enumerate(rows) if _re.match(r"\| [A-Z]+-\d+ ", ln) and f"批四({lint})" in ln
                  and "資安包:" in ck._cells(ln)[5] and not _re.search(r"(?:androidx|內建|slack|Android Lint):", ck._cells(ln)[5])), None)
    check("★前置★ 型錄有只靠資安包前綴判成批四的列", i_asl is not None, "")
    if i_asl is not None:
        asl_id = ck._cells(rows[i_asl])[0]
        cp = _ktpack(copy=True)
        mut = rows[:]
        mut[i_asl] = mut[i_asl].replace(f"批四({lint})", "批四(現成規則)", 1)
        cp.CATALOG.write_text("".join(mut), encoding="utf-8")
        got = [p for p in cp.catalog_problems(cp.load_rules()) if ("批四" in p[1] or "接電" in p[1])]
        check(f"S2 資安包列 {asl_id} 標成「批四(現成規則)」要報", any(a == asl_id for a, _b in got), str(got[:3]))
    print("  ✓ t_kt_catalog_batch4_wiring")


# Google Android 資安 lint 規則包 README 列的 24 條檢查 id(https://github.com/google/android-security-lints 〈Lint checks included
# in this library〉五張表,刪除線那條 UnsanitizedContentProviderFilename 已併進內建、不算;2026-11-08 讀 README 原文抄)
_ASL_README_IDS = (
    "DefaultCleartextTraffic", "DefaultTrustedUserCerts", "DisabledAllSafeBrowsing", "DotPathAttribute", "ExposedRootPath",
    "ExtendedBluetoothDiscoveryDuration", "HardcodedAbsolutePath", "InsecureDnsSdkLevel", "InsecureLegacyExternalStorage",
    "InsecurePermissionProtectionLevel", "InsecureStickyBroadcastsMethod", "InsecureStickyBroadcastsPermission",
    "LogInfoDisclosure", "MissingAutoVerifyAttribute", "SensitiveExternalPath", "SlashPathAttribute", "StrandhoggVulnerable",
    "TapjackingVulnerable", "UnintendedExposedUrl", "UnintendedPrivateIpAddress", "UnsafeCryptoAlgorithmUsage",
    "VulnerableCryptoAlgorithm", "WeakPrng", "ZeroBluetoothDiscoveryDuration")


def t_kt_catalog_security_lint_ids():
    """[S5] 真型錄跑型錄自檢 0 個問題、還沒逐列查證 0 列(新增的列都帶〔查證 日期:網址〕;2026-11-08 人裁後原本的兩列標出處不全),資安包 README 的 24 個檢查 id
    每個恰好出現在主表一列的現成規則欄、寫成 `資安包:<id>`([[Projects/Android資安與崩潰靜態檢查補齊_計劃]] 範圍 2)。
    判準來源:24 個 id 寫死在 _ASL_README_IDS(出處官方 README),不從型錄讀;「還沒逐列查證 2 列」是型錄逐列查證計劃收尾時的數字。
    翻紅釘:漏登記一條或寫成 `內建:` → ①紅;同一條登記在兩列(違反同一個錯誤只留一列)→ ②紅;新列漏查證紀錄 → ③紅。"""
    print("t_kt_catalog_security_lint_ids")
    m = _ktpack()
    check("★前置★ 判準清單恰好 24 個、不重複", len(set(_ASL_README_IDS)) == 24, str(len(set(_ASL_README_IDS))))
    import re as _re
    rows = m.main_rows()
    where = {}
    for i in _ASL_README_IDS:
        where[i] = [rid for rid, c in rows.items()
                    if _re.search(rf"資安包:(?:[A-Za-z0-9]+、)*{i}(?![A-Za-z0-9])", c[5])]
    missing = [i for i, w in where.items() if not w]
    check("① 24 個 id 都登記在主表的現成規則欄(資安包:前綴)", not missing, str(missing))
    dup = {i: w for i, w in where.items() if len(w) > 1}
    check("② 每個 id 只登記在一列", not dup, str(dup))
    probs = m.catalog_problems(m.load_rules()) + m.situation_sample_problems()
    check("S5 真型錄自檢 0 個問題", not probs, str(probs[:5]))
    unv = m.catalog_unverified()
    check("③ 還沒逐列查證是 0 列(2026-11-08 使用者裁 API-14、TEST-31 標出處不全)", unv == [], str(unv))
    print("  ✓ t_kt_catalog_security_lint_ids")


# 第二批型錄新列([[Projects/Android資安靜態檢查補齊第二批_計劃]] 範圍 3 那張表,原文抄):型錄編號 → (名稱, 管它的:自寫規則 id 或內建檢查 id)
_KT_BATCH2_ROWS = {
    "API-48": ("WebView 允許混合內容", "kt-webview-mixed-content-always"),
    "API-49": ("外部傳進來的網址直接丟進 WebView", "kt-loadurl-external"),
    "API-50": ("TLS 開弱加密套件", "kt-weak-cipher-suite"),
    "API-51": ("WebView 開啟本機檔案存取", "kt-webview-file-access"),
    "ARCH-89": ("從非程式庫目錄動態載入程式碼", "內建:UnsafeDynamicallyLoadedCode"),
    "ARCH-90": ("用非字面值組外部指令", "kt-command-exec-nonliteral"),
    "ARCH-91": ("生物辨識沒綁加密物件", "kt-biometric-no-crypto"),
    "DATA-88": ("解壓縮沒擋路徑穿越(Zip Slip)", "kt-zip-slip"),
    "DATA-89": ("ContentProvider 開檔沒擋路徑穿越", "kt-provider-openfile-traversal"),
    "DATA-90": ("加密用固定 IV", "kt-static-iv"),
    "DATA-91": ("金鑰長度太短", "kt-weak-key-size"),
    "DATA-92": ("ObjectInputStream 反序列化", "kt-object-input-stream"),
    "DATA-93": ("資料庫放外部儲存", "kt-db-on-external-files"),
    "DATA-94": ("XML 解析沒關外部實體(XXE)", "kt-xxe-documentbuilder"),
    "DATA-95": ("信任別人 provider 給的檔名", "內建:UnsanitizedFilenameFromContentProvider"),
    "DATA-96": ("用弱雜湊(MD5、SHA-1、MD4)", "kt-weak-message-digest"),
    "DATA-97": ("原始碼裡寫死一般秘密", "kt-hardcoded-secret-name"),
    "DATA-98": ("RSA 不帶 OAEP 填充", "kt-rsa-no-oaep"),
}
# 計劃範圍 2 的四條漏登內建檢查 → 該登在哪一列(DATA-27、DATA-85 是併進既有列,另兩條是新列)
_KT_BATCH2_LINT = {"SdCardPath": "DATA-27", "SetWorldWritable": "DATA-85", "UnsafeDynamicallyLoadedCode": "ARCH-89",
                   "UnsanitizedFilenameFromContentProvider": "DATA-95"}


def _kt_batch2_catalog_problems(m):
    """型錄 → 第二批 S3 的問題清單(空=全過);m 是 _ktpack() 載入的模組(改壞實驗給複本)。要看哪幾列、哪些字樣寫死在本檔
    (_KT_BATCH2_ROWS、_KT_BATCH2_LINT、_KT_BATCH2_B4_ROWS 與下面的字樣),不從型錄算;批四該寫什麼標籤用 check.py 的口徑
    (batch4_expected_tags、B4_TAG_LINT),口徑只住那裡。"""
    rows = m.main_rows()
    def cell(rid, i):
        return rows[rid][i] if rid in rows else ""
    return _kt_batch2_misreg_problems(cell) + _kt_batch2_row_problems(rows, cell) + _kt_batch2_b4_problems(m, cell)


# 這批改到、現成規則欄登了 Android Lint 檢查的列(計劃範圍 1、2):通電批次要照型錄自檢的批四口徑寫(代碼審 r1 審查乙 3;
# 口徑只住在 check.py 的 batch4_expected_tags,這裡只列要看哪幾列)
_KT_BATCH2_B4_ROWS = ("DATA-27", "DATA-79", "DATA-82", "DATA-83", "DATA-85", "ARCH-89", "DATA-95")


def _kt_batch2_b4_problems(m, cell):
    out = []
    for rid in _KT_BATCH2_B4_ROWS:
        if m.B4_TAG_LINT not in m.batch4_expected_tags(cell(rid, 5)):
            out.append(f"{rid} 現成規則欄沒有批四口徑認得的 Android Lint 檢查")
        elif not any(c[0] == rid and c[1] == m.B4_TAG_LINT for c in m.wiring_table(m.CATALOG.read_text(encoding="utf-8"))[0]):
            out.append(f"{rid} 〈接電證據〉沒有 Android Lint 的判定(批四標不標以判定為準,2026-11-08 真跑 DATA-79 沒報)")
    return out


def _kt_batch2_misreg_problems(cell):
    """錯登那三列縮範圍:現成規則欄寫明只看哪裡,壞寫法欄不再含移到新列的那半(S3 第一段)。"""
    import re as _re
    out = []
    if not ("VulnerableCryptoAlgorithm" in cell("DATA-83", 5) and "只看 Cipher" in cell("DATA-83", 5)):
        out.append("DATA-83 現成規則欄沒寫明 VulnerableCryptoAlgorithm 只看 Cipher")
    if "MessageDigest" in cell("DATA-83", 2):
        out.append("DATA-83 壞寫法還含 MessageDigest(雜湊那半該在 DATA-96)")
    if not ("SecretInSource" in cell("DATA-79", 5) and "只看 Gemini" in cell("DATA-79", 5)):
        out.append("DATA-79 現成規則欄沒寫明 SecretInSource 只看 Gemini 金鑰")
    if _re.search(r"API_KEY|const val", cell("DATA-79", 2)):
        out.append("DATA-79 壞寫法還含一般寫死秘密(那半該在 DATA-97)")
    bad82 = cell("DATA-82", 2)
    if "見 DATA-98" not in bad82 or _re.search(r'getInstance\("RSA', bad82):
        out.append("DATA-82 壞寫法要只用一句指向 DATA-98 帶過 RSA 無填充,不列成這列的壞寫法")
    return out


def _kt_batch2_row_problems(rows, cell):
    """範圍 3 的 18 列與範圍 2 的四條內建檢查(S3 第二段)。"""
    import re as _re
    out = []
    for rid, (name, owner) in _KT_BATCH2_ROWS.items():
        if rid not in rows:
            out.append(f"{rid} 不在型錄主表")
            continue
        if not rows[rid][1].startswith(name):
            out.append(f"{rid} 名稱不是「{name}」:{rows[rid][1]}")
        if owner not in rows[rid][5]:
            out.append(f"{rid} 現成規則欄沒寫管它的 {owner}")
    if "AGP 8.8.0" not in cell("DATA-95", 1):
        out.append("DATA-95 名稱沒標 AGP 8.8.0")
    for lid, rid in _KT_BATCH2_LINT.items():
        if not _re.search(rf"內建:(?:[A-Za-z0-9]+、)*{lid}(?![A-Za-z0-9])", cell(rid, 5)):
            out.append(f"{lid} 沒登在 {rid} 的現成規則欄(內建:前綴)")
    return out


def t_kt_catalog_security_lint_batch2():
    """[[Projects/Android資安靜態檢查補齊第二批_計劃]] S3:第二批型錄(範圍 1~3):DATA-83 寫明 VulnerableCryptoAlgorithm 只看 Cipher、
    DATA-79 寫明 SecretInSource 只看 Gemini 金鑰,兩列壞寫法不再含移到 DATA-96、DATA-97 的那半,DATA-82 只用一句指向 DATA-98;
    範圍 3 那張表的 18 列各在主表、名稱照表、現成規則欄寫管它的規則;四條漏登的內建檢查各登在該登的列;DATA-95 名稱帶 AGP 8.8.0;
    真型錄自檢 0 個問題、還沒逐列查證 0 列。判準來源:計劃範圍 1~3 原文(寫死在 _KT_BATCH2_ROWS、_KT_BATCH2_LINT)。
    翻紅釘:刪一列新列、DATA-83 壞寫法改回 MessageDigest、DATA-95 拿掉 AGP 8.8.0、SetWorldWritable 從 DATA-85 拿掉 → ①紅;
    新列漏查證紀錄 → ③紅;DATA-27 等七列的通電批次拿掉批四 → ①紅。"""
    print("t_kt_catalog_security_lint_batch2")
    m = _ktpack()
    check("★前置★ 判準表恰好 18 列、四條內建", len(_KT_BATCH2_ROWS) == 18 and len(_KT_BATCH2_LINT) == 4, "")
    probs = _kt_batch2_catalog_problems(m)
    check("① 三列縮範圍、18 列新列、四條內建檢查都照計劃登記", not probs, "\n".join(probs[:10]))
    selfp = m.catalog_problems(m.load_rules()) + m.situation_sample_problems()
    check("② 真型錄自檢 0 個問題", not selfp, str(selfp[:5]))
    unv = m.catalog_unverified()
    check("③ 還沒逐列查證是 0 列", unv == [], str(unv))
    print("  ✓ t_kt_catalog_security_lint_batch2")


# [[Projects/Android資安靜態檢查補齊第三批_計劃]] 範圍 1 的三列:(名稱開頭, 管它的, 通電批次)(寫死計劃原文,不從型錄算)
_KT_BATCH3_ROWS = {
    "UI-112": ("Compose 密碼欄只遮字沒設密碼鍵盤", "kt-compose-password-keyboard", "告警帶寫法=批一"),
    "DATA-99": ("Jackson 開全域預設型別", "kt-jackson-default-typing", "告警帶寫法=未接(規則在 rules-unwired/:樣本外誤報超過一成或量不夠)"),
    "DATA-100": ("通知放敏感資料", "", "表態對程式=批三;盲判席=批三"),
}


def _kt_batch3_catalog_problems(m):
    """型錄 → 第三批 S4 的問題清單(空=全過);m 是 _ktpack() 載入的模組(改壞實驗給複本)。"""
    out = []
    rows = m.main_rows()
    for rid, (name, owner, batch) in _KT_BATCH3_ROWS.items():
        if rid not in rows:
            out.append(f"{rid} 不在型錄主表")
            continue
        c = rows[rid]
        if not c[1].startswith(name):
            out.append(f"{rid} 名稱不是「{name}」:{c[1]}")
        if owner and owner not in c[5]:
            out.append(f"{rid} 現成規則欄沒寫管它的 {owner}")
        if c[9] != batch:
            out.append(f"{rid} 通電批次不是「{batch}」:{c[9]}")
    dts, dprobs = m.dt_table(m.CATALOG.read_text(encoding="utf-8"))
    out += [f"決策表讀不懂:{a} {b}" for a, b in dprobs]
    d57 = next((r for r in dts if r["id"] == "D-57"), None)
    if d57 is None:
        out.append("D-57 不在情境決策表")
    else:
        if "DATA-100" not in d57["checks"]:
            out.append(f"D-57 對應檢查不是 DATA-100:{d57['checks']}")
        if d57["evidence"] != {"main": None, "alt": None}:
            out.append(f"D-57 證據樣式要兩段都是(無):{d57['evidence']}")
    if (m.situation_dir() / "D-57.kt.txt").exists():
        out.append("D-57 有情境樣本檔(兩段(無)的列不放樣本)")
    return out


def t_kt_catalog_security_lint_batch3():
    """[[Projects/Android資安靜態檢查補齊第三批_計劃]] S4:UI-112、DATA-99、DATA-100 各在主表、名稱與通電批次照範圍 1 的表,
    D-57 在情境決策表、對應檢查是 DATA-100、證據樣式兩段(無)、沒有情境樣本檔;型錄自檢與情境樣本自檢都是 0 個問題。
    判準來源:計劃範圍 1、3 原文(寫死在 _KT_BATCH3_ROWS)。改壞:刪 UI-112 那列、多放一支 D-57 樣本 → ①紅。"""
    print("t_kt_catalog_security_lint_batch3")
    m = _ktpack()
    probs = _kt_batch3_catalog_problems(m)
    check("① 三列與 D-57 照計劃登記", not probs, "\n".join(probs[:10]))
    selfp = m.catalog_problems(m.load_rules()) + m.situation_sample_problems()
    check("② 真型錄自檢與情境樣本自檢 0 個問題", not selfp, str(selfp[:5]))
    mc = _ktpack(copy=True)
    t = mc.CATALOG.read_text(encoding="utf-8")
    mut = "\n".join(ln for ln in t.split("\n") if not ln.startswith("| UI-112 |"))
    check("★前置★ 刪列有套上", mut != t, "")
    mc.CATALOG.write_text(mut, encoding="utf-8")
    check("★改壞★ 刪 UI-112 那列要抓到", "UI-112 不在型錄主表" in _kt_batch3_catalog_problems(mc), "")
    mc.CATALOG.write_text(t, encoding="utf-8")
    (mc.situation_dir() / "D-57.kt.txt").write_text("// === bad x\nfoo()\n", encoding="utf-8")
    check("★改壞★ 多放 D-57 樣本要抓到", any("情境樣本檔" in p for p in _kt_batch3_catalog_problems(mc)), "")
    print("  ✓ t_kt_catalog_security_lint_batch3")


def _kt_drop_line(prefix):
    """改壞用:刪掉以 prefix 開頭的那一行(只刪第一處)。"""
    def f(t):
        i = t.find("\n" + prefix)
        return t if i < 0 else t[:i] + t[t.index("\n", i + 1):]
    return f


def _kt_line_sub(prefix, old, new):
    """改壞用:在以 prefix 開頭的那一行裡,把第一處 old 換成 new(別行不動)。"""
    def f(t):
        i = t.find("\n" + prefix)
        if i < 0:
            return t
        j = t.find("\n", i + 1)
        j = len(t) if j < 0 else j
        return t[:i] + t[i:j].replace(old, new, 1) + t[j:]
    return f


# [[Projects/Android資安靜態檢查補齊第二批_計劃]] S4 的判準:〈統計〉每個手寫的數(照真型錄現行寫法寫死在這裡,不從型錄或被測函式算),
# 各改成另一個數,型錄自檢都要抓到。(行首, 那行裡的「名稱 數」);名稱前的分隔(: 或 、)一起寫死,免得 B 對到 A+B
_KT_STATS_LINES = (
    ("- 總列數:", ("總列數:544",)),
    ("- 各主題:", ("API 51", "FLOW 32", "STATE 28", "CO 44", "UI 112", "ARCH 94", "DATA 100", "TEST 44", "PERF 39")),
    ("- 各級(列的級含該字母", ("A 242", "B 234", "C 68", "D 62")),
    ("- 各級(以第一個字母計", ("A 242", "B 204", "C 52", "D 46")),
    ("- 級的組合:", (":A 207", "、A+B 28", "、A+B+C 2", "、A+C 3", "、A+C+D 1", "、A+D 1", "、B 185", "、B+C 9", "、B+C+D 1",
                    "、B+D 9", "、C 48", "、C+D 4", "、D 46")),
    ("- 情境:", ("形狀類 434", "語意類 110")),
    ("- 待查證:", ("待查證:0 列", "規則代號待查 0 列", "來源待核對 0 列")),
    ("- 規則包條數:", ("規則包條數:227", "error 49", "warning 118", "info 12", "hint 48", "其中 27 條")),
    ("- 被會擋的規則守到的列數", (":131",)),
    ("- 出處不全的列:", ("列:15", "人裁的列:4")),
    ("- 逐列查證", ("\u3015):543 列",)),
    # [情境決策點窮舉與壞寫法要叫得出 S8] 新兩節的數
    ("- API 決策點:", ("公開名稱 434", "D-n 62", "撞名 4", "決策不問主表列 18", "決策不問代碼審 95", "無決策 266")),
    ("- 叫不出的壞寫法:", ("壞寫法:113 個", "規則 5", "範本 0", "代碼審 106", "不是寫法 2")),
)


def _kt_bump(item):
    """「名稱 數」裡最後一個整數加 1。"""
    import re as _re
    head, num, tail = _re.match(r"^(.*?)(\d+)(\D*)$", item).groups()
    return f"{head}{int(num) + 1}{tail}"


_KT_PEND_HEAD = "| 編號 | 待查的規則代號 | 待核對的來源 |\n|---|---|---|\n"
_KT_PEND_ROW = "| API-3 | IJ:示例(ID 待查) | — |\n"


def _kt_pend_seed(t, rows):
    """改壞用:主表 API-3 的現成規則加一個待查標記、統計的待查證與代號待查各加 1,〈待查證〉表頭後面接 rows。
    rows 給 _KT_PEND_ROW 時是一致狀態(自檢應該 0 問題);給別的就是只錯那一處。"""
    t = _kt_line_sub("| API-3 | async", "Sonar:S6315", "Sonar:S6315;IJ:示例(ID 待查)")(t)
    t = t.replace("- 待查證:0 列", "- 待查證:1 列", 1).replace("規則代號待查 0 列", "規則代號待查 1 列", 1)
    return t.replace(_KT_PEND_HEAD, _KT_PEND_HEAD + rows, 1)


_KT_STATS_MUTATIONS = (
    *((f"〈統計〉{item}", _kt_line_sub(prefix, item, _kt_bump(item))) for prefix, items in _KT_STATS_LINES for item in items),
    # 〈待查證〉清空之後(2026-11-09),下面幾個改壞先用 _kt_pend_seed 造一個「一致的待查狀態」(主表 API-3 帶待查、〈待查證〉列著它、
    # 統計加 1),再只動一處;種子本身要一致,t_kt_catalog_stats_consistent 的 ①b 驗
    ("待查證列著主表已解決的 DATA-27", lambda t: t.replace(_KT_PEND_HEAD, _KT_PEND_HEAD + "| DATA-27 | — | — |\n", 1)
        .replace("- 待查證:0 列", "- 待查證:1 列", 1)),
    ("待查證漏列主表還待查的 API-3", lambda t: _kt_pend_seed(t, "")),
    ("待查證來源格寫了主表沒有的待核對", lambda t: _kt_pend_seed(t, "| API-3 | IJ:示例(ID 待查) | X(未開頁核對) |\n")),
    ("待查證代號格寫 — 但主表還待查", lambda t: _kt_pend_seed(t, "| API-3 | — | — |\n")),
    # 代碼審 r3 審查甲三 1:只寫編號一格的列不准讓自檢崩,要照格子空著報
    ("待查證只寫編號一格", lambda t: _kt_pend_seed(t, "| API-3 |\n")),
    ("待查證編號重複", lambda t: _kt_pend_seed(t, _KT_PEND_ROW + _KT_PEND_ROW)),
)


def t_kt_catalog_stats_consistent():
    """[[Projects/Android資安靜態檢查補齊第二批_計劃]] S4:型錄〈統計〉手寫的數(總列數、各主題、各級、級的組合、情境、出處不全與人裁、
    規則包各等級與不接閘、被會擋的規則守到的列數、逐列查證、待查證)要等於重數的值,〈待查證〉要跟主表雙向一致(該列的都列、
    已解決的不列、兩格寫不寫內容跟主表一致、編號不重複、少寫格子不崩)。判準住在型錄自檢 check.py 的 stats_problems、
    pending_problems(接在 catalog_problems,推送前的規則包自檢與 --catalog-only 都會跑);本測試只驗它:真型錄這兩類問題 0 筆,
    _KT_STATS_MUTATIONS 每一個寫死的改壞(〈統計〉每個數各加 1,〈待查證〉六種)都讓自檢多報、不丟例外。
    翻紅釘:stats_problems 少核對任何一個數、pending_problems 只判單向、不比格子、不報重複、少格就崩 → ②對應那一項紅;
    沒接進 catalog_problems → ②全紅。"""
    import shutil
    print("t_kt_catalog_stats_consistent")
    m = _ktpack(copy=True)                       # 改壞寫進複本,同鄰居的改壞實驗
    try:
        rules = m.load_rules()
        text = m.CATALOG.read_text(encoding="utf-8")
        base = m.catalog_problems(rules)
        mine = [p for p in base if "〈統計〉" in p[1] or "待查證" in p[1]]
        check("① 真型錄:〈統計〉〈待查證〉這兩類自檢問題 0 筆", not mine, str(mine[:10]))
        seed = _kt_pend_seed(text, _KT_PEND_ROW)
        m.CATALOG.write_text(seed, encoding="utf-8")
        got_seed = m.catalog_problems(rules)
        check("①b 改壞用的待查種子本身一致(套上了、自檢沒多報)", seed != text and len(got_seed) == len(base),
              str([p for p in got_seed if p not in base][:3]))
        for label, fn in _KT_STATS_MUTATIONS:
            mut = fn(text)
            check(f"★前置★ 改壞「{label}」有套上", mut != text, "")
            m.CATALOG.write_text(mut, encoding="utf-8")
            try:
                got = m.catalog_problems(rules)
            except Exception as e:   # 崩了也要記成這一項紅,不讓整支測試中斷
                got = None
                err = repr(e)
            check(f"② 改壞「{label}」型錄自檢多報、不丟例外", got is not None and len(got) > len(base),
                  err if got is None else str([p for p in got if p not in base][:3]))
    finally:
        shutil.rmtree(m.CATALOG.parents[2], ignore_errors=True)
    print("  ✓ t_kt_catalog_stats_consistent")


def t_linter_catalog_android_security_lint():
    """[S1] linter 目錄〈Android Lint 與 Compose lint 標準接法〉第 1 步的 kotlin 圍欄,`dependencies` 區塊裡有
    `lintChecks("com.android.security.lint:lint:1.0.4")`,同一步的文字寫出「AGP 8.5.1」與刪掉 lint-baseline.xml 重產的說明
    ([[Projects/Android資安與崩潰靜態檢查補齊_計劃]] 範圍 1)。判準來源:官方 README 安裝法(lintChecks 那行)、Google Maven
    maven-metadata.xml 的 latest 1.0.4、建置檔 lintVersion 31.5.1 換算 AGP 8.5.1。
    翻紅釘:那行放在 android { } 或圍欄外 → ①紅;版本寫成 <版本> → ①紅;拿掉 AGP 句 → ②紅;拿掉刪基準線重產句 → ③紅。"""
    print("t_linter_catalog_android_security_lint")
    doc = (Path(GRAPHCTL).resolve().parents[1] / "docs" / "lumos-toolchain-knowledge" / "Systems" / "linter精選目錄.md").read_text(
        encoding="utf-8")
    sec = doc.split("### Android Lint 與 Compose lint 標準接法", 1)
    check("★前置★ 找得到那一節", len(sec) == 2, "")
    body = sec[1].split("\n### ", 1)[0] if len(sec) == 2 else ""
    step1 = body.split("\n1. ", 1)[1].split("\n2. ", 1)[0] if "\n1. " in body else ""
    check("★前置★ 找得到第 1 步", bool(step1), body[:200])
    fence = step1.split("```kotlin", 1)[1].split("```", 1)[0] if "```kotlin" in step1 else ""
    check("★前置★ 第 1 步有 kotlin 圍欄", bool(fence), step1[:200])
    dep, depth, inside = [], 0, False
    for ln in fence.splitlines():
        s = ln.strip()
        if not inside and depth == 0 and s.startswith("dependencies") and s.endswith("{"):
            inside, depth = True, 1
            continue
        if inside:
            depth += s.count("{") - s.count("}")
            if depth <= 0:
                inside = False
                continue
            dep.append(s)
    check("① dependencies 區塊有資安包那一行(版本 1.0.4)", 'lintChecks("com.android.security.lint:lint:1.0.4")' in dep, str(dep))
    prose = step1.replace(fence, "")
    check("② 同一步的文字寫出 AGP 8.5.1", "AGP 8.5.1" in prose, prose[-600:])
    check("③ 同一步的文字寫出刪掉 lint-baseline.xml 重產", "刪掉" in prose and "lint-baseline.xml" in prose and "重產" in prose,
          prose[-600:])
    print("  ✓ t_linter_catalog_android_security_lint")


def _detekt_real_bin():
    """找真的 detekt 1.23.8;CI 一定要有(計劃範圍 6:CI 下載釘版本),本機沒有或版本不對回 None。"""
    import os as _os
    import shutil as _sh
    import subprocess as sp
    det = _os.environ.get("LUMOS_DETEKT") or _sh.which("detekt")
    ver = ""
    if det:
        try:
            ver = sp.run([det, "--version"], capture_output=True, text=True, timeout=120).stdout.strip()
        except (OSError, sp.TimeoutExpired):
            ver = ""
    if ver != "1.23.8":
        if _os.environ.get("CI"):
            check("CI 上一定要有 detekt 1.23.8(.github/actions/test-tools/action.yml 下載釘版本)", False, f"找到 {det!r} 版本 {ver!r}")
        return None
    return det


def t_lint_new_detekt_real_two_files():
    """[S8] 真的 detekt 1.23.8 與共用 Android 設定、不給型別參數:一次改兩支 kt 檔(其中一支新增一處 GlobalScope 裸用),
    新增告警閘擋下那一條。本機沒裝印略過;CI 用共用動作一定有裝。"""
    import shlex as _shlex
    det = _detekt_real_bin()
    cfg = Path(GRAPHCTL).resolve().parents[1] / "configs" / "detekt" / "android.yml"
    if not det:
        check("S8 靜態那半:共用 Android 設定存在", cfg.is_file(), str(cfg))
        print("    (本機沒有 detekt 1.23.8,略過真跑;CI 下載釘版本會跑)")
        return
    m = _lng_module()
    root, git = _lng_repo("gctl-lndetreal-")
    cmd = (f"{_shlex.quote(det)} --input {{LINT_FILES_CSV}} --build-upon-default-config "
           f"--config {_shlex.quote(str(cfg))} --report sarif:{{LINT_SARIF_OUT}}")
    _lng_declare(root, [cmd], ext="kt")
    src = root / "app" / "src" / "main" / "kotlin" / "app"
    src.mkdir(parents=True)
    hdr = "package app\n\nimport kotlinx.coroutines.GlobalScope\nimport kotlinx.coroutines.launch\n\n"
    (src / "A.kt").write_text(hdr + "fun startA(work: () -> Unit) {\n    work()\n}\n", encoding="utf-8")
    (src / "B.kt").write_text(hdr + "fun startB(work: () -> Unit) {\n    work()\n}\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (src / "A.kt").write_text(hdr + "fun startA(work: () -> Unit) {\n    work()\n    work()\n}\n", encoding="utf-8")
    (src / "B.kt").write_text(hdr + "fun startB(work: () -> Unit) {\n    GlobalScope.launch { work() }\n}\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "新增一處 GlobalScope")
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    hit = [c for c in v["new"] if str(c.get("rule")).endswith("GlobalCoroutineUsage")]
    check("S8 真 detekt 有跑(兩支檔一起送、沒有拒跑)", v["ran"] == [cmd] and not v["autopass"],
          f"{v['status']} {v.get('autopass_reason')}")
    check("S8 擋下新增的 GlobalScope 裸用(在 B.kt)", v["blocked"] is True and [c["file"] for c in hit] == ["app/src/main/kotlin/app/B.kt"],
          str(v["new"]))
    print("  ✓ t_lint_new_detekt_real_two_files")


def t_lint_block_message_shows_fix():
    """擋下訊息要把規則訊息印到 120 字:規則包訊息「[編號] 錯在哪;改用 <修法>」的修法在後半段,
    截在 70 字會把修法切掉(2026-11-05 實驗專案實跑看到)。"""
    import contextlib
    import io
    m = _lng_module()
    msg = "[API-15]response.body()!! 沒先看 isSuccessful,伺服器回 4xx/5xx 時會崩潰;改成先判 isSuccessful 再取 body,失敗走 errorBody"
    check("★前提★ 這條訊息超過 70 字、不超過 120 字", 70 < len(msg) <= 120, str(len(msg)))
    v = {"lint_new": {"new": [{"file": "A.kt", "line": 3, "rule": "kt-retrofit-body-bang", "message": msg}]}}
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
        m._cl_say_lint_block("1 條新增告警", v, "main", "0" * 40)
    check("擋下訊息印出修法(訊息全文)", msg in buf.getvalue(), buf.getvalue()[:300])


def t_rulepack_sample_dir_skips_risk_scan():
    """規則包樣本故意埋壞寫法:風險分級、棧別題、新增告警閘(共用 _stack_changed_ok)都不把它們當產品碼,
    每支檔有家也用本 repo 設定的 node_home.ignore 略過;一般 kt 檔與消費專案裡長得像的路徑照掃。"""
    import json as _j
    m = _lng_module()
    smp = "configs/ast-grep/kotlin-android/samples/bad/kt-x/src/main/kotlin/X.kt"
    check("樣本不當產品碼掃", m._stack_changed_ok(smp) is False, smp)
    check("★對照★ 一般 kt 檔照掃", m._stack_changed_ok("app/src/main/kotlin/X.kt") is True, "")
    check("★對照★ 別的 samples 目錄照掃(只認規則包那一層)", m._stack_changed_ok("app/samples/bad/X.kt") is True, "")
    cfg = _j.loads((Path(GRAPHCTL).resolve().parents[1] / ".lumos" / "config.json").read_text(encoding="utf-8"))
    ig = (cfg.get("node_home") or {}).get("ignore") or []
    check("每支檔有家略過規則包樣本", m._cochange_excluded(smp, ig), str(ig))
    check("★對照★ 規則包自檢程式本身不略過(它要有家)", not m._cochange_excluded("configs/ast-grep/kotlin-android/check.py", ig), str(ig))

def t_pitfalls_pushed_mainline():
    """[S4] pitfalls --json 給了 --pushed-ref 才輸出 pushed_mainline:main、master、遠端 HEAD 指的分支、標籤、空字串 → true(照全套);
    其他分支 → false;沒給旗標不輸出這個欄位。沒有任何遠端追蹤 ref 時推 main 也是 true(固定名;Projects/推送只跑受影響測試_計劃)。"""
    import json as _j, subprocess as _sp
    d, kg, _p = _sc_setup("pushed-mainline")
    (d / "a.txt").write_text("x\n")
    _sg_commit(d, "a")
    def pf(*extra):
        r = run(kg, "pitfalls", "--diff", "HEAD~1..HEAD", "--no-lint", "--json", "--repo", str(d), *extra)
        try:
            return _j.loads(r.stdout), r.stdout[:200] + r.stderr[:200]
        except ValueError:
            return {}, r.stdout[:200] + r.stderr[:200]
    dd, o = pf()
    check("沒給 --pushed-ref 不輸出 pushed_mainline", "pushed_mainline" not in dd and dd != {}, o)
    for ref, want in (("refs/heads/main", True), ("refs/heads/master", True), ("refs/heads/feat/x", False),
                      ("refs/heads/feature/main", False), ("refs/tags/v1", True), ("", True)):
        dd, o = pf("--pushed-ref", ref)
        check(f"--pushed-ref {ref!r} → pushed_mainline {want}", dd.get("pushed_mainline") is want, o)
    # 遠端 HEAD 指向 trunk:推 trunk 也算主線
    _sp.run(["git", "-C", str(d), "remote", "add", "origin", str(d)], capture_output=True)
    head = _sp.run(["git", "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    _sp.run(["git", "-C", str(d), "update-ref", "refs/remotes/origin/trunk", head], capture_output=True)
    _sp.run(["git", "-C", str(d), "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk"], capture_output=True)
    dd, o = pf("--pushed-ref", "refs/heads/trunk")
    check("遠端 HEAD 指的 trunk → pushed_mainline true", dd.get("pushed_mainline") is True, o)
    dd, o = pf("--pushed-ref", "refs/heads/feat/x")
    check("★對照★ 有遠端 HEAD 時其他分支仍是 false", dd.get("pushed_mainline") is False, o)


def t_pitfalls_suite_computed():
    """[S5] _test_suite_for_range 回 computed:改動清單算得出(含守衛檔提早回 full)為 true,git 失敗為 false;
    pitfalls --json 照抄成 suite_computed。"""
    import json as _j
    m = _load_lumos_inproc()
    d, kg, _p = _sc_setup("suite-computed")
    (d / "governance").mkdir(exist_ok=True)
    (d / "governance" / "anchor-baseline.json").write_text("{}\n")
    _sg_commit(d, "guard")
    r = m._test_suite_for_range(d, "HEAD~1..HEAD")
    check("守衛檔提早回 full 時 computed 為 true", r.get("computed") is True and r["suite"] == "full", str(r))
    r = m._test_suite_for_range(d, "deadbeef..cafebabe")
    check("範圍算不出來時 computed 為 false", r.get("computed") is False, str(r))
    out = run(kg, "pitfalls", "--diff", "HEAD~1..HEAD", "--no-lint", "--json", "--repo", str(d))
    try:
        dd = _j.loads(out.stdout)
    except ValueError:
        dd = {}
    check("pitfalls --json 輸出 suite_computed true", dd.get("suite_computed") is True, out.stdout[:200])
    # 讀端直接索引(代碼審 r1 架構對齊席):範圍判定漏帶 computed 時 pitfalls 要失敗(掛鉤拿不到 JSON 就照全套),不能默認成「算得出來」
    _orig = m._test_suite_for_range
    m._test_suite_for_range = lambda *a, **k: {"suite": "full", "code": ["app/a.py"], "light_ok": True, "graph": False, "reason": "x"}
    try:
        try:
            got = m._pitfall_diff_collect("HEAD~1..HEAD", d, no_lint=True)
            got_s = repr(got)[:200]
            raised = False
        except KeyError:
            raised, got_s = True, "KeyError"
    finally:
        m._test_suite_for_range = _orig
    check("範圍判定漏帶 computed → pitfalls 失敗(KeyError),不默認算得出來", raised, got_s)


def _ppfb_harness(name, lumos_src=None):
    """推功能分支本機不跑全套(Projects/推送只跑受影響測試_計劃)的掛鉤測試共用場景:同 t_prepush_docs_and_light_run_subset 的假執行器
    (把參數記到 repo 外的檔)、假自主迴圈測試;lumos_src 給了就用它當 scripts/lumos(模擬舊版)。回 (d, push, g, alog, kg)。
    push(lines) 的 lines 是掛鉤 stdin 的每一行 (本機ref, 本機sha, 遠端ref, 遠端sha)。"""
    import subprocess as _sp, os as _os
    hook = str(Path(__file__).resolve().parent / "hooks" / "pre-push")
    lumos_real = str(Path(__file__).resolve().parent / "lumos")
    d, kg, _p = _sc_setup(name)
    (d / "skills" / "lumos-project-notes").mkdir(parents=True)
    (d / "scripts").mkdir(exist_ok=True)
    if lumos_src is None:
        (d / "scripts" / "lumos").symlink_to(lumos_real)
    else:
        (d / "scripts" / "lumos").write_text(lumos_src, encoding="utf-8")
        (d / "scripts" / "lumos").chmod(0o755)
    argl = d.parent / "runner-args.log"
    (d / "scripts" / "test_lumos.py").write_text(
        '# 假執行器:認得 "--shard"、"--suite" 與 "--graph";把每次的參數記一行;keys 那趟回 0\n'
        "import sys\n"
        f"open({str(argl)!r}, 'a').write(' '.join(sys.argv[1:]) + '\\n')\n")
    alog = d.parent / "autoloop-args.log"
    (d / "scripts" / "test_autonomous_loop.py").write_text(
        "import sys\n# 這支假測試測的是 other_mod\n"
        f"open({str(alog)!r}, 'a').write(' '.join(sys.argv[1:]) + '\\n')\n")
    (d / "app").mkdir()
    (d / "app" / "main.py").write_text("def foo():\n    return 1\n")
    _sg_commit(d, "harness")
    def g(*a):
        return _sp.run(["git", "-C", str(d), *a], capture_output=True, text=True).stdout.strip()
    def push(lines):
        env = dict(_os.environ)
        env["GIT_DIR"] = str(d / ".git")
        env["LUMOS_TEST_SHARDS"] = "2"
        argl.write_text("")
        alog.write_text("")
        stdin = "".join(f"{a} {b} {c} {e}\n" for a, b, c, e in lines)
        r = _sp.run(["bash", hook], cwd=str(d), input=stdin, capture_output=True, text=True, env=env)
        return r, argl.read_text().splitlines()
    return d, push, g, alog, kg


def _ppfb_change(d, g):
    """在 app/main.py 改一個頂層函式(一般程式改動,原本判全套)→ (base, head)。"""
    base = g("rev-parse", "HEAD")
    (d / "app" / "main.py").write_text("def foo():\n    return 2\n")
    _sg_commit(d, "change foo")
    return base, g("rev-parse", "HEAD")


_PPFB_MSG = "全套由 PR 的 CI 跑"


def t_prepush_feature_branch_skips_full():
    """[S1] 推功能分支、原本判全套 → 只跑文件子集加關鍵字子集,迴圈後只印一次「全套由 PR 的 CI 跑」,不印「CI 會跑全套當後盾」。"""
    d, push, g, _alog, _kg = _ppfb_harness("ppfb-skip")
    base, head = _ppfb_change(d, g)
    r, calls = push([("refs/heads/feat", head, "refs/heads/feat", base)])
    check("功能分支:每一趟都帶 --suite(沒有全套那一趟)", r.returncode == 0 and calls and all("--suite" in c for c in calls), f"rc={r.returncode}\n{calls}\n{r.stderr[-600:]}")
    check("功能分支:有關鍵字子集那一趟(關鍵字含 foo)", any("--suite keys" in c and "foo" in c for c in calls), str(calls))
    check("功能分支:說明只印一次、講明全套由 PR 的 CI 跑", r.stderr.count("推功能分支:") == 1 and _PPFB_MSG in r.stderr, r.stderr[-600:])
    check("功能分支:不再印「CI 會跑全套當後盾」", "CI 會跑全套當後盾" not in r.stderr and "CI 會兜底" not in r.stderr, r.stderr[-600:])


def t_prepush_feature_branch_failclosed():
    """[S2] 推 main 照舊全套、不印降級那行;功能分支但 suite_computed 為 false(算不出範圍)也照全套。"""
    d, push, g, _alog, _kg = _ppfb_harness("ppfb-main")
    base, head = _ppfb_change(d, g)
    r, calls = push([("refs/heads/main", head, "refs/heads/main", base)])
    check("推 main:執行器不帶 --suite(全套)", r.returncode == 0 and calls and all("--suite" not in c for c in calls), f"rc={r.returncode}\n{calls}\n{r.stderr[-500:]}")
    check("推 main:不印降級那行", _PPFB_MSG not in r.stderr, r.stderr[-400:])
    check("推 main 全套:開跑提示不再勸 --no-verify(代碼審 r1 正確性、合約圖譜席)", "推送前先跑全部測試" in r.stderr and "嫌久可" not in r.stderr and "CI 會兜底" not in r.stderr, r.stderr[-400:])
    # 算不出範圍(suite_computed false):功能分支也照全套。用一份把 computed 都改成 false 的 lumos 模擬
    src = (Path(__file__).resolve().parent / "lumos").read_text(encoding="utf-8").replace('"computed": True', '"computed": False')
    d2, push2, g2, _a2, _kg = _ppfb_harness("ppfb-uncomputed", lumos_src=src)
    b2, h2 = _ppfb_change(d2, g2)
    r2, calls2 = push2([("refs/heads/feat", h2, "refs/heads/feat", b2)])
    check("算不出範圍:功能分支照全套、不印降級那行", r2.returncode == 0 and calls2 and all("--suite" not in c for c in calls2) and _PPFB_MSG not in r2.stderr, f"rc={r2.returncode}\n{calls2}\n{r2.stderr[-400:]}")


def t_prepush_feature_branch_mixed_with_main():
    """[S3] 同一次推送有 main 也有功能分支 → 全套、不印降級那行。"""
    d, push, g, _alog, _kg = _ppfb_harness("ppfb-mixed")
    base, head = _ppfb_change(d, g)
    r, calls = push([("refs/heads/feat", head, "refs/heads/feat", base), ("refs/heads/main", head, "refs/heads/main", base)])
    check("混推:執行器不帶 --suite(全套)", r.returncode == 0 and calls and all("--suite" not in c for c in calls), f"rc={r.returncode}\n{calls}\n{r.stderr[-500:]}")
    check("混推:不印降級那行", _PPFB_MSG not in r.stderr, r.stderr[-400:])
    # 判主線看的是推去的目的地(遠端 ref),不是本機分支名(代碼審 r2 通才席:各案例本機與遠端同名,改看本機 ref 照綠)
    r2, calls2 = push([("refs/heads/feat", head, "refs/heads/main", base)])
    check("本機 feat 推到遠端 main(feat:main):照全套、不印降級那行", r2.returncode == 0 and calls2 and all("--suite" not in c for c in calls2) and _PPFB_MSG not in r2.stderr, f"rc={r2.returncode}\n{calls2}\n{r2.stderr[-400:]}")
    r3, calls3 = push([("refs/heads/main", head, "refs/heads/feat", base)])
    check("★對照★ 本機 main 推到遠端 feat(main:feat):降成子集", r3.returncode == 0 and calls3 and all("--suite" in c for c in calls3) and _PPFB_MSG in r3.stderr, f"rc={r3.returncode}\n{calls3}\n{r3.stderr[-400:]}")


def t_prepush_feature_branch_light_ok_false():
    """[S6] 功能分支夾了既非文件也非程式的檔(skills/ 底下,light_ok 為 false)也降成子集;★對照★ 同樣改動推 main 是全套。"""
    d, push, g, _alog, _kg = _ppfb_harness("ppfb-lightok")
    base = g("rev-parse", "HEAD")
    (d / "app" / "main.py").write_text("def foo():\n    return 3\n")
    (d / "skills" / "lumos-project-notes" / "x.md").write_text("# skill\n")
    _sg_commit(d, "code + skill file")
    head = g("rev-parse", "HEAD")
    r, calls = push([("refs/heads/feat", head, "refs/heads/feat", base)])
    check("功能分支夾 skills 檔(light_ok 假):照樣只跑子集", r.returncode == 0 and calls and all("--suite" in c for c in calls), f"rc={r.returncode}\n{calls}\n{r.stderr[-500:]}")
    r2, calls2 = push([("refs/heads/main", head, "refs/heads/main", base)])
    check("★對照★ 同樣改動推 main:全套", r2.returncode == 0 and calls2 and all("--suite" not in c for c in calls2), f"{calls2}")


def t_prepush_feature_branch_already_light():
    """[S6] 後半(代碼審 code-推送只跑受影響測試 r1 合約圖譜席):原本就判 light(風險低計劃落點內的小改動、push-check 印 light)的功能分支推送,
    照 light 跑 docs + keys,不印「推功能分支:」降級那行。從 t_prepush_docs_and_light_run_subset 拆出(那支加這段會超過每支 180 秒上限)。"""
    d, push, g, _alog, kg = _ppfb_harness("ppfb-light")
    hm = kg / "Systems" / "Home.md"   # _sc_setup 建的那篇(管 tests/test_x.py)
    hm.write_text(hm.read_text(encoding="utf-8").replace("  - tests/test_x.py\n", "  - tests/test_x.py\n  - app/main.py\n"), encoding="utf-8")
    _sg_commit(d, "home owns app/main.py")
    base, head = _ppfb_change(d, g)
    r, calls = push([("refs/heads/feat", head, "refs/heads/feat", base)])
    ks = [c for c in calls if "--suite keys --keys" in c]
    check("(現場成立)push-check 判 light", "改動風險分級:light" in r.stderr, r.stderr[-600:])
    check("(現場成立)原本就判 light 的功能分支:跑 docs + keys", r.returncode == 0 and len(ks) == 2 and all("--suite" in c for c in calls), f"rc={r.returncode}\n{calls}\n{r.stderr[-400:]}")
    check("原本就判 light:不印「推功能分支:」降級那行", "推功能分支:" not in r.stderr, r.stderr[-600:])


def t_prepush_feature_branch_autoloop():
    """[S7] 功能分支降成子集、改到的名字出現在自主迴圈測試裡(autoloop_full)→ 自主迴圈整支跑;沒出現 → 只跑讀真 CLAUDE.md 那條。"""
    d, push, g, alog, _kg = _ppfb_harness("ppfb-autoloop")
    base, head = _ppfb_change(d, g)
    r, _c = push([("refs/heads/feat", head, "refs/heads/feat", base)])
    check("沒提到 foo:自主迴圈只跑 -k real_claude_md", r.returncode == 0 and alog.read_text().strip() == "-k real_claude_md", repr(alog.read_text()) + r.stderr[-300:])
    af = d / "scripts" / "test_autonomous_loop.py"
    af.write_text(af.read_text().replace("other_mod", "other_mod 與 foo"))
    r2, _c2 = push([("refs/heads/feat", head, "refs/heads/feat", base)])
    check("提到 foo:自主迴圈整支跑(不帶 -k)", r2.returncode == 0 and alog.read_text().strip() == "", repr(alog.read_text()) + r2.stderr[-300:])


def _pqk_repo(name):
    """推送挑測試的關鍵字測試共用的小 repo:有一支程式、一支測試總檔、技能檔、自主迴圈測試。回 (d, change)。
    change({路徑: 內容}) 寫檔並提交,回這次提交的範圍字串。"""
    import subprocess as _sp
    d = Path(tempfile.mkdtemp(prefix=f"gctl-{name}-")).resolve() / "demo"
    first = {"app/main.py": "def foo():\n    return 1\n", "scripts/test_lumos.py": "def t_one():\n    pass\n",
             "scripts/test_autonomous_loop.py": "class T:\n    def test_a(self):\n        pass\n",
             "skills/csharp-idioms/SKILL.md": "# 規則\n", "skills/lumos-project-notes/commands/06-代碼審與推送.md": "# 推送\n",
             ".github/workflows/ci.yml": "on: push\n", "governance/code-loop/x.json": "{}\n", "docs/a.md": "# a\n"}

    def git(*a):
        return _sp.run(["git", "-C", str(d), *a], capture_output=True, text=True, check=True).stdout.strip()

    def change(files):
        for rel, body in files.items():
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / rel).write_text(body, encoding="utf-8")
        git("add", "-A")
        git("commit", "-qm", "x")
        return "HEAD~1..HEAD"
    d.mkdir()
    git("init", "-q")
    git("commit", "-q", "--allow-empty", "-m", "init")
    change(first)
    return d, change


def _pqk_json(d, rng):
    """真的跑 lumos pitfalls --diff <範圍> --json,回那份 dict。"""
    import json as _j, subprocess as _sp
    r = _sp.run([sys.executable, GRAPHCTL, "pitfalls", "--diff", rng, "--json", "--repo", str(d)], cwd=str(d), capture_output=True, text=True)
    try:
        return _j.loads(r.stdout)
    except ValueError:
        return {"err": r.stdout[-300:] + r.stderr[-300:]}


def t_affected_keys_survive_guard_files():
    """[S10] 同時改到守衛檔(代碼審留痕)與程式檔時,關鍵字照樣抽得到;全套與 light_ok 的判斷不變。
    重放 14 次過審分支的推送,修之前關鍵字全部是空的(Projects/推送排隊與挑測試修復_計劃)。
    翻紅釘:碰到守衛檔時不交出檔清單 → 第一條紅。"""
    print("t_affected_keys_survive_guard_files")
    d, change = _pqk_repo("pqk-guard")
    r = _pqk_json(d, change({"app/main.py": "def foo():\n    return 2\n", "governance/code-loop/x.json": '{"a": 1}\n'}))
    ks = r.get("affected_keys") or []
    check("S10 守衛檔加程式檔:關鍵字有 foo 與 main", {"foo", "main"} <= set(ks), r.get("err") or ks)
    check("S10 照舊判全套、light_ok 是假、算得出範圍", (r.get("suite"), r.get("light_ok"), r.get("suite_computed")) == ("full", False, True), r)
    r2 = _pqk_json(d, change({"governance/code-loop/x.json": '{"a": 2}\n'}))
    check("★對照★ 只改守衛檔:沒有程式可抽,關鍵字是空的(留痕檔自己不算)", r2.get("affected_keys") == [] and r2.get("suite") == "full", r2)
    r3 = _pqk_json(d, change({"docs/a.md": "# b\n"}))
    check("★對照★ 純文件:關鍵字照舊是空的、suite 是 docs", r3.get("affected_keys") == [] and r3.get("suite") == "docs", r3)


def t_affected_keys_cover_tests_and_skills():
    """[S11] 測試檔、技能檔、設定檔也抽得到關鍵字:改到的測試名、技能檔名與它的資料夾名;中文檔名抽不出字時還有技能名那一層。
    翻紅釘:資料夾名那一層拿掉 → 技能與設定檔兩條紅;技能名那一層拿掉 → 中文檔名那條紅。"""
    print("t_affected_keys_cover_tests_and_skills")
    d, change = _pqk_repo("pqk-kinds")
    ks = _pqk_json(d, change({"scripts/test_lumos.py": "def t_one():\n    pass\n\n\ndef t_two():\n    pass\n"})).get("affected_keys") or []
    check("S11 改測試檔:關鍵字有新增的測試名", "t_two" in ks, ks)
    body = 'def t_emb():\n    s = """\nimport os\nx = 1\n"""\n    y = 1\n    assert %s\n'
    change({"scripts/test_emb.py": body % "s"})
    ks = _pqk_json(d, change({"scripts/test_emb.py": body % "not s"})).get("affected_keys") or []
    check("S11 改在內嵌腳本(字串裡有頂格的字)之後:改到的測試名照樣抽得到", "t_emb" in ks, ks)
    ks = _pqk_json(d, change({"skills/csharp-idioms/SKILL.md": "# 規則二\n"})).get("affected_keys") or []
    check("S11 改技能檔:有檔名也有資料夾名", {"SKILL", "csharp-idioms"} <= set(ks), ks)
    ks = _pqk_json(d, change({"skills/lumos-project-notes/commands/06-代碼審與推送.md": "# 推送二\n"})).get("affected_keys") or []
    check("S11 技能子資料夾的中文檔名:還有技能名那一層", "lumos-project-notes" in ks, ks)
    ks = _pqk_json(d, change({".github/workflows/ci.yml": "on: pull_request\n"})).get("affected_keys") or []
    check("S11 設定檔:檔名太短時還有資料夾名", "workflows" in ks, ks)


def t_autoloop_full_unchanged_by_new_keys():
    """[S18] 關鍵字變多之後,自主迴圈測試要不要整支跑跟修之前一樣:守衛檔命中、只改測試檔時照舊整支跑。
    翻紅釘:改用新的關鍵字判 → 前兩條紅。"""
    print("t_autoloop_full_unchanged_by_new_keys")
    d, change = _pqk_repo("pqk-autoloop")
    body = "class T:\n    def test_a(self):\n        assert 1\n"
    r = _pqk_json(d, change({"scripts/test_autonomous_loop.py": body, "governance/code-loop/x.json": '{"a": 1}\n'}))
    check("S18 改自主迴圈測試加守衛檔:照舊整支跑", r.get("autoloop_full") is True, r)
    r = _pqk_json(d, change({"app/main.py": "def foo():\n    return 3\n", "governance/code-loop/x.json": '{"a": 2}\n'}))
    check("S18 程式檔加守衛檔:照舊整支跑", r.get("autoloop_full") is True and "foo" in (r.get("affected_keys") or []), r)
    r = _pqk_json(d, change({"app/main.py": "def foo():\n    return 4\n"}))
    check("★對照★ 只改程式檔、名字沒出現在那支測試:照舊不整支跑", r.get("autoloop_full") is False, r)


def _pq_env(home, **kw):
    """排隊測試的環境:假家目錄,拿掉執行器設的內部標記與雲端變數(不拿掉就根本不排)。"""
    env = {k: v for k, v in _os_mod.environ.items() if k not in ("LUMOS_PUSH_QUEUE_HELD", "LUMOS_PUSH_QUEUE_WAIT", "CI", "GITHUB_ACTIONS")}
    env["HOME"] = str(home)
    env.update(kw)
    return env


def _pq_home(name):
    home = Path(tempfile.mkdtemp(prefix=f"gctl-{name}-")).resolve() / "home"
    home.mkdir()
    return home


def _pq_start(home, what="推送檢查", **kw):
    """另開一支程序排隊(負載當 0,免得機器忙時在等負載);拿到印 got、沒拿到印 none,然後睡著。"""
    import subprocess as _sp
    code = ("import importlib.util, sys, time\n"
            f"s = importlib.util.spec_from_file_location('push_queue', {str(Path(GRAPHCTL).resolve().parent / 'push_queue.py')!r})\n"
            "m = importlib.util.module_from_spec(s); s.loader.exec_module(m)\n"
            f"fd = m.acquire({what!r}, load=lambda: 0)\n"
            "print('got' if fd is not None else 'none', flush=True)\n"
            "time.sleep(900)\n")
    return _sp.Popen([sys.executable, "-c", code], stdout=_sp.PIPE, stderr=_sp.PIPE, text=True, env=_pq_env(home, **kw))


def _pq_stop(*ps):
    for p in ps:
        if p.poll() is None:
            p.kill()
        p.communicate()


def _pq_line(p):
    """讀那支程序標準輸出的第一行與用掉的秒數。"""
    import time as _tm
    t0 = _tm.time()
    return p.stdout.readline().strip(), _tm.time() - t0


def _pq_free(home, secs=0):
    """鎖現在(最多等 secs 秒)拿不拿得到;拿到馬上放。"""
    import fcntl as _f, time as _tm
    end = _tm.time() + secs
    while True:
        with open(home / ".cache" / "lumos" / "push-queue.lock", "a+b") as fh:
            try:
                _f.flock(fh, _f.LOCK_EX | _f.LOCK_NB)
                return True
            except BlockingIOError:
                pass
        if _tm.time() >= end:
            return False
        _tm.sleep(0.1)


def _pq_need():
    _need_src("scripts/push_queue.py")
    if _load_push_queue()._flock_fn() is None:
        raise _SrcOnly("沒有核心檔案鎖的平台,這段沒驗到")


def t_push_queue_waits_and_names_holder():
    """[S1] 鎖被別人拿著時會等、講出在等誰;對方放掉就拿到。等很久時每分鐘印一次(用假時鐘)。
    翻紅釘:沒拿到也照樣回拿到 → 第一條紅;持有者沒寫進鎖檔 → 第二條紅。"""
    print("t_push_queue_waits_and_names_holder")
    _pq_need()
    home, ps = _pq_home("pq-wait"), []
    try:
        a = _pq_start(home)
        ps.append(a)
        check("★前置★ 甲拿到鎖", _pq_line(a)[0] == "got", "")
        b = _pq_start(home, what="整套測試")
        ps.append(b)
        line = b.stderr.readline()
        check("S1 乙在等,印出甲的程序編號、在做什麼、等多久、最多等多久",
              all(x in line for x in ("在等", str(a.pid), "推送檢查", "已等 0 秒", "最多等 50 分鐘")) and b.poll() is None, line)
        a.terminate()
        got, secs = _pq_line(b)
        # wall-ok 逾時 正常1 壞了3000:沒接到鎖會等滿 50 分鐘的上限
        check("S1 甲結束後乙拿到", got == "got" and secs < 20, (got, secs))
        check("S1 鎖檔只有自己讀得到", (home / ".cache/lumos/push-queue.lock").stat().st_mode & 0o777 == 0o600, "")
    finally:
        _pq_stop(*ps)
    m, now, said = _load_push_queue(), [0.0], []
    m._say = said.append
    m._holder = lambda _fd: "甲"
    r = m._wait_lock(0, 150, lambda _fd: False, 0.0, lambda: now[0], lambda s: now.__setitem__(0, now[0] + s))
    check("S1 等 150 秒:開始印一次、之後每分鐘一次,再加到上限那一次", r is False and len(said) == 4 and "等到上限" in said[-1], said)


def t_push_queue_released_on_kill():
    """[S2] 拿著鎖的程序被強制結束(收不到任何通知),下一個 20 秒內拿到(正常約 1 秒;鎖沒放掉會等 50 分鐘)。"""
    print("t_push_queue_released_on_kill")
    _pq_need()
    home, ps = _pq_home("pq-kill"), []
    try:
        a = _pq_start(home)
        ps.append(a)
        check("★前置★ 甲拿到鎖", _pq_line(a)[0] == "got", "")
        b = _pq_start(home)
        ps.append(b)
        b.stderr.readline()
        a.kill()
        got, secs = _pq_line(b)
        # wall-ok 逾時 正常1 壞了3000:沒接到鎖會等滿 50 分鐘的上限
        check("S2 強制結束後 20 秒內換乙拿到", got == "got" and secs < 20, (got, secs))
    finally:
        _pq_stop(*ps)


def t_push_queue_limit_and_unavailable():
    """[S3] 等到上限、鎖檔開不了、平台沒有檔案鎖、等待秒數寫怪:都講出原因、講明照常跑,不會無限等。"""
    print("t_push_queue_limit_and_unavailable")
    from unittest import mock as _mock
    _pq_need()
    home, ps = _pq_home("pq-limit"), []
    try:
        a = _pq_start(home)
        ps.append(a)
        check("★前置★ 甲拿到鎖", _pq_line(a)[0] == "got", "")
        b = _pq_start(home, LUMOS_PUSH_QUEUE_WAIT="2")
        ps.append(b)
        got, secs = _pq_line(b)
        b.kill()
        err = b.communicate()[1]
        # wall-ok 逾時 正常2 壞了3000:上限沒生效會照預設等 50 分鐘
        check("S3 上限 2 秒:沒拿到就不等了,印「照常跑」", got == "none" and secs < 20 and "等到上限(2 秒)" in err and "照常跑" in err, (got, secs, err))
    finally:
        _pq_stop(*ps)
    m, said = _load_push_queue(), []
    check("執行器設的標記跟排隊程式認的是同一個", m.HELD_ENV == _PUSH_QUEUE_HELD_ENV, m.HELD_ENV)
    m._say = said.append
    for v, want in (("0", 0), ("3600", 3600), ("", 3000), ("nan", 3000), ("inf", 3000), ("-1", 3000), ("3601", 3000), ("\uff15", 3000), ("1e3", 3000)):
        check(f"S3 等待秒數 {v!r} → {want}", m.wait_limit({m.WAIT_ENV: v}) == want, said)
    check("S3 看不懂的六個值各講一聲", len(said) == 6, said)
    said.clear()
    with _mock.patch.dict(_os_mod.environ, _pq_env(home), clear=True):
        m._flock_fn = lambda: None
        check("S3 平台沒有檔案鎖 → 不排、講原因", m.acquire("x") is None and "沒有檔案鎖" in said[-1] and "照常跑" in said[-1], said)
        m = _load_push_queue()
        m._say = said.append
        lock = home / ".cache" / "lumos" / "push-queue.lock"
        lock.unlink()
        _os_mod.mkfifo(lock)
        check("S3 鎖檔的位置是具名管道 → 不當成鎖、講原因", m.acquire("x") is None and "鎖檔開不了" in said[-1] and "照常跑" in said[-1], said)
        lock.unlink()
        lock.mkdir()
        check("S3 鎖檔開不了(那個位置是資料夾)→ 不排、講原因", m.acquire("x") is None and "鎖檔開不了" in said[-1] and "照常跑" in said[-1], said)


def t_push_queue_untrusted_dir():
    """[S19] 家目錄底下的 .cache 是指到別處的符號連結、或鎖檔本身是連結:不在那裡建檔、講原因、照常跑。"""
    print("t_push_queue_untrusted_dir")
    from unittest import mock as _mock
    _pq_need()
    home, m, said = _pq_home("pq-link"), _load_push_queue(), []
    m._say = said.append
    other = home.parent / "other"
    other.mkdir()
    (home / ".cache").symlink_to(other)
    with _mock.patch.dict(_os_mod.environ, _pq_env(home), clear=True):
        check("S19 .cache 是連結:不排、別處沒有新檔", m.acquire("x") is None and list(other.iterdir()) == [] and "照常跑" in said[-1], (said, list(other.iterdir())))
        (home / ".cache").unlink()
        (home / ".cache" / "lumos").mkdir(parents=True, mode=0o700)
        (home / ".cache" / "lumos" / "push-queue.lock").symlink_to(other / "victim")
        check("S19 鎖檔是連結:不排、不跟著建檔", m.acquire("x") is None and not (other / "victim").exists() and "鎖檔開不了" in said[-1], said)


def t_push_queue_load_wait():
    """[S4] 拿到鎖之後負載超過核心數 3 倍就再等;剛好 3 倍不算;5 分鐘或總上限先到就放行並講明(假時鐘、假負載)。"""
    print("t_push_queue_load_wait")
    _need_src("scripts/push_queue.py")
    m = _load_push_queue()

    def run(loads, limit=3000, start=0.0):
        now, said, it = [100.0], [], iter(loads)
        m._say = said.append
        last = [0]

        def load():
            last[0] = next(it, last[0])
            return last[0]
        m._wait_load(limit, load, 10, start, lambda: now[0], lambda s: now.__setitem__(0, now[0] + s))
        return now[0] - 100, said
    check("S4 10 核心、負載 30:剛好 3 倍,馬上放行、不印", run([30]) == (0, []), run([30]))
    secs, said = run([31, 31, 12])
    check("S4 負載 31 → 等,降下來就放行,印得出負載數字", secs == 2 and len(said) == 1 and "負載 31" in said[0], (secs, said))
    secs, said = run([90])
    check("S4 一直很忙:5 分鐘後放行、講明照常跑", secs == 300 and "照常跑" in said[-1] and "負載 90" in said[-1], (secs, said))
    secs, said = run([90], limit=120)
    check("S4 總上限只剩 20 秒:只再等 20 秒", secs == 20, (secs, said))


def t_push_queue_skips_ci_and_held():
    """[S5] 在雲端、或上層已經排過:不排、不印、不碰鎖檔。"""
    print("t_push_queue_skips_ci_and_held")
    from unittest import mock as _mock
    _pq_need()
    home, said = _pq_home("pq-skip"), []
    m = _load_push_queue()
    m._say = said.append
    for name, extra in (("CI=true", {"CI": "true"}), ("GITHUB_ACTIONS=true", {"GITHUB_ACTIONS": "true"}), ("已排過的標記", {"LUMOS_PUSH_QUEUE_HELD": "1"})):
        with _mock.patch.dict(_os_mod.environ, _pq_env(home, **extra), clear=True):
            check(f"S5 {name}:不排、不印、沒有鎖檔", m.acquire("x") is None and not said and not (home / ".cache").exists(), said)
    with _mock.patch.dict(_os_mod.environ, _pq_env(home), clear=True):
        fd = m.acquire("x", load=lambda: 0)
        check("★對照★ 三個都沒設:會排、有鎖檔", fd is not None and (home / ".cache/lumos/push-queue.lock").is_file(), said)
        _os_mod.close(fd)


def t_runner_full_suite_queues():
    """[S9] 執行器不帶條件跑整套會先排隊(切片與單一程序都是)、鎖在真的家目錄、子程序帶著已排過的標記;帶篩選條件的排另外的名額,只列名單或沒有排隊程式時不排。
    環境裡不設任何排隊變數來跑:標記若寫在測試檔最上層,整套永遠不排,這支會紅。"""
    print("t_runner_full_suite_queues")
    import shutil as _sh
    _pq_need()
    box, runner, marks = _fan_box()
    home, ps = _pq_home("pq-runner"), []
    (box / "skills" / "lumos-project-notes").mkdir(parents=True)
    runner.write_text(runner.read_text(encoding="utf-8").replace(_FAN_EXTRA, _FAN_EXTRA + _PQ_EXTRA, 1), encoding="utf-8")
    base = {k: v for k, v in _pq_env(home).items() if k not in ("LUMOS_TEST_SHARDS", "LUMOS_FANOUT_CHILD", "CLAUDECODE")}

    def run(*args, **kw):
        import subprocess as _sp
        for f in marks.glob("held-*"):
            f.unlink()
        (box / "sum.json").unlink(missing_ok=True)   # 不刪的話,沒寫出摘要也會讀到上一次留下的那份
        r = _sp.run([sys.executable, str(runner), "--json-summary", str(box / "sum.json"), *args], capture_output=True, text=True, timeout=300,
                    env=dict(base, ZZFAN_DIR=str(marks), ZZFAN_MODE="", LUMOS_PUSH_QUEUE_WAIT="1", LUMOS_TEST_SHARDS="2", LUMOSEXPECTED_SKIP_MAX="99", **kw))
        return r, sorted(f.read_text() for f in marks.glob("held-*"))

    def marked(r):   # 結果上面有一行、機讀摘要有一格
        return r.stdout.count("\n沒排到名額就跑:等到上限(1 秒)") == 1 and "等到上限" in json.loads((box / "sum.json").read_text(encoding="utf-8"))["no_slot"]
    try:
        import argparse as _ap
        from unittest import mock as _mock
        ns = lambda **kw: _ap.Namespace(**{**dict(keyword=None, suite=None, shard=None, list=False), **kw})   # noqa: E731
        me = sys.modules[__name__]
        with _mock.patch.dict(_os_mod.environ, _pq_env(home), clear=True), _mock.patch.object(me, "GRAPHCTL", str(box / "scripts" / "lumos")):
            check("S9 沒有排隊程式(消費專案、沙盒):不排、不碰家目錄", _full_suite_queue(ns()) is None and not (home / ".cache").exists(), "")
            _sh.copy(Path(__file__).resolve().parent / "push_queue.py", box / "scripts" / "push_queue.py")
            check("S9 只列名單不排", _full_suite_queue(ns(list=True)) is None and not (home / ".cache").exists(), "")
            for kw in ({"keyword": "t_runner"}, {"suite": "docs"}, {"shard": "1/2"}):   # 2026-12-27 起也排,但不搶整套那把鎖(Projects/本機測試共用名額_計劃)
                got = _full_suite_queue(ns(**kw))
                check(f"S9 帶篩選條件 {kw} 會排,而且不佔整套那把鎖", len(got.fds) == 1 and _pq_free(home), "")
                got.close()
        a = _pq_start(home)
        ps.append(a)
        check("★前置★ 甲拿到鎖", _pq_line(a)[0] == "got", "")
        r, held = run()
        check("S9 切片跑整套:印在等誰,等到上限照常切片跑完", str(a.pid) in r.stderr and "照常跑" in r.stderr and "切成 2 片" in r.stdout and r.returncode == 0, (r.returncode, r.stdout[-300:], r.stderr[-500:]))
        check("S9 子程序帶著已排過的標記、沒有再排一次", held == ["1"] and r.stderr.count("等到上限") == 1, (held, r.stderr[-300:]))
        check("S9 切片跑整套:總結果與合併摘要都留下「沒排到就跑」", marked(r), r.stdout[-300:])
        r, held = run("--serial")
        check("S9 單一程序跑整套:在換假家目錄之前就排(看得到真家目錄那把鎖)", str(a.pid) in r.stderr and held == ["1"], (held, r.stderr[-500:]))
        check("S9 單一程序跑整套:結果與摘要都留下「沒排到就跑」", marked(r), r.stdout[-300:])
    finally:
        _pq_stop(*ps)
        _sh.rmtree(box, ignore_errors=True)


_PQ_EXTRA = '''


def t_zzfan_held():
    import os
    (Path(os.environ["ZZFAN_DIR"]) / f"held-{os.getpid()}").write_text(os.environ.get("LUMOS_PUSH_QUEUE_HELD", "沒有"))
    check("held", True, "")
'''


_PQH_LUMOS = '''#!/usr/bin/env python3
# 假的主程式:握手回對的版本;算範圍與風險分級(關鍵字從那裡來)轉給真的;其他一律回 0、不印。掛鉤跑一次從幾十秒變幾秒
# 每次被叫都記一行「子命令 排過的標記 鎖有沒有人握著」:驗每一道閘都在排隊之後
import fcntl, os, sys
_home = os.environ["HOME"]
_state = "nofile"
if os.path.exists(_home + "/.cache/lumos/push-queue.lock"):
    with open(_home + "/.cache/lumos/push-queue.lock", "rb") as _fh:
        try:
            fcntl.flock(_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            _state = "free"
        except BlockingIOError:
            _state = "busy"
with open(_home + "/lumos-calls.log", "a") as _fh:
    _fh.write(" ".join([(sys.argv[1:2] or ["-"])[0], os.environ.get("LUMOS_PUSH_QUEUE_HELD", "none"), _state]) + "\\n")
if sys.argv[1:2] in (["pitfalls"], ["push-range"]):
    os.execv(sys.executable, [sys.executable, %r, *sys.argv[1:]])
''' % (GRAPHCTL,) + _HOOK_API_FAKE + '''
if sys.argv[1:2] == ["python-path"]:
    print(sys.executable)
'''


def _pqh_harness(name, queue="link", lumos_src=_PQH_LUMOS):
    """推送掛鉤排隊測試的場景:_ppfb_harness 的 repo 加上 scripts/push_queue.py(queue:link=真的那支、None=沒有、其他字串=檔案內容),
    假執行器另外記下環境標記與鎖有沒有被握著。回 (d, home, start, g);start(行, **環境) 回跑著的掛鉤程序。"""
    import subprocess as _sp
    d, _push, g, _alog, _kg = _ppfb_harness(name, lumos_src=lumos_src)
    home = _pq_home(name + "-home")
    q = d / "scripts" / "push_queue.py"
    if queue == "link":
        q.symlink_to(Path(GRAPHCTL).resolve().parent / "push_queue.py")
    elif queue is not None:
        q.write_text(queue, encoding="utf-8")
    log = d.parent / "runner-state.log"
    (d / "scripts" / "test_lumos.py").write_text(
        '# 假執行器:認得 "--shard"、"--suite" 與 "--graph"\n'
        "import fcntl, os, sys, time\n"
        "busy = 'nofile'\n"
        f"p = {str(home / '.cache' / 'lumos' / 'push-queue.lock')!r}\n"
        "if os.path.exists(p):\n"
        "    with open(p, 'rb') as fh:\n"
        "        try:\n            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB); busy = 'free'\n"
        "        except BlockingIOError:\n            busy = 'busy'\n"
        f"open({str(log)!r}, 'a').write(f\"{{os.getpid()}} {{os.environ.get('LUMOS_PUSH_QUEUE_HELD', 'none')}} {{busy}} {{' '.join(sys.argv[1:])}}\\n\")\n"
        "if 'keys' in sys.argv:\n    print('關鍵字子集:選中 3 支(假的);略過 7 支')\n"
        "time.sleep(float(os.environ.get('FAKE_SLEEP', '0')))\n", encoding="utf-8")
    _sg_commit(d, "queue harness")   # 先提交,免得混進後面那次改動的範圍

    def start(lines, **kw):
        log.write_text("")
        env = _pq_env(home, GIT_DIR=str(d / ".git"), **{"LUMOS_TEST_SHARDS": "1", "LUMOS_PUSH_QUEUE_WAIT": "2", **kw})
        p = _sp.Popen(["bash", str(Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push")], cwd=str(d), stdin=_sp.PIPE, stdout=_sp.PIPE, stderr=_sp.PIPE, text=True, env=env)
        p.stdin.write("".join(" ".join(x) + "\n" for x in lines))
        p.stdin.close()
        p.stdin = None
        return p
    return d, home, start, g, log


def _pqh_main(d, g):
    b, h = _ppfb_change(d, g)
    return [("refs/heads/main", h, "refs/heads/main", b)]


def t_prepush_queue_before_gates():
    """[S6] 推送先排隊再跑第一道閘:別人握著鎖時等到上限照常跑完測試;沒人握時整段推送握著鎖、結束就放。單片全套也只排一次(不會等自己)。"""
    print("t_prepush_queue_before_gates")
    _pq_need()
    d, home, start, g, log = _pqh_harness("pqh-main")
    lines, ps = _pqh_main(d, g), []
    try:
        a = _pq_start(home)
        ps.append(a)
        check("★前置★ 甲拿到鎖", _pq_line(a)[0] == "got", "")
        p = start(lines)
        _, err = p.communicate(timeout=170)
        runs = [x.split()[1:3] for x in log.read_text().splitlines()]
        check("S6 等到上限:照常跑完測試、放行,執行器帶著已排過的標記", p.returncode == 0 and runs == [["1", "busy"]] and "照常跑" in err, (p.returncode, runs, err[-600:]))
        check("S6 先印在等誰,才跑測試", 0 <= err.find(f"在等 程序 {a.pid}") < err.find("推送前先跑全部測試"), err[:600])
        _pq_stop(a)
        p = start(lines)
        _, err = p.communicate(timeout=170)
        runs = [x.split()[1:3] for x in log.read_text().splitlines()]
        check("S6 沒人在跑:測試期間鎖握著、執行器帶標記", p.returncode == 0 and runs == [["1", "busy"]], (p.returncode, runs, err[-600:]))
        gates = [x.split() for x in (home / "lumos-calls.log").read_text().splitlines() if x.split()[0] not in ("hook-api", "python-path")]
        check("S6 每一道閘(不只跑測試那段)都在排隊之後:兩次推送叫到主程式時都已排過、鎖都有人握著",
              len(gates) >= 4 and all(x[1:] == ["1", "busy"] for x in gates), gates[:12])
        check("S6 掛鉤結束後鎖就放掉", _pq_free(home, 5), "")
        check("S6 開跑時講背景時限", "7200000 毫秒" in err and "45 分鐘" not in err, err[:300])
    finally:
        _pq_stop(*ps)


def t_prepush_queue_released_when_hook_killed():
    """[S7] 掛鉤被強制結束(收尾沒機會跑):握鎖的小程序自己發現掛鉤不在了,5 秒內放鎖。"""
    print("t_prepush_queue_released_when_hook_killed")
    import time as _tm
    _pq_need()
    d, home, start, g, log = _pqh_harness("pqh-kill")
    p = start(_pqh_main(d, g), FAKE_SLEEP="60")
    pids = []
    try:
        end = _tm.time() + 150
        while _tm.time() < end and not log.read_text().strip() and p.poll() is None:
            _tm.sleep(0.2)
        pids = [int(x.split()[0]) for x in log.read_text().splitlines()]
        check("★前置★ 測試跑到一半、鎖握著", pids and not _pq_free(home), log.read_text())
        p.kill()
        check("S7 強制結束掛鉤後 20 秒內鎖放掉", _pq_free(home, 20), "")
    finally:
        _fan_reap(pids)
        _pq_stop(p)
    # 還在排隊時掛鉤就死了:小程序不准繼續排下去(不然它會等到上限、一直印字,還可能搶到鎖)
    a = _pq_start(home)
    q = start(_pqh_main(d, g), LUMOS_PUSH_QUEUE_WAIT="600")
    try:
        check("★前置★ 甲拿到鎖", _pq_line(a)[0] == "got", "")
        for line in q.stderr:
            if "在等 程序" in line:
                break
        q.kill()
        t0 = _tm.time()
        q.stderr.read()      # 小程序還活著就會一直握著這條輸出,讀不到結尾
        # wall-ok 逾時 正常1 壞了600:小程序沒跟著結束會排到 600 秒上限
        check("S7 排隊途中掛鉤被強制結束:小程序跟著結束", _tm.time() - t0 < 20, _tm.time() - t0)
    finally:
        _pq_stop(a)
        q.stdout.close()
        q.wait()


def t_prepush_queue_scope():
    """[S8] 不是工具鏈本體:一個排隊的字都不印、不碰家目錄;是本體但分支上沒有那支檔:印一行、照常往下跑。"""
    print("t_prepush_queue_scope")
    import shutil as _sh
    _pq_need()
    d, home, start, g, log = _pqh_harness("pqh-scope", queue=None)
    lines = _pqh_main(d, g)
    p = start(lines)
    _out, err = p.communicate(timeout=170)
    check("S8 分支上沒有那支檔:印一行、照常跑完測試", p.returncode == 0 and "這個分支沒有排隊功能" in err and len(log.read_text().splitlines()) == 1, (p.returncode, err[-600:]))
    _sh.rmtree(d / "skills")
    p = start(lines)
    _out, err = p.communicate(timeout=170)
    check("S8 不是本體:不印任何排隊字樣、家目錄沒有鎖檔", p.returncode == 0 and "排隊" not in err and "7200000" not in err and not (home / ".cache" / "lumos" / "push-queue.lock").exists(), (p.returncode, err[:600]))


def t_prepush_queue_helper_broken():
    """[S17] 分支上的排隊程式壞了(語法錯、不認得參數):掛鉤講出原因、照常跑完測試,不會一直等也不會擋推送。"""
    print("t_prepush_queue_helper_broken")
    _pq_need()
    d, _home, start, g, log = _pqh_harness("pqh-broken", queue="def broken(:\n")
    lines = _pqh_main(d, g)
    for name, body in (("語法錯", None), ("不認得參數", "import sys\nsys.exit(2)\n")):
        if body:
            (d / "scripts" / "push_queue.py").write_text(body, encoding="utf-8")
        p = start(lines)
        _out, err = p.communicate(timeout=170)
        check(f"S17 {name}:印原因、照常跑完、放行", p.returncode == 0 and "沒回報就結束了" in err and "照常跑" in err and len(log.read_text().splitlines()) == 1, (p.returncode, err[-600:]))


def t_prepush_guard_file_still_runs_keys():
    """[S12][S15] 功能分支同時帶守衛檔與程式檔:跑關鍵字子集,並把選中與略過那一行印給人看。"""
    print("t_prepush_guard_file_still_runs_keys")
    _need_src("scripts/hooks/pre-push")
    d, _home, start, g, log = _pqh_harness("pqh-keys", queue=None)
    base = g("rev-parse", "HEAD")
    (d / "app" / "main.py").write_text("def foo():\n    return 2\n")
    (d / "governance" / "code-loop").mkdir(parents=True, exist_ok=True)
    (d / "governance" / "code-loop" / "x.json").write_text("{}\n")
    _sg_commit(d, "foo + guard")
    p = start([("refs/heads/feat", g("rev-parse", "HEAD"), "refs/heads/feat", base)])
    _out, err = p.communicate(timeout=170)
    ks = [x for x in log.read_text().splitlines() if "--suite keys" in x]
    check("S12 有關鍵字子集那一趟,關鍵字含 foo", p.returncode == 0 and len(ks) == 1 and "foo" in ks[0], (p.returncode, log.read_text(), err[-500:]))
    check("S15 印出選中與略過那一行", err.count("關鍵字子集:選中 3 支(假的);略過 7 支") == 1, err[-600:])


def t_prepush_reports_key_selection():
    """[S15] 功能分支只改守衛檔、抽不出關鍵字:明講沒有跑任何跟這次改動有關的測試。"""
    print("t_prepush_reports_key_selection")
    _need_src("scripts/hooks/pre-push")
    d, _home, start, g, log = _pqh_harness("pqh-nokeys", queue=None)
    base = g("rev-parse", "HEAD")
    (d / "governance" / "code-loop").mkdir(parents=True, exist_ok=True)
    (d / "governance" / "code-loop" / "x.json").write_text("{}\n")
    _sg_commit(d, "guard only")
    p = start([("refs/heads/feat", g("rev-parse", "HEAD"), "refs/heads/feat", base)])
    _out, err = p.communicate(timeout=170)
    check("S15 沒有關鍵字那一趟,而且講明沒有跑任何相關測試", p.returncode == 0 and "--suite keys" not in log.read_text() and "沒有跑任何跟這次改動有關的測試" in err, (p.returncode, log.read_text(), err[-600:]))


def _pq_fake_tests(src):
    """把一段原始碼寫成模組載入,回裡面的 t_ 函式(要讀得到原始碼,所以得真的寫檔)。"""
    import importlib.util
    f = Path(tempfile.mkdtemp(prefix="gctl-pqsel-")) / "faketests.py"
    f.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("faketests_" + f.parent.name.replace("-", "_"), f)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return [v for k, v in sorted(vars(mod).items()) if k.startswith("t_")]


def t_keys_select_order_and_budget():
    """[S13] 關鍵字子集的順序與時間上限:改到的測試本身最先;放不下的跳過續試;最前面那支一定收;沒登錄的用中位數;略過的講得出來。"""
    print("t_keys_select_order_and_budget")
    body = "".join(f"def t_{n}():\n    {b}\n\n\n" for n, b in (
        ("own", "pass"), ("rare", "zz_rare = zz_common = 1"), ("common_a", "zz_common = 1"), ("common_b", "zz_common = 1"),
        ("quick", "zz_common = 1"), ("other", "pass"), ("o2", "pass"), ("o3", "pass"), ("o4", "pass"), ("o5", "pass"), ("o6", "pass"), ("o7", "pass"), ("o8", "pass")))
    ts = _pq_fake_tests(body)
    keys = ["t_own", "zz_rare", "zz_common"]

    def pick(table, ks=keys, cap=0.9):
        got, info = _keys_suite_select(ts, ks, cap=cap, table=table)
        return {t.__name__ for t in got}, info
    full = dict.fromkeys([t.__name__ for t in ts], 1.0)
    got, info = pick(full)
    check("S13 沒超過上限:全選、沒有略過", got == {"t_own", "t_rare", "t_common_a", "t_common_b", "t_quick"} and info["skipped"] == [], (got, info))
    got, info = pick(dict(full, t_own=600.0, t_rare=600.0, t_common_a=600.0, t_common_b=600.0, t_quick=0.01))
    check("S13 改到的測試先、幾乎不花時間的先、再來是名字最少見的;不超過 1200 秒", got == {"t_own", "t_quick"}, (got, info))
    check("S13 上限是硬的:0.05+600+600 超過,所以 rare 放不下,列在略過", info["secs"] <= 1200 and "t_rare" in info["skipped"] and info["skipped_secs"] == 1800, info)
    got, info = pick(dict(full, t_own=500.0, t_rare=600.0, t_common_a=600.0, t_common_b=50.0))
    check("S13 放不下的跳過、後面塞得下的照收", got == {"t_own", "t_rare", "t_common_b", "t_quick"} and info["skipped"] == ["t_common_a"], (got, info))
    got, info = pick(dict(full, t_own=1300.0))
    check("S13 排最前面那支超過上限也收,其他就不收", got == {"t_own"} and len(info["skipped"]) == 4, (got, info))
    got, info = pick({k: 700.0 for k in full if k != "t_rare"})
    check("S13 沒登錄的測試用中位數估,不當 0 秒", info["secs"] == 700.0 and "t_rare" in info["skipped"], (got, info))
    got, info = pick(None)
    check("S13 整份表不在:每支 12 秒估", info["secs"] == 60.0 and len(got) == 5, (got, info))
    _g, info = pick(full, cap=0.2)
    check("S13 太泛的關鍵字照舊丟掉", info["dropped"] == ["zz_common"], info)
    line = _keys_suite_line(pick(dict(full, t_own=1300.0))[1])
    check("S13 講得出選幾支、估幾分、略過幾支、舉例", all(x in line for x in ("關鍵字子集:選中 1 支", "估 21.7 分", "略過 4 支", "例:")), line)


def t_keys_select_source_guards():
    """[S14] 改到主程式時,直接讀主程式原文的守衛會被挑中(它們不提函式名);那一類有自己的配額,不會吃光其他測試的時間。"""
    print("t_keys_select_source_guards")
    rd = "Path(GRAPH" + "CTL).read_text(encoding='utf-8')"   # 拆開寫:連著寫的話這支測試自己也會被當成讀原文的守衛
    ts = _pq_fake_tests("".join(f"def t_g{i}():\n    return {rd}\n\n\n" for i in (1, 2, 3)) + "def t_m():\n    zz_name = 1\n\n\n"
                        + "".join(f"def t_x{i}():\n    pass\n\n\n" for i in range(6)))
    table = {**dict.fromkeys([t.__name__ for t in ts], 1.0), "t_g1": 600.0, "t_g2": 600.0, "t_g3": 600.0, "t_m": 300.0}
    got, info = _keys_suite_select(ts, ["lumos", "zz_name"], table=table)
    check("S14 改到主程式:讀原文的守衛最多用 900 秒,提到名字的那支照樣選中", {t.__name__ for t in got} == {"t_g1", "t_m"} and info["source"] == 1, (info, got))
    got, _i = _keys_suite_select(ts, ["zz_name"], table=table)
    check("★對照★ 沒改到主程式:不挑讀原文的守衛", {t.__name__ for t in got} == {"t_m"}, got)
    for i, src in enumerate(('(root / "scripts" / "lu' 'mos").read_text(encoding="utf-8")', '(Path(__file__).resolve().parent / "lu' 'mos").read_bytes()',
                             'open(GRAPH' 'CTL, encoding="utf-8").read()')):
        check(f"S14 讀主程式原文的第 {i + 1} 種寫法也算", _reads_main_source(f"def t_x():\n    s = {src}\n"), src)
    check("S14 先存成變數再讀也算", _reads_main_source('def t_x():\n    p = root / "scripts" / "lu' 'mos"   # 主程式\n    s = p.read_text()\n'), "")
    for src in ('subprocess.Popen(GRAPH' 'CTL)', 'p = root / "scripts" / "lu' 'mos"\n    q.read_text()', '(root / "lu' 'mos.md").read_text()'):
        check("★對照★ 只是執行主程式、讀別的檔:不算", not _reads_main_source(f"def t_x():\n    {src}\n"), src)
    for why, src in (("別的資料夾裡的瘦身版", 'p = root / "lu' 'mos"\n    p.read_text()'),
                     ("變數後來改指別的檔", 'p = root / "scripts" / "lu' 'mos"\n    p = d / "a.md"\n    p.read_text()')):
        check(f"★對照★ {why}:不算", not _reads_main_source(f"def t_x():\n    {src}\n"), src)
    check("S14 直接讀、根變數自己取名:算", _reads_main_source('def t_x():\n    s = (base / "lu' 'mos").read_text()\n'), "")
    check("S14 直接讀、根變數自己取名、中間接 resolve:也算", _reads_main_source('def t_x():\n    s = (base / "lu' 'mos").resolve().read_text()\n'), "")
    check("S14 變數先指別的檔、讀之前才改指主程式:算", _reads_main_source('def t_x():\n    p = d / "a.md"\n    p = root / "scripts" / "lu' 'mos"\n    p.read_text()\n'), "")
    gd = _pq_fake_tests("def t_self():\n    return Path(__fi" "le__).read_text(encoding='utf-8')\n\n\ndef t_near():\n    return (Path(__fi" "le__).parent / 'a.md').read_text()\n\n\n"
                        + "".join(f"def t_x{i}():\n    pass\n\n\n" for i in range(6)))
    for ks, want in ((["test_lumos"], {"t_self"}), (["lumos"], set())):
        got, info = _keys_suite_select(gd, ks, table=dict.fromkeys([t.__name__ for t in gd], 1.0))
        check(f"S14 改到 {ks[0]}:讀測試總檔原文的守衛{'挑中' if want else '不挑'}(只讀隔壁檔的不算)", {t.__name__ for t in got} == want and info["source"] == len(want), (ks, info, got))
    tests = [v for k, v in sorted(globals().items()) if k.startswith("t_")]
    got, _i = _keys_suite_select(tests, ["test_lumos"], table=_load_durations_table()[0])
    check("S14 真的測試檔:改到測試總檔時,「假主程式要接共用握手」那支守衛被挑中(2026-12-24 本機漏掉、雲端才紅)", "t_hook_fakes_answer_hook_api" in {t.__name__ for t in got}, len(got))
    got, _i = _keys_suite_select(tests, ["lumos"], table=_load_durations_table()[0])
    names = {t.__name__ for t in got}
    check("S14 真的測試檔:雲端紅過的「git 呼叫要容錯」守衛被挑中(它讀主程式原文、不提函式名)", "t_every_text_mode_git_call_tolerates_undecodable_output" in names, len(names))
    check("S14 真的測試檔:用另一種寫法讀原文的守衛也被挑中", "t_lint_files_substitution_has_one_implementation" in names, len(names))


def t_push_queue_reports_none_without_flock():
    """[S3] 沒有檔案鎖的平台(Windows 的 Git Bash 上父程序編號也對不上):小程序照樣回報「沒拿到」,掛鉤才不會說它壞了。"""
    print("t_push_queue_reports_none_without_flock")
    from types import SimpleNamespace as _ns
    from unittest import mock as _mock
    _need_src("scripts/push_queue.py")
    m, st = _load_push_queue(), Path(tempfile.mkdtemp(prefix="gctl-pq-win-")) / "queue"
    m._say = lambda _msg: None
    m._flock_fn = lambda: None
    with _mock.patch.dict(_os_mod.environ, _pq_env(st.parent), clear=True):
        rc = m._hold(_ns(hook_pid=-1, status=str(st)))
    check("S3 沒有檔案鎖、父程序編號對不上:狀態檔寫 none、回 0", rc == 0 and st.is_file() and st.read_text() == "none\n", (rc, st.exists()))


def t_affected_keys_capped():
    """[S13] 範圍退回整個歷史時會抽出上萬個關鍵字:只留前面一段並講明,不然每一片光挑選就多兩分鐘、Linux 上還會超過單一參數的長度上限。"""
    print("t_affected_keys_capped")
    import contextlib as _cl
    import io as _io
    from unittest import mock as _mock
    m, err = _load_lumos_inproc(), _io.StringIO()
    many = [f"name_{i:05d}" for i in range(20000)]
    with _mock.patch.object(m, "_affected_test_keys", lambda *_a, **_k: list(many)), _cl.redirect_stderr(err):
        ks, _full = m._affected_keys_for(".", "a..b", {"key_files": ["x.py"], "code": ["x.py"]})
    check("S13 合起來不超過 40000 字元、從最前面留、講明只拿了幾個", len(",".join(ks)) <= 40000 and ks == many[:len(ks)] and len(ks) > 3000 and str(len(ks)) in err.getvalue() and "20000" in err.getvalue(), (len(ks), err.getvalue()))
    err = _io.StringIO()
    with _mock.patch.object(m, "_affected_test_keys", lambda *_a, **_k: ["foo", "bar"]), _cl.redirect_stderr(err):
        ks, _full = m._affected_keys_for(".", "a..b", {"key_files": ["x.py"], "code": ["x.py"]})
    check("★對照★ 平常的量:一個不少、不出聲", ks == ["foo", "bar"] and err.getvalue() == "", (ks, err.getvalue()))
    d, change = _pqk_repo("pqk-cap")
    rng = change({"scripts/lumos": "".join(f"def name_{i:05d}():\n    pass\n" for i in range(5000))})
    with _cl.redirect_stderr(_io.StringIO()):
        ks, _full = m._affected_keys_for(d, rng, {"key_files": ["scripts/lumos"], "code": ["scripts/lumos"]})
    check("S13 太多時檔名先留(主程式的檔名不見,讀主程式原文的守衛就整類不挑)", len(ks) < 5000 and "lumos" in ks, (len(ks), ks[:3]))


def t_affected_keys_header_scope():
    """[S13] 認函式行的標頭設定只給挑測試那半用:自主迴圈要不要整支跑,跟改之前一樣;改類別裡的方法不算到前面的函式頭上。"""
    print("t_affected_keys_header_scope")
    m, (d, change) = _load_lumos_inproc(), _pqk_repo("pqk-hdr")
    body = "def helper_alpha():\n    return 1\n\n\nclass Box:\n    def get(self):\n        return %d\n\n\ndef tail_beta():\n    return 3\n\n\nLIMITS = [\n    %d,\n]\n"
    change({"mod.py": body % (1, 1), "scripts/test_autonomous_loop.py": "# uses helper_alpha tail_beta\n"})
    ks, full = m._affected_keys_for(d, change({"mod.py": body % (2, 1)}), {"key_files": ["mod.py"], "code": ["mod.py"]})
    check("改類別的方法:不冒出前面那個沒改到的函式,自主迴圈不用整支跑", ks == ["mod"] and full is False, (ks, full))
    _ks, full = m._affected_keys_for(d, change({"mod.py": body % (2, 2)}), {"key_files": ["mod.py"], "code": ["mod.py"]})
    check("改頂層常數:自主迴圈那半跟以前一樣,不用整支跑", full is False, (_ks, full))


def t_push_queue_docs():
    """[S16] 收尾章與「代碼審與推送」子檔都寫了背景推送的時限、會排隊、等到上限照常跑;「自動跑的」子檔提到排隊。"""
    print("t_push_queue_docs")
    _need_src("skills/lumos-code-loop/finish.md")
    root = Path(GRAPHCTL).resolve().parent.parent / "skills"
    for rel in ("lumos-code-loop/finish.md", "lumos-project-notes/commands/06-代碼審與推送.md"):
        t = (root / rel).read_text(encoding="utf-8")
        check(f"S16 {rel}:時限 7200000 毫秒、排隊、等到上限照常跑", all(x in t for x in ("7200000", "排隊", "照常跑完")) and "45 分鐘" not in t, rel)
    check("S16 「自動跑的」子檔提到推送會先排隊", "排隊" in (root / "lumos-project-notes/commands/08-自動跑的.md").read_text(encoding="utf-8"), "")


def t_tq_guard_skips_rulepack_samples():
    """規則包教材樣本(configs/ast-grep/<包>/samples/ 底下的 .kt)故意寫沒斷言的測試當壞例,測試防竄改比對不當產品測試;
    同樣內容放在一般測試路徑照列 tq/no-assertion(2026-11-05 推送閘把樣本報成 19 條,Issues/Kotlin規則包代碼審放行的小問題 第 7 項)。"""
    smp = "configs/ast-grep/kotlin-android/samples/bad/kt-x/src/test/kotlin/XTest.kt"
    bad = "    @Test\n    fun bad() { vm.load() }\n"
    root, base, commit = _tqg_repo({smp: _tqg_kt(), _TQG_T: _tqg_kt()})
    h = commit({smp: _tqg_kt(bad), _TQG_T: _tqg_kt(bad)})
    rules = _tqg_rules(root, base, h)
    check("規則包樣本裡沒斷言的測試不列", not any(f == smp for _r, f in rules), str(rules))
    check("★對照★ 一般測試路徑照列 tq/no-assertion", ("tq/no-assertion", _TQG_T) in rules, str(rules))


def t_room_guard_skips_rulepack_samples():
    """規則包教材樣本裡的範例 DAO 與資料庫不當產品碼:改到它們不觸發 Room 守衛;同樣的 DAO 放在一般路徑照擋
    (2026-11-05 推送閘把樣本 UserDao 報成 7 處缺口,Issues/Kotlin規則包代碼審放行的小問題 第 7 項)。"""
    print("t_room_guard_skips_rulepack_samples")
    dao = ("package p\n\nimport androidx.room.Dao\n\n@Dao\ninterface UserDao {\n"
           '    @Query("SELECT * FROM users")\n    suspend fun all(): List<User>\n}\n')
    db = ("package p\n\nimport androidx.room.Database\n\n@Database(entities = [User::class], version = 3)\n"
          "abstract class SampleDb : RoomDatabase()\n")
    smp = "configs/ast-grep/kotlin-android/samples/bad/kt-x/src/main/kotlin/"
    root = _rg_repo()
    _nh_file(root, smp + "UserDao.kt", dao)
    _nh_file(root, smp + "SampleDb.kt", db)
    _nh_commit(root, "samples")
    rc, out = _rg(root)
    check("改到樣本裡的 DAO 與資料庫不擋", rc == 0, out[-600:])
    check("改到樣本不觸發(不記帳)", _rg_gov(root) == [], str(_rg_gov(root)))
    root2 = _rg_repo()
    _nh_file(root2, "app/src/main/java/p/UserDao.kt", dao)
    _nh_commit(root2, "app dao")
    rc2, out2 = _rg(root2)
    check("★對照★ 同樣的 DAO 放在一般路徑照擋", rc2 == 1 and "UserDao.all" in out2, out2[-600:])
    # 同一次推送也有合規的真升級(會觸發守衛、往下判資料庫與 DAO):樣本裡的資料庫與 DAO 照樣不算
    root3 = _rg_repo()
    _rg_v2(root3)
    _nh_file(root3, smp + "UserDao.kt", dao)
    _nh_file(root3, smp + "SampleDb.kt", db)
    _nh_commit(root3, "v2 + samples")
    rc3, out3 = _rg(root3)
    check("有真升級觸發時,樣本裡的資料庫與 DAO 也不算", rc3 == 0 and "UserDao" not in out3 and "SampleDb" not in out3, out3[-600:])
    # 樣本裡的測試剛好呼叫同名方法,不能拿來充當真 DAO 的測試
    root4 = _rg_repo()
    _nh_file(root4, "app/src/main/java/p/UserDao.kt", dao)
    _nh_file(root4, "configs/ast-grep/kotlin-android/samples/good/kt-x/src/test/kotlin/UserDaoTest.kt",
             "package p\n\nclass UserDaoTest {\n    fun setUp() {\n        db = Room.inMemoryDatabaseBuilder(ctx, SampleDb::class.java).build()\n"
             "    }\n    fun t() {\n        db.userDao().all()\n    }\n}\n")
    _nh_commit(root4, "app dao + sample test")
    rc4, out4 = _rg(root4)
    check("樣本裡的測試不充當真 DAO 的測試", rc4 == 1 and "UserDao.all" in out4, out4[-600:])
