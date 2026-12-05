#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tanner Golden
# SPDX-License-Identifier: MIT
"""Tests for this repository's .gitignore.

WHY THIS EXISTS. An ignore rule fails silently by construction: `git add`
succeeds, says nothing, and the file is simply not there. This scaffold ships
its .gitignore to every repository generated from it, so a pattern that is
wrong here is wrong everywhere, invisibly.

Two classes of bug have already been found in this file by hand - a duplicate
that silently revoked a negation fifty lines earlier, and directory names that
are SOURCE in mainstream ecosystems being ignored as though they were build
output. Both were invisible to every other check in the repository.

Each test runs the real .gitignore through `git check-ignore`, which is the
only authority on what git will actually do.

Run it:

    python3 .github/scripts/test_gitignore.py
"""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile
import unittest

GITIGNORE = pathlib.Path(__file__).resolve().parents[2] / '.gitignore'


class GitignoreTestCase(unittest.TestCase):
    """A throwaway repository carrying nothing but the real .gitignore."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.root = pathlib.Path(tempfile.mkdtemp(prefix='gitignore-test-'))
        subprocess.run(['git', 'init', '-q', '.'], cwd=cls.root, check=True)
        shutil.copy(GITIGNORE, cls.root / '.gitignore')

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.root, ignore_errors=True)

    def ignored(self, path: str) -> bool:
        return subprocess.run(
            ['git', 'check-ignore', '-q', '--no-index', path],
            cwd=self.root, capture_output=True,
        ).returncode == 0

    def assertTracked(self, *paths: str) -> None:
        for p in paths:
            self.assertFalse(
                self.ignored(p),
                f'{p} is IGNORED - `git add` would silently drop it',
            )

    def assertIgnored(self, *paths: str) -> None:
        for p in paths:
            self.assertTrue(self.ignored(p), f'{p} is tracked but should be ignored')

    def assertTrackedWithoutCase(self, *paths: str) -> None:
        """Tracked on macOS and Windows too, where git matches without regard to case."""
        for p in paths:
            result = subprocess.run(
                ['git', '-c', 'core.ignorecase=true', 'check-ignore', '-q', '--no-index', p],
                cwd=self.root, capture_output=True,
            )
            self.assertNotEqual(result.returncode, 0, f'{p} is IGNORED where case does not matter')


class TestLeftoversDoNotReachIntoContent(GitignoreTestCase):
    """Python packaging leftovers, kept to the places they are leftovers."""

    def test_a_downloads_folder_below_the_root_is_content(self) -> None:
        """Unanchored, `downloads/` hid assets/downloads/ whole, re-includes and all."""
        self.assertTracked('assets/downloads/press-kit.zip', 'docs/downloads/guide.md')
        self.assertIgnored('downloads/setup.tar.gz')

    def test_an_env_folder_survives_where_case_does_not_matter(self) -> None:
        """`ENV/` matched every `env/` on macOS and Windows: Terraform's among them."""
        self.assertTrackedWithoutCase('env/prod/main.tf', 'src/env/index.ts')


class TestCredentialStores(GitignoreTestCase):
    def test_login_files_are_ignored(self) -> None:
        self.assertIgnored('.pypirc', '.netrc', '_netrc', '.git-credentials',
                           '.docker/config.json', 'tools/.docker/config.json')

    def test_a_docker_folder_that_is_not_dockers_own_is_left_alone(self) -> None:
        self.assertTracked('docker/config.json')


class TestSourceDirectoriesAreNotSwallowed(GitignoreTestCase):
    """Names that are SOURCE in mainstream ecosystems, not build output.

    This scaffold imposes no directory structure - that is its entire premise -
    so it must not quietly decide that a whole tree is disposable.
    """

    def test_lib_is_source_in_ruby_elixir_and_javascript(self) -> None:
        # Ruby gems and Elixir applications keep ALL their source in lib/.
        self.assertTracked(
            'lib/my_gem.rb',
            'lib/my_app/application.ex',
            'lib/index.ts',
            'src/lib/Button.svelte',   # SvelteKit's $lib root
        )

    def test_pkg_is_source_under_the_standard_go_layout(self) -> None:
        self.assertTracked('pkg/service/main.go', 'pkg/api/handler.go')

    def test_bin_holds_committed_entry_points(self) -> None:
        # Rails ships bin/rails and bin/setup; npm packages ship bin/cli.js.
        self.assertTracked('bin/rails', 'bin/cli.js', 'bin/setup')

    def test_a_python_virtualenv_is_still_ignored_wholesale(self) -> None:
        # The reason lib/ and bin/ were ever listed. venv/ covers them, so
        # removing the bare names loses nothing.
        self.assertIgnored(
            'venv/lib/python3.12/site-packages/x.py',
            'venv/bin/activate',
            '.venv',
        )


class TestBuildOutputIsIgnoredAtAnyDepth(GitignoreTestCase):
    """Unanchored on purpose: monorepos and multi-module builds need depth."""

    def test_output_at_the_repository_root(self) -> None:
        self.assertIgnored('build/app.o', 'dist/bundle.js', 'out/x', 'target/x')

    def test_output_nested_in_a_monorepo_or_multi_module_build(self) -> None:
        # Anchoring these to the root would start committing build output for
        # Gradle multi-project, Maven multi-module, and every JS monorepo.
        self.assertIgnored(
            'sub/build/classes/Main.class',      # Gradle multi-project
            'module/target/app.jar',             # Maven multi-module
            'packages/ui/dist/index.js',         # JS monorepo
            'apps/web/.next/build-manifest.json',
        )

    def test_dependency_and_cache_directories(self) -> None:
        self.assertIgnored(
            'node_modules/react/index.js',
            'deep/node_modules/x/y.js',
            '.cache/x',
            'coverage/lcov.info',
        )


class TestTheJavaBuildNegation(GitignoreTestCase):
    """A Java package literally named `build` is source, not output."""

    def test_a_source_package_named_build_survives(self) -> None:
        self.assertTracked(
            'src/main/java/com/example/build/Builder.java',
            'src/test/java/com/example/build/BuilderTest.java',
        )

    def test_ordinary_build_output_is_still_ignored(self) -> None:
        self.assertIgnored('build/libs/app.jar')

    def test_a_package_named_build_in_a_nested_module_survives(self) -> None:
        self.assertTracked(
            'app/src/main/java/com/acme/build/Foo.java',     # Gradle multi-project, Android
            'app/src/main/kotlin/com/acme/dist/Bar.kt',
            'core/src/test/scala/acme/target/Spec.scala',
            'src/Web/wwwroot/lib/bootstrap/dist/css/bootstrap.css',  # ASP.NET's client libraries
        )

    def test_nested_output_beside_the_source_is_still_ignored(self) -> None:
        self.assertIgnored('app/build/outputs/app.apk', 'crates/core/target/debug/core',
                           'packages/ui/dist/index.js', 'internal/x/thing.o')

    def test_output_under_src_is_still_ignored(self) -> None:
        """A .NET solution keeps each project in src/<Project>/, and its obj/ and bin/ there."""
        self.assertIgnored('src/Widget/obj/project.assets.json', 'src/Widget.Api/obj/Debug/x.dll',
                           'src/app/dist/bundle.js', 'src/web/build/index.html',
                           'src/module/target/classes/A.class', 'src/Widget/out/x.txt')


class TestGoAndVendoredSource(GitignoreTestCase):
    """Go's code folders and a tree vendored whole are source, whatever their folders are called."""

    def test_go_packages_named_like_output_survive(self) -> None:
        self.assertTracked('internal/build/build.go', 'cmd/tool/dist/main.go', 'pkg/out/out.go')

    def test_a_vendored_tree_is_kept_whole(self) -> None:
        self.assertTracked('vendor/github.com/docker/docker/api/types/build/build.go',
                           'vendor/rustversion/build/build.rs', 'third_party/zlib/obj/README')

    def test_secrets_in_a_vendored_tree_are_still_ignored(self) -> None:
        self.assertIgnored('vendor/x/.env', 'third_party/y/server.pem')

    def test_a_go_module_below_the_root_keeps_them_too(self) -> None:
        self.assertTracked('backend/internal/build/b.go', 'services/api/pkg/target/t.go',
                           'backend/vendor/x/build/b.go', 'backend/cmd/tool/dist/main.go')

    def test_output_in_a_workspace_package_is_still_ignored(self) -> None:
        self.assertIgnored('packages/ui/dist/index.js', 'apps/web/build/x.js')

    def test_a_source_package_named_coverage_survives(self) -> None:
        self.assertTracked('src/main/java/com/acme/coverage/C.java', 'src/main/kotlin/com/acme/coverage/C.kt')
        self.assertIgnored('coverage/lcov.info', 'src/web/coverage/index.html')


class TestEnvironmentFiles(GitignoreTestCase):
    """Every .env variant is a credential file until proven otherwise."""

    def test_every_variant_is_ignored(self) -> None:
        self.assertIgnored(
            '.env', '.env.local', '.env.production', '.env.staging',
            '.env.development', '.env.test', '.env.prod.local',
        )

    def test_the_committed_example_is_not(self) -> None:
        self.assertTracked('.env.example')

    def test_key_material_is_ignored(self) -> None:
        self.assertIgnored('server.pem', 'id_rsa.key', 'certs/tls.pem')

    def test_keystores_and_private_keys_are_ignored(self) -> None:
        self.assertIgnored(
            'app/release.keystore', 'keystore.jks', 'cert.p12', 'cert.pfx',
            'AuthKey_ABC123.p8', 'putty.ppk',
            'id_rsa', 'id_dsa', 'id_ecdsa', 'id_ed25519', 'deploy/id_ed25519',
        )

    def test_a_public_key_is_not(self) -> None:
        self.assertTracked('id_ed25519.pub', 'keys/id_rsa.pub')

    def test_infrastructure_state_and_variables_are_ignored(self) -> None:
        # Terraform state holds every secret a plan touched, in plain text.
        self.assertIgnored(
            'terraform.tfstate', 'terraform.tfstate.backup', 'infra/terraform.tfstate',
            'prod.tfvars', 'secrets.auto.tfvars', 'secrets.tfvars.json',
        )

    def test_the_provider_lock_is_not(self) -> None:
        # The lock pins providers, holds no secret, and is meant to be committed.
        self.assertTracked('.terraform.lock.hcl')

    def test_direnv_files_are_ignored(self) -> None:
        self.assertIgnored('.envrc', '.direnv/python-3.12/bin/python')


class TestFilesThatLookLikeOutputButAreSource(GitignoreTestCase):
    """A broad pattern must not swallow the files a project has to commit."""

    def test_the_build_wrappers_jars_are_tracked(self) -> None:
        # `./gradlew` and `./mvnw` cannot start without these.
        self.assertTracked(
            'gradle/wrapper/gradle-wrapper.jar',
            'services/api/gradle/wrapper/gradle-wrapper.jar',
            '.mvn/wrapper/maven-wrapper.jar',
        )

    def test_every_other_jar_is_still_ignored(self) -> None:
        self.assertIgnored('lib/vendor.jar', 'build/libs/app.jar', 'tools/helper.jar')

    def test_an_archive_in_assets_is_tracked(self) -> None:
        self.assertTracked('assets/fonts/inter.zip', 'assets/print/press-kit.tar.gz')

    def test_an_archive_in_hidden_assets_is_tracked(self) -> None:
        self.assertTracked('.assets/fonts/inter.zip', '.assets/print/press-kit.tar.gz', '.assets/kits/old.rar')

    def test_an_archive_anywhere_else_is_still_ignored(self) -> None:
        self.assertIgnored('dist/release.zip', 'release.tar.gz', 'out/bundle.rar')

    def test_a_keynote_deck_in_assets_is_tracked(self) -> None:
        self.assertTracked('assets/slides/launch-talk.key', '.assets/slides/launch-talk.key')


class TestToolOutputIsIgnored(GitignoreTestCase):
    """Caches and reports the common tools write beside the code."""

    def test_python_tool_caches(self) -> None:
        self.assertIgnored(
            '.pytest_cache/v/cache/lastfailed', '.mypy_cache/3.12/x.json',
            '.ruff_cache/0.6.0/x', '.tox/py312/x', '.nox/tests/x',
            '.ipynb_checkpoints/notebook-checkpoint.ipynb',
        )

    def test_coverage_output(self) -> None:
        self.assertIgnored('.coverage', '.coverage.host.1234', 'htmlcov/index.html')

    def test_compiled_classes_and_visual_studio_state(self) -> None:
        self.assertIgnored('Foo.class', 'obj/Debug/x', '.vs/x/v17/.suo', 'MyApp.csproj.user', 'MyApp.suo')

    def test_dotnet_xcode_android_flutter_and_scala_state(self) -> None:
        self.assertIgnored('src/App/bin/Debug/net9.0/App.pdb', 'src/App/bin/Release/App.dll',
                           'TestResults/x.trx', 'App.1.0.0.nupkg', 'App.xcodeproj/xcuserdata/me.xcuserdatad/x',
                           'DerivedData/x', 'android/app/.cxx/x', '.kotlin/sessions/x', 'app.iml',
                           'app-release.aab', 'java_pid1.hprof', '.flutter-plugins-dependencies', '.bsp/sbt.json',
                           '.metals/x', '.bloop/x', 'android/keystore.properties', 'android/key.properties',
                           'ios/App.mobileprovision', '.bundle/config')

    def test_bin_entry_points_stay_beside_them(self) -> None:
        self.assertTracked('bin/rails', 'src/W/bin/tool.sh')

    def test_end_to_end_reports(self) -> None:
        self.assertIgnored('playwright-report/index.html', 'test-results/x/trace.zip', 'blob-report/x')

    def test_yarn_state_without_its_committed_folders(self) -> None:
        self.assertIgnored('.yarn/cache/x.zip', '.yarn/install-state.gz', '.pnp.cjs', '.pnp.loader.mjs')
        self.assertTracked('.yarn/releases/yarn-4.5.0.cjs', '.yarn/plugins/x.cjs', '.yarn/patches/x.patch')


class TestEcosystemsBeyondTheFirstFew(GitignoreTestCase):
    """What other stacks write, and the secrets they keep, by names that are never source."""

    def test_javascript_framework_and_host_output(self) -> None:
        self.assertIgnored('.turbo/cache/x', '.vercel/project.json', '.svelte-kit/output/x', '.astro/types.d.ts',
                           '.nx/cache/x', 'storybook-static/index.html', 'pkg-1.0.0.tgz', '.dev.vars',
                           '.dev.vars.staging')

    def test_the_nx_wrapper_is_kept(self) -> None:
        self.assertTracked('.nx/nxw.js')

    def test_python_r_and_julia_secrets_and_state(self) -> None:
        self.assertIgnored('db.sqlite3', 'mysite/local_settings.py', '.streamlit/secrets.toml', '.Renviron',
                           '.httr-oauth', '.Rhistory', '.RData', 'pkg.Rcheck/00check.log', 'src/a.jl.123.cov')

    def test_native_and_other_toolchains(self) -> None:
        self.assertIgnored('CMakeUserPresets.json', 'compile_commands.json', 'CMakeFiles/x', 'vcpkg_installed/x',
                           '.pio/libdeps/x',
                           '.zig-cache/x', 'zig-out/bin/app', '.build/debug/x', '.dart_tool/x', '.godot/x',
                           '.terraformrc')

    def test_test_fixtures_and_3d_models_are_kept(self) -> None:
        self.assertTracked('tests/fixtures/sample.zip', 'tests/data/expected.out', 'tests/lib/plugin.jar',
                           'assets/models/teapot.obj', '.assets/models/teapot.obj')

    def test_a_yarn_zero_install_cache_is_kept_once_its_folder_is(self) -> None:
        self.assertIgnored('.yarn/cache/react-npm-19.zip')

    def test_ruby_php_elixir_perl_and_lua_output(self) -> None:
        self.assertIgnored('_build/dev/lib/w/ebin/Elixir.W.beam', 'erl_crash.dump', 'pkg/widget-0.1.0.gem',
                           '.phpunit.result.cache', 'blib/lib/W.pm', 'MYMETA.json', 'lua_modules/x',
                           'vendor/bundle/ruby/3.3.0/gems/x.rb', 'api/vendor/bundle/x', 'auth.json',
                           'infra/plan.tfplan', 'docs/_build/html/index.html', '.hugo_build.lock')
        self.assertTracked('lib/widget.ex', 'priv/repo/seeds.exs', 'config/runtime.exs', 'vendor/x/bundle.go')

    def test_game_engine_plugins_are_kept(self) -> None:
        self.assertTracked('Assets/Plugins/x86_64/steam_api64.dll', 'Assets/Plugins/iOS/libNative.a',
                           'Assets/Plugins/Android/billing.aar', 'Assets/StreamingAssets/levels.zip',
                           'Assets/Models/ship.obj', 'Plugins/Foo/ThirdParty/lib/foo.lib',
                           'addons/ext/bin/libext.so')
        self.assertIgnored('Assets/Plugins/key.pem', 'addons/ext/.env', 'Assets/Plugins/.DS_Store')


class TestEditorConfiguration(GitignoreTestCase):
    """The four VS Code files a team shares, the README logging them, and nothing else."""

    def test_the_shared_four_are_tracked(self) -> None:
        self.assertTracked(
            '.vscode/settings.json',
            '.vscode/extensions.json',
            '.vscode/launch.json',
            '.vscode/tasks.json',
        )

    def test_the_folder_log_is_tracked(self) -> None:
        self.assertTracked('.vscode/README.md')

    def test_everything_else_under_vscode_is_ignored(self) -> None:
        self.assertIgnored('.vscode/private.json', '.vscode/ipch/x')


class TestNoDuplicatePatterns(GitignoreTestCase):
    """A restated pattern silently revokes any negation between the two."""

    def test_every_pattern_appears_once(self) -> None:
        seen: dict[str, int] = {}
        duplicates = []
        for number, raw in enumerate(GITIGNORE.read_text(encoding='utf-8').splitlines(), 1):
            line = raw.strip()
            if not line or line.startswith('#'):
                continue
            if line in seen:
                duplicates.append(f'{line!r} at lines {seen[line]} and {number}')
            else:
                seen[line] = number
        self.assertEqual(duplicates, [], 'duplicate patterns: ' + '; '.join(duplicates))


if __name__ == '__main__':
    unittest.main(verbosity=2)
