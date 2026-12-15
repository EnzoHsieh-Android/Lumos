"""CLI 行為考卷；預期結果來自人工分類，不呼叫掃描器算 oracle。"""
import json
import importlib.util
from importlib.machinery import SourceFileLoader
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

TOOL = Path(__file__).with_name('test_quality_scan.py')
SEMGREP_TOOL = Path(__file__).with_name('test_quality_semgrep.py')


class ScanTests(unittest.TestCase):
    @staticmethod
    def alive(pid):
        run = subprocess.run(
            ['ps', '-p', str(pid), '-o', 'stat='], capture_output=True, text=True
        )
        return run.returncode == 0 and bool(run.stdout.strip()) and not run.stdout.strip().startswith('Z')

    @staticmethod
    def semgrep_module():
        loader = SourceFileLoader('test_quality_semgrep_control', str(SEMGREP_TOOL))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)
        return module

    def scan(self, source, implementation=None, suffix='.py', check_helper=None):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            test = root / ('test_example' + suffix)
            test.write_text(source, encoding='utf-8')
            before = test.read_bytes()
            command = [sys.executable, str(TOOL), str(test), '--json']
            if check_helper:
                command += ['--check-helper', check_helper]
            if implementation is not None:
                impl = root / 'pricing.py'
                impl.write_text(implementation, encoding='utf-8')
                command += ['--implementation', 'pricing=' + str(impl)]
            run = subprocess.run(command, capture_output=True, text=True, timeout=20)
            self.assertEqual(test.read_bytes(), before, '掃描不可改寫輸入')
            return run.returncode, json.loads(run.stdout)

    def rules(self, report):
        return [item['rule_id'] for item in report['findings']]

    def test_custom_check_helper_is_explicit_and_behaves_like_assert(self):
        source = "def t_split():\n    check('group behavior', split_for('G1') == split_for('G1'), '')\n"
        _, default = self.scan(source)
        self.assertEqual(default['findings'], [])
        self.assertEqual(default['inputs'][0]['tests_with_known_assertions'], 0)
        _, explicit = self.scan(source, check_helper='check')
        self.assertEqual(self.rules(explicit), ['same-comparison'])
        self.assertEqual(explicit['inputs'][0]['tests_with_known_assertions'], 1)
        self.assertEqual(explicit['assertion_helpers'], ['check'])

    def test_same_call_comparison_is_candidate_not_verdict(self):
        rc, out = self.scan("def test_split():\n    assert split_for('G1') == split_for('G1')\n")
        self.assertEqual(rc, 0)
        self.assertEqual(self.rules(out), ['same-comparison'])
        self.assertEqual(out['findings'][0]['status'], 'candidate')
        self.assertEqual(out['verdict'], 'not_assessed')
        self.assertEqual(out['inputs'][0]['tests_seen'], 1)

    def test_independent_known_value_has_no_candidate(self):
        rc, out = self.scan('def test_total():\n    assert total(3, 5) == 15\n')
        self.assertEqual(rc, 0)
        self.assertEqual(out['findings'], [])
        self.assertEqual(out['verdict'], 'not_assessed')

    def test_expected_reuses_same_function_with_other_input(self):
        _, out = self.scan('def test_total():\n    expected = total(3, 5)\n    self.assertEqual(total(5, 3), expected)\n')
        self.assertEqual(self.rules(out), ['oracle-reuses-call'])

    def test_source_only_and_mixed_behavior_are_distinct(self):
        source = 'import inspect\ndef test_pid():\n    src = inspect.getsource(save)\n    self.assertIn("getpid", src)\n'
        _, only = self.scan(source)
        self.assertEqual(self.rules(only), ['source-only'])
        _, mixed = self.scan(source + '    assert save_path(101) == "backlog.101.tmp"\n')
        self.assertNotIn('source-only', self.rules(mixed))

    def test_inspect_alias_and_transformation(self):
        _, out = self.scan('from inspect import getsource as gs\ndef test_shape():\n    src = gs(save).strip()\n    assert "getpid" in src\n')
        self.assertEqual(self.rules(out), ['source-only'])

    def test_mirror_expression_requires_explicit_implementation(self):
        source = 'from pricing import total\ndef test_total():\n    q, p = 3, 5\n    expected = q * p\n    assert total(q, p) == expected\n'
        _, without = self.scan(source)
        self.assertNotIn('mirror-expression', self.rules(without))
        _, with_source = self.scan(source, 'def total(quantity, price):\n    return quantity * price\n')
        self.assertEqual(self.rules(with_source), ['mirror-expression'])

    def test_literal_expectation_is_not_reclassified_as_mirror(self):
        _, out = self.scan('from pricing import total\ndef test_total():\n    assert total(3, 5) == 15\n', 'def total(q, p):\n    return q * p\n')
        self.assertEqual(out['findings'], [])

    def test_reassigned_expected_does_not_use_stale_binding(self):
        _, out = self.scan('def test_total():\n    expected = total(3, 5)\n    expected = 15\n    assert total(3, 5) == expected\n')
        self.assertEqual(out['findings'], [])

    def test_nested_helper_assert_is_not_a_test_assertion(self):
        _, out = self.scan('def test_outer():\n    def helper():\n        assert total(3, 5) == total(3, 5)\n    assert total(3, 5) == 15\n')
        self.assertEqual(out['findings'], [])

    def test_independent_collection_consistency_is_not_same_oracle(self):
        _, out = self.scan('def test_wiring():\n    self.assertEqual(set(prompt_ids), set(runner_ids))\n')
        self.assertEqual(out['findings'], [])

    def test_parse_error_reports_incomplete(self):
        rc, out = self.scan('def test_broken(:\n')
        self.assertEqual(rc, 2)
        self.assertFalse(out['complete'])
        self.assertEqual(out['inputs'][0]['status'], 'error')

    def test_no_tests_is_not_clean(self):
        rc, out = self.scan('x = 1\n')
        self.assertEqual(rc, 2)
        self.assertFalse(out['complete'])
        self.assertEqual(out['inputs'][0]['status'], 'no_tests')

    def test_other_language_is_explicitly_unsupported(self):
        rc, out = self.scan('fun testTotal() = assertEquals(15, total(3, 5))', suffix='.kt')
        self.assertEqual(rc, 2)
        self.assertFalse(out['complete'])
        self.assertEqual(out['inputs'][0]['language'], 'kotlin')
        self.assertEqual(out['inputs'][0]['status'], 'unsupported')

    def test_unsupported_text_output_says_why(self):
        """C# 實驗小修第二批 24:沒帶 --semgrep 時純文字輸出要講缺什麼、怎麼補,不能只印 unsupported。"""
        with tempfile.TemporaryDirectory() as td:
            test = Path(td) / 'OrderTests.cs'
            test.write_text('public class OrderTests { [Fact] public void T() { Assert.Equal(1, 1); } }\n', encoding='utf-8')
            run = subprocess.run([sys.executable, str(TOOL), str(test)], capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 2)
        self.assertIn('unsupported', run.stdout)
        self.assertIn('Semgrep', run.stdout)
        self.assertIn('--semgrep', run.stdout)

    def test_missing_semgrep_executable_says_not_installed(self):
        """C# 實驗小修第二批 24:--semgrep 指到不存在的執行檔 → unavailable,原因講找不到執行檔(沒裝或不在 PATH),文字輸出也印出來。"""
        with tempfile.TemporaryDirectory() as td:
            test = Path(td) / 'OrderTests.cs'
            test.write_text('public class OrderTests { [Fact] public void T() { Assert.Equal(1, 1); } }\n', encoding='utf-8')
            run = subprocess.run([sys.executable, str(TOOL), str(test), '--semgrep', 'semgrep-not-installed-xyz'],
                                 capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 2)
        self.assertIn('unavailable', run.stdout)
        self.assertIn('找不到', run.stdout)
        self.assertIn('semgrep-not-installed-xyz', run.stdout)

    def test_dotnet_build_output_dirs_are_skipped(self):
        """C# 實驗小修第二批 24:目錄模式不掃 .NET 建置產物 obj/、bin/(裡面有產生的 *Tests*.cs);只略過旁邊有專案檔的那一層(代碼審 r2)。"""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for rel in ('tests/Shop.Tests/Shop.Tests.csproj', 'tests/Shop.Tests/OrderTests.cs', 'tests/Shop.Tests/obj/Debug/net9.0/Shop.Tests.AssemblyInfo.cs',
                        'tests/Shop.Tests/bin/Debug/net9.0/GeneratedTests.cs'):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text('// x\n', encoding='utf-8')
            run = subprocess.run([sys.executable, str(TOOL), str(root), '--json'], capture_output=True, text=True, timeout=60)
            out = json.loads(run.stdout)
        paths = [Path(i['path']).name for i in out['inputs']]
        self.assertEqual(paths, ['OrderTests.cs'])

    def test_bin_dir_without_project_file_is_scanned(self):
        """代碼審 r2:Python 專案的 tests/bin/ 不是 .NET 建置產物(旁邊沒有 .csproj 這類專案檔),照掃;別的語言的測試不能被名字叫 bin、obj 的目錄吞掉。"""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for rel in ('tests/test_a.py', 'tests/bin/test_cli.py', 'tests/obj/test_model.py'):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text('def test_x():\n    assert 1 == 1\n', encoding='utf-8')
            run = subprocess.run([sys.executable, str(TOOL), str(root), '--json'], capture_output=True, text=True, timeout=60)
            out = json.loads(run.stdout)
        paths = sorted(Path(i['path']).name for i in out['inputs'])
        self.assertEqual(paths, ['test_a.py', 'test_cli.py', 'test_model.py'])

    def test_dotnet_test_project_dir_name_counts(self):
        """Issues/測試品質掃描對CSharp目錄回沒有測試:給一個叫 OrderTests 的 C# 測試目錄(xUnit/NUnit 慣例:測試專案目錄叫 *.Tests、*Tests,
        裡面的檔名不一定含 test),裡面 2 支 .cs 要被列出來(標 unsupported、講要 Semgrep),不是回「沒有測試」;obj/ 照舊不掃。
        給的目錄本身就叫 OrderTests、cd 進去給 . 也一樣。人工分類:這 2 支是測試檔,obj 裡那支是建置產物。"""
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / 'OrderTests'
            for rel in ('OrderTests.csproj', 'PlaceOrder.cs', 'Cancel/CancelOrder.cs', 'obj/Debug/net9.0/OrderTests.AssemblyInfo.cs'):
                (proj / rel).parent.mkdir(parents=True, exist_ok=True)
                (proj / rel).write_text('// x\n', encoding='utf-8')
            for args, cwd in (([str(proj)], None), (['.'], str(proj))):
                with self.subTest(args=args):
                    run = subprocess.run([sys.executable, str(TOOL), *args, '--json'], capture_output=True, text=True, timeout=60, cwd=cwd)
                    out = json.loads(run.stdout)
                    names = sorted(Path(i['path']).name for i in out['inputs'])
                    self.assertEqual(names, ['CancelOrder.cs', 'PlaceOrder.cs'], run.stdout)
                    self.assertEqual({i['status'] for i in out['inputs']}, {'unsupported'})

    def test_python_dir_name_does_not_pull_in_helpers(self):
        """Python 照 pytest 預設的收集規則(檔名 test_*.py、*_test.py)只認檔名與相對路徑:給 tests/ 目錄時旁邊的 helpers.py 不算測試檔
        (把目錄名也算進去的話它會被列成 no_tests、整次變不完整)。人工分類:test_a.py 是測試、helpers.py 不是。"""
        with tempfile.TemporaryDirectory() as td:
            tests = Path(td) / 'tests'
            tests.mkdir()
            (tests / 'test_a.py').write_text('def test_x():\n    assert 1 == 2 - 1\n', encoding='utf-8')
            (tests / 'helpers.py').write_text('def make():\n    return 1\n', encoding='utf-8')
            run = subprocess.run([sys.executable, str(TOOL), str(tests), '--json'], capture_output=True, text=True, timeout=60)
            out = json.loads(run.stdout)
        self.assertEqual(sorted(Path(i['path']).name for i in out['inputs']), ['test_a.py'])
        self.assertEqual(run.returncode, 0)

    def _dir_case(self, td, rel, csproj=None):
        d = Path(td) / 'case' / rel
        (d / 'src').mkdir(parents=True, exist_ok=True)
        (d / 'src' / 'app.ts').write_text('export const a = 1;\n', encoding='utf-8')
        if csproj is not None:
            (d / (Path(rel).name + '.csproj')).write_bytes(csproj if isinstance(csproj, bytes) else csproj.encode('utf-8'))
        return d

    def _dir_listed(self, d):
        run = subprocess.run([sys.executable, str(TOOL), str(d), '--json'], capture_output=True, text=True, timeout=60)
        out = json.loads(run.stdout)
        return run, out, [i['status'] for i in out['inputs']]

    def test_dir_name_needs_test_word_not_letters(self):
        """代碼審 code-CSharp問題單輸出批 r1 G3、r2 H1:給的那一層目錄名拆成詞(先按 ._- 切段、每段再按駝峰切,連續大寫的縮寫也切對:
        APITests→API|Tests、MyAppUITests→My|App|UI|Tests、TestProject1→Test|Project|1),任一詞不分大小寫等於 test 或 tests 就是測試目錄;
        整段全小寫且以 tests 結尾(unittests、apitests、e2etests)也算。上層目錄不看。
        人工分類(正例):OrderTests、Order.Tests、tests、UnitTest、e2e-tests、__tests__、Tests.Unit、IntegrationTest、ViewModelTests、Acme.API.Tests、
        APITests、MyAppUITests、Acme.UITests、XMLTests、unittests、apitests、e2etests、TestProject1、Acme.apitests(分段後那段全小寫以 tests 結尾)都是測試專案或測試目錄(裡面的檔要列)。
        (反例):latest-web、contest、attest、testdata(Go 慣例放測試素材)、latest 只是名字裡有 test 字母、裡面是正式碼(要回 no_tests、rc 2);
        上層目錄叫 latest 或 Billing.Tests 都不能把底下 Src/ 的正式碼拉進來。"""
        hit = ('OrderTests', 'Order.Tests', 'tests', 'UnitTest', 'e2e-tests', '__tests__', 'Tests.Unit', 'IntegrationTest', 'ViewModelTests',
               'Acme.API.Tests', 'APITests', 'MyAppUITests', 'Acme.UITests', 'XMLTests', 'unittests', 'apitests', 'e2etests', 'TestProject1', 'Acme.apitests')
        miss = ('latest-web', 'contest', 'attest', 'testdata', 'latest', 'latest/Src', 'Billing.Tests/Src')
        with tempfile.TemporaryDirectory() as td:
            for rel in hit + miss:
                self._dir_case(td, rel)
            for rel in hit:
                with self.subTest(hit=rel):
                    run, out, st = self._dir_listed(Path(td) / 'case' / rel)
                    self.assertEqual([Path(i['path']).name for i in out['inputs']], ['app.ts'], run.stdout)
                    self.assertNotEqual(st, ['no_tests'], run.stdout)
            for rel in miss:
                with self.subTest(miss=rel):
                    run, out, st = self._dir_listed(Path(td) / 'case' / rel)
                    self.assertEqual(run.returncode, 2, run.stdout)
                    self.assertEqual(st, ['no_tests'], run.stdout)

    def test_dotnet_test_project_by_csproj_structure(self):
        """代碼審 code-CSharp問題單輸出批 r2 H1 (a):名字不含 test 的目錄,那一層有 .NET 專案檔且宣告成測試專案(IsTestProject 為 true、
        參考 Microsoft.NET.Test.Sdk 套件、或用 MSTest.Sdk)就算測試目錄。依據:.NET 官方文件以測試 SDK 與 IsTestProject 屬性判測試專案。
        人工分類(正例):三種宣告各一,目錄名 Billing.Checks 不含 test,裡面是測試。(反例):一般類別庫專案檔、宣告藏在前 64KB 之後(只讀前段,
        不整支讀進來)、專案檔讀不到——都回 no_tests、不當掉。"""
        plain = '<Project Sdk="Microsoft.NET.Sdk">\n  <PropertyGroup><TargetFramework>net9.0</TargetFramework></PropertyGroup>\n</Project>\n'
        pos = {
            'sdkref': '<Project Sdk="Microsoft.NET.Sdk">\n  <ItemGroup>\n    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.12.0" />\n  </ItemGroup>\n</Project>\n',
            'istest': '<Project Sdk="Microsoft.NET.Sdk">\n  <PropertyGroup>\n    <IsTestProject>true</IsTestProject>\n  </PropertyGroup>\n</Project>\n',
            'mstestsdk': '<Project Sdk="MSTest.Sdk/3.6.4">\n  <PropertyGroup><TargetFramework>net9.0</TargetFramework></PropertyGroup>\n</Project>\n',
        }
        neg = {
            'plain': plain,
            'istestfalse': plain.replace('</PropertyGroup>', '<IsTestProject>false</IsTestProject></PropertyGroup>'),
            'late': '<Project Sdk="Microsoft.NET.Sdk">\n<!--' + ' ' * (80 * 1024) + '-->\n<ItemGroup><PackageReference Include="Microsoft.NET.Test.Sdk" /></ItemGroup></Project>\n',
        }
        with tempfile.TemporaryDirectory() as td:
            for k, body in pos.items():
                with self.subTest(pos=k):
                    d = self._dir_case(td, f'{k}/Billing.Checks', body)
                    run, out, st = self._dir_listed(d)
                    self.assertEqual([Path(i['path']).name for i in out['inputs']], ['app.ts'], run.stdout)
                    self.assertNotEqual(st, ['no_tests'], run.stdout)
            for k, body in neg.items():
                with self.subTest(neg=k):
                    d = self._dir_case(td, f'{k}/Billing.Core', body)
                    run, out, st = self._dir_listed(d)
                    self.assertEqual((run.returncode, st), (2, ['no_tests']), run.stdout + run.stderr)
            d = self._dir_case(td, 'unreadable/Billing.Core', pos['sdkref'])
            proj = d / 'Billing.Core.csproj'
            proj.chmod(0)
            try:
                run, out, st = self._dir_listed(d)
            finally:
                proj.chmod(0o644)
            self.assertEqual((run.returncode, st), (2, ['no_tests']), run.stdout + run.stderr)

    def test_dir_name_split_long_name_is_fast(self):
        """代碼審 code-CSharp問題單輸出批 r2 H1:2000 字元的目錄名拆詞判讀要在 1 秒內(拆詞不能回溯爆炸)。"""
        sys.path.insert(0, str(TOOL.parent))
        try:
            import test_quality_scan as tqs
        finally:
            sys.path.pop(0)
        import time
        for name in ('Ab' * 1000, 'A' * 2000, 'a1' * 1000, ('x.' * 1000)[:2000], 'Tes' * 666 + 'xy'):
            with self.subTest(name=name[:12]):
                t0 = time.monotonic()
                got = tqs.dir_name_is_test(name)
                self.assertLess(time.monotonic() - t0, 1.0)
                self.assertFalse(got)

    def test_no_candidates_message_says_what_was_looked_for(self):
        """找不到時不能只說 no test candidates discovered:要講「這個目錄底下沒有檔名或路徑含 test 的檔」並指出怎麼辦(直接給測試檔)。
        人工分類:Src/ 底下只有正式碼、沒有任何名字含 test 的檔。"""
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / 'Src'
            src.mkdir()
            (src / 'Order.cs').write_text('// x\n', encoding='utf-8')
            run = subprocess.run([sys.executable, str(TOOL), str(src)], capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 2)
        self.assertIn('no_tests', run.stdout)
        self.assertIn('沒有檔名或路徑含 test', run.stdout)
        self.assertIn('直接給測試檔', run.stdout)
        self.assertNotIn('no test candidates discovered', run.stdout)

    def test_untrusted_module_is_not_executed(self):
        rc, out = self.scan('raise RuntimeError("DO NOT IMPORT")\ndef test_total():\n    assert total(3, 5) == 15\n')
        self.assertEqual(rc, 0)
        self.assertEqual(out['findings'], [])

    def test_backend_errors_and_skipped_snapshot_are_not_clean(self):
        for payload in ({'results': [], 'errors': [{'message': 'parse failed'}], 'paths': {'scanned': []}},
                        {'results': [], 'errors': [], 'paths': {'scanned': []}}):
            with self.subTest(payload=payload), tempfile.TemporaryDirectory() as td:
                source = Path(td) / 'Test.swift'
                source.write_text('func testTotal() { XCTAssertEqual(total(3, 5), 15) }')
                fake = Path(td) / 'semgrep'
                fake.write_text('#!' + sys.executable + '\nprint(' + repr(json.dumps(payload)) + ')\n')
                fake.chmod(0o700)
                run = subprocess.run([sys.executable, str(TOOL), str(source), '--json', '--semgrep', str(fake)], capture_output=True, text=True, timeout=20)
                out = json.loads(run.stdout)
                self.assertEqual(run.returncode, 2)
                self.assertEqual(out['inputs'][0]['status'], 'error')
                self.assertFalse(out['complete'])

    def test_semgrep_findings_decode_once_and_reject_out_of_range_line(self):
        module = self.semgrep_module()
        source = Path('/isolated/test_snapshot.php')
        original = Path('/project/test_price.php')

        class Raw:
            calls = 0

            def decode(self, encoding):
                self.calls += 1
                return 'first line\nsecond line\n'

        raw = Raw()
        result = {
            'results': [
                {'check_id': 'lumos.same-comparison', 'path': str(source), 'start': {'line': 1}},
                {'check_id': 'lumos.same-comparison', 'path': str(source), 'start': {'line': 2}},
            ]
        }
        findings = module.backend_findings(result, source, original, raw)
        self.assertEqual(raw.calls, 1)
        self.assertEqual([item['snippet'] for item in findings], ['first line', 'second line'])

        result['results'][1]['start']['line'] = 3
        with self.assertRaisesRegex(ValueError, 'invalid finding location'):
            module.backend_findings(result, source, original, b'first line\nsecond line\n')

    @unittest.skipUnless(os.name == 'posix', 'POSIX process group qualification')
    def test_semgrep_backend_stops_worker_after_launcher_exit(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / 'Test.swift'
            source.write_text('func testTotal() { XCTAssertEqual(total(3, 5), 15) }')
            pidfile = root / 'worker.pid'
            fake = root / 'semgrep'
            fake.write_text(
                '#!' + sys.executable + '\n'
                'import json,subprocess,sys\nfrom pathlib import Path\n'
                "p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'],"
                'stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)\n'
                'Path(' + repr(str(pidfile)) + ').write_text(str(p.pid))\n'
                "source=sys.argv[-1]\nprint(json.dumps({'results':[],'errors':[],"
                "'paths':{'scanned':[source]},'version':'fixture'}))\n"
            )
            fake.chmod(0o700)
            run = subprocess.run(
                [sys.executable, str(TOOL), str(source), '--json', '--semgrep', str(fake)],
                capture_output=True, text=True, timeout=20,
            )
            out = json.loads(run.stdout)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertEqual(out['inputs'][0]['status'], 'scanned')
            self.assertTrue(pidfile.exists(), 'worker actually launched')
            pid = int(pidfile.read_text())
            self.addCleanup(lambda: os.kill(pid, 9) if self.alive(pid) else None)
            deadline = time.monotonic() + 2
            while self.alive(pid) and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertFalse(self.alive(pid))

    def test_semgrep_out_of_range_is_structured_unavailable(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / 'Test.swift'
            source.write_text('func testTotal() { XCTAssertEqual(total(3, 5), 15) }')
            fake = root / 'semgrep'
            fake.write_text(
                '#!' + sys.executable + '\nimport json,sys\n'
                "source=sys.argv[-1]\nprint(json.dumps({'results':[{'check_id':'lumos.same-comparison',"
                "'path':source,'start':{'line':99}}],'errors':[],"
                "'paths':{'scanned':[source]},'version':'fixture'}))\n"
            )
            fake.chmod(0o700)
            run = subprocess.run(
                [sys.executable, str(TOOL), str(source), '--json', '--semgrep', str(fake)],
                capture_output=True, text=True, timeout=20,
            )
            out = json.loads(run.stdout)
            self.assertEqual(run.returncode, 2)
            self.assertFalse(out['complete'])
            self.assertEqual(out['inputs'][0]['status'], 'unavailable')
            self.assertIn('invalid finding location', out['inputs'][0]['reason'])

    @staticmethod
    def stream_holding_semgrep(root, mode):
        record = root / 'calls.jsonl'
        fake = root / 'semgrep'
        fake.write_text(
            '#!' + sys.executable + '\n'
            'import json,os,subprocess,sys,time\nfrom pathlib import Path\n'
            "p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'])\n"
            'with open(' + repr(str(record)) + ",'a') as f:\n"
            "    f.write(json.dumps({'pid':p.pid,'cwd_has_rules':Path('rules.json').is_file(),"
            "'metrics':os.environ.get('SEMGREP_SEND_METRICS')})+'\\n')\n"
            'if ' + repr(mode) + " == 'hang':\n    time.sleep(60)\n"
            "source=sys.argv[-1]\nprint(json.dumps({'results':[],'errors':[],"
            "'paths':{'scanned':[source]},'version':'fixture'}),flush=True)\n"
            'sys.exit(3 if ' + repr(mode) + " == 'nonzero' else 0)\n"
        )
        fake.chmod(0o700)
        return fake, record

    def calls(self, record):
        rows = [json.loads(line) for line in record.read_text().splitlines()]
        for row in rows:
            self.addCleanup(lambda pid=row['pid']: os.kill(pid, 9) if self.alive(pid) else None)
        return rows

    def assert_stopped(self, pid):
        deadline = time.monotonic() + 2
        while self.alive(pid) and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertFalse(self.alive(pid))

    @unittest.skipUnless(os.name == 'posix', 'POSIX process group qualification')
    def test_semgrep_backend_outcomes_stop_stream_holding_worker(self):
        cases = [('success', 'scanned', None), ('nonzero', 'error', 3), ('hang', 'timeout', None)]
        for mode, status, returncode in cases:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                source = root / 'Test.swift'
                source.write_text('func testTotal() { XCTAssertEqual(total(3, 5), 15) }')
                fake, record = self.stream_holding_semgrep(root, mode)
                module = self.semgrep_module()
                module.BACKEND_TIMEOUT = 2
                started = time.monotonic()
                entry, _ = module.scan(source, 'swift', str(fake))
                [call] = self.calls(record)
                self.assertTrue(call['cwd_has_rules'], 'backend ran inside the isolated rules directory')
                self.assertEqual(call['metrics'], 'off')
                self.assertEqual(entry['status'], status, entry)
                self.assertEqual(entry.get('returncode'), returncode)
                limit = 6 if mode == 'hang' else 1.5
                self.assertLess(time.monotonic() - started, limit, 'exit is classified by the launcher, timeout by its budget')
                self.assert_stopped(call['pid'])

    @unittest.skipUnless(os.name == 'posix', 'POSIX process group qualification')
    def test_sigterm_during_semgrep_stops_scan_and_backend(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            sources = [root / 'A.swift', root / 'B.swift']
            for source in sources:
                source.write_text('func testTotal() { XCTAssertEqual(total(3, 5), 15) }')
            fake, record = self.stream_holding_semgrep(root, 'hang')
            process = subprocess.Popen(
                [sys.executable, str(TOOL), *map(str, sources), '--json', '--semgrep', str(fake)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            self.addCleanup(lambda: process.kill() if process.poll() is None else None)
            deadline = time.monotonic() + 10
            while not record.exists() and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertTrue(record.exists(), 'first backend really started before the signal')
            process.send_signal(signal.SIGTERM)
            process.communicate(timeout=5)
            self.assertNotEqual(process.returncode, 0)
            [call] = self.calls(record)
            self.assert_stopped(call['pid'])

    def test_semgrep_report_over_evidence_limit_is_structured_unavailable(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / 'Test.swift'
            source.write_text('func testTotal() { XCTAssertEqual(total(3, 5), 15) }')
            fake = root / 'semgrep'
            fake.write_text(
                '#!' + sys.executable + '\nimport json,sys\n'
                "sys.stderr.write('x' * (11 * 1024 * 1024))\n"
                "print(json.dumps({'results':[],'errors':[],'paths':{'scanned':[sys.argv[-1]]},'version':'fixture'}))\n"
            )
            fake.chmod(0o700)
            run = subprocess.run(
                [sys.executable, str(TOOL), str(source), '--json', '--semgrep', str(fake)],
                capture_output=True, text=True, timeout=20,
            )
            out = json.loads(run.stdout)
            self.assertEqual(run.returncode, 2)
            self.assertFalse(out['complete'])
            self.assertEqual(out['inputs'][0]['status'], 'unavailable')
            self.assertIn('output exceeds 10 MiB', out['inputs'][0]['reason'])

    def test_python_scan_does_not_need_semgrep_runner_bundle(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ('test_quality_scan.py', 'test_quality_semgrep.py'):
                (root / name).write_bytes((TOOL.parent / name).read_bytes())
            self.assertFalse((root / 'test_quality.py').exists(), 'core runner really absent')
            sample = root / 'test_sample.py'
            sample.write_text('def test_total():\n    assert 1 + 1 == 2\n')
            run = subprocess.run(
                [sys.executable, str(root / 'test_quality_scan.py'), str(sample), '--json'],
                capture_output=True, text=True, timeout=20, cwd=root,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(run.stdout)['inputs'][0]['status'], 'scanned')

    def test_corpus_runner_reports_unavailable_languages(self):
        runner = TOOL.parent.parent / 'governance/eval/test_quality_corpus.py'
        run = subprocess.run([sys.executable, str(runner)], capture_output=True, text=True, timeout=30)
        out = json.loads(run.stdout)
        self.assertEqual(run.returncode, 2)
        self.assertFalse(out['complete'])
        self.assertFalse(out['supported_checks_match'])
        python_cases = [c for c in out['cases'] if c['language'] == 'python']
        self.assertEqual(len(python_cases), 4)
        self.assertEqual({c['status'] for c in python_cases}, {'verified_for_supported_rules'})
        self.assertEqual({c['status'] for c in out['cases'] if c['language'] != 'python'}, {'unavailable'})

    def test_optional_backend_missing_is_not_clean(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / 'TestTotal.swift'
            source.write_text('func testTotal() { XCTAssertEqual(total(3, 5), 15) }')
            run = subprocess.run([sys.executable, str(TOOL), str(source), '--json', '--semgrep', str(Path(td)/'missing-semgrep')], capture_output=True, text=True, timeout=20)
            out = json.loads(run.stdout)
            self.assertEqual(run.returncode, 2)
            self.assertFalse(out['complete'])
            self.assertEqual(out['inputs'][0]['status'], 'unavailable')

    def test_swift_testing_macro_is_not_claimed_supported(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / 'Test.swift'
            source.write_text('@Test func price() { #expect(total(3, 5) == 15) }')
            run = subprocess.run([sys.executable, str(TOOL), str(source), '--json', '--semgrep', str(Path(td)/'missing')], capture_output=True, text=True, timeout=20)
            out = json.loads(run.stdout)
            self.assertIn('Swift Testing #expect 未支援；僅 XCTest。', out['inputs'][0]['limitations'])
            self.assertFalse(out['complete'])

    def test_cross_language_corpus_python_cases_have_fixed_oracles(self):
        corpus = json.loads((TOOL.parent.parent / 'governance/eval/test-quality/corpus-v1.json').read_text())
        for case in corpus['cases']:
            if case['language'] == 'python':
                with self.subTest(case=case['id']):
                    rc, out = self.scan(case['source'], corpus['implementation']['source'])
                    self.assertEqual(rc, 0)
                    self.assertEqual(self.rules(out), case['expected_candidate_rules'])
        self.assertEqual({c['language'] for c in corpus['cases']},
                         {'python', 'kotlin', 'java', 'swift', 'csharp', 'javascript', 'typescript'})

    def test_missing_and_partial_inputs_are_not_clean(self):
        with tempfile.TemporaryDirectory() as td:
            good = Path(td) / 'test_good.py'
            good.write_text('def test_ok():\n    assert total(3, 5) == 15\n')
            run = subprocess.run([sys.executable, str(TOOL), str(good), str(Path(td)/'missing.py'), '--json'], capture_output=True, text=True, timeout=20)
            out = json.loads(run.stdout)
            self.assertEqual(run.returncode, 2)
            self.assertFalse(out['complete'])
            self.assertEqual(len(out['inputs']), 2)


if __name__ == '__main__':
    unittest.main()
