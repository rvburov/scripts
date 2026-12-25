"""Offline checks for account selection and its existing safety boundaries."""

import contextlib
import importlib.util
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


MODULE_PATH = Path(__file__).resolve().parents[1] / "github_sync.py"
SPEC = importlib.util.spec_from_file_location("github_sync_under_test", MODULE_PATH)
sync = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = sync
SPEC.loader.exec_module(sync)


class OwnerTests(unittest.TestCase):
    def setUp(self):
        for name in ("OWNER", "SETTINGS_PATH", "TIMEOUT", "NO_COLOR"):
            value = getattr(sync, name)
            self.addCleanup(setattr, sync, name, value)

    def detect(self, remotes, notices=None):
        """Use real URL parsing while stubbing only local Git/file discovery."""
        paths = [Path("projects") / name for name in remotes]

        def git(path, *args):
            if args == ("remote",):
                return "\n".join(remotes[path.name])
            self.fail(f"Owner detection unexpectedly ran Git: {args}")

        def urls(path, remote, push=False):
            self.assertFalse(push)
            return remotes[path.name][remote]

        with mock.patch.object(sync, "discover", return_value=(paths, notices or [], [])), \
                mock.patch.object(sync, "git", side_effect=git), \
                mock.patch.object(sync, "remote_urls", side_effect=urls):
            return sync.detect_owner(Path("projects"))

    def test_detects_second_account_from_remotes(self):
        owner = self.detect({
            "renamed-folder": {"origin": ["https://github.com/RomanBurov05/doc-registry.git"]},
            "other": {"origin": ["git@github.com:romanburov05/tree-view.git"]},
            "unlinked": {},
        })
        self.assertEqual(owner, "romanburov05")

    def test_origin_takes_precedence_over_upstream(self):
        owner = self.detect({"fork": {
            "origin": ["git@github.com:romanburov05/project.git"],
            "upstream": ["https://github.com/rvburov/project.git"],
        }})
        self.assertEqual(owner, "romanburov05")

    def test_falls_back_to_other_remote_when_origin_is_not_github(self):
        owner = self.detect({"project": {
            "origin": ["https://gitlab.example/work/project.git"],
            "github": ["https://github.com/rvburov/project.git"],
        }})
        self.assertEqual(owner, "rvburov")

    def test_mixed_accounts_require_explicit_owner(self):
        with self.assertRaisesRegex(sync.SyncError, "--owner"):
            self.detect({
                "personal": {"origin": ["https://github.com/rvburov/project.git"]},
                "work": {"origin": ["https://github.com/romanburov05/project.git"]},
            })

    def test_ambiguous_origin_requires_explicit_owner(self):
        with self.assertRaisesRegex(sync.SyncError, "--owner"):
            self.detect({"project": {"origin": [
                "https://github.com/rvburov/project.git",
                "https://github.com/romanburov05/project.git",
            ]}})

    def test_missing_remote_evidence_requires_explicit_owner(self):
        with self.assertRaisesRegex(sync.SyncError, "--owner"):
            self.detect({"unlinked": {}})

    def test_incomplete_discovery_requires_explicit_owner(self):
        with self.assertRaisesRegex(sync.SyncError, "--owner"):
            self.detect({"project": {"origin": ["https://github.com/rvburov/project.git"]}},
                        notices=["An unreadable directory was skipped"])

    def test_settings_are_separated_and_scoped_by_account(self):
        sync.configure_owner("rvburov")
        original_path = sync.SETTINGS_PATH
        original_data = sync._settings_data(sync.Settings(readonly={"rvburov/project"}))
        sync.configure_owner("RomanBurov05")
        self.assertEqual(sync.OWNER, "romanburov05")
        self.assertEqual(sync.SETTINGS_PATH, original_path.with_name("romanburov05.json"))
        self.assertEqual(sync._settings_data(sync.Settings())["owner"], "romanburov05")
        self.assertTrue(sync.scoped_id("romanburov05/project"))
        self.assertFalse(sync.scoped_id("rvburov/project"))
        with self.assertRaises(sync.SyncError):
            sync._settings_decode(original_data)
        sync.configure_owner("rvburov")
        self.assertEqual(sync.SETTINGS_PATH, original_path)
        self.assertEqual(sync._settings_decode(original_data).readonly, {"rvburov/project"})

    def test_invalid_owner_cannot_change_scope(self):
        sync.configure_owner("rvburov")
        for owner in ("", " ", "../romanburov05", "user/repo", "-user", "user-", "a" * 40):
            with self.subTest(owner=owner), self.assertRaises(sync.SyncError):
                sync.configure_owner(owner)
            self.assertEqual(sync.OWNER, "rvburov")

    def test_inventory_refuses_a_different_active_account(self):
        sync.configure_owner("romanburov05")
        with mock.patch.object(sync, "api", return_value={"login": "rvburov"}) as api:
            with self.assertRaisesRegex(sync.SyncError, "gh auth switch.*romanburov05"):
                sync.inventory()
        api.assert_called_once_with("user")

    def test_inventory_excludes_other_owners(self):
        sync.configure_owner("romanburov05")
        own = {"full_name": "RomanBurov05/project"}
        with mock.patch.object(sync, "api", side_effect=[
            {"login": "RomanBurov05"},
            [own, {"full_name": "rvburov/project"}],
        ]):
            self.assertEqual(sync.inventory(), {"romanburov05/project": own})

    def run_main(self, explicit_owner):
        session = mock.Mock(catalog={}, rows=[], missing={}, plain=[], notices=[])
        observed = []

        def load_settings():
            observed.append((sync.OWNER, sync.SETTINGS_PATH.name))
            return sync.Settings()

        with tempfile.TemporaryDirectory() as folder:
            argv = ["github_sync.py", "check", "--root", folder, "--no-color"]
            if explicit_owner:
                argv.extend(["--owner", "romanburov05"])
            with mock.patch.object(sys, "argv", argv), \
                    mock.patch.object(sync.shutil, "which", return_value="git"), \
                    mock.patch.object(sync, "command", return_value=subprocess.CompletedProcess(
                        ["git", "--version"], 0, "git version 2.47.1\n", "")), \
                    mock.patch.object(sync, "detect_owner", return_value="romanburov05") as detect, \
                    mock.patch.object(sync, "load_settings", side_effect=load_settings), \
                    mock.patch.object(sync, "Session", return_value=session), \
                    mock.patch.object(sync, "cleanup_refs", return_value=[]), \
                    contextlib.redirect_stdout(io.StringIO()):
                result = sync.main()
            self.assertEqual(result, 0)
            self.assertEqual(observed, [("romanburov05", "romanburov05.json")])
            session.scan.assert_called_once_with()
            session.show.assert_called_once_with()
            return detect

    def test_cli_explicit_owner_bypasses_detection(self):
        self.run_main(explicit_owner=True).assert_not_called()

    def test_cli_auto_detection_precedes_settings(self):
        self.run_main(explicit_owner=False).assert_called_once()

    @unittest.skipUnless(shutil.which("git"), "Git is required for local integration checks")
    def test_real_git_and_renamed_cli_use_remotes_instead_of_folder_names(self):
        def local_git(*args):
            return subprocess.run(["git", *map(str, args)], check=True, capture_output=True,
                                  text=True, encoding="utf-8", timeout=15)

        with tempfile.TemporaryDirectory(prefix="github-sync-owner-") as folder:
            root = Path(folder)
            project = root / "original-folder"
            local_git("init", "--quiet", project)
            local_git("-C", project, "remote", "add", "work-account",
                      "https://github.com/romanburov05/doc-registry.git")
            project.rename(root / "renamed unrelated folder")
            self.assertEqual(sync.detect_owner(root), "romanburov05")

            other = root / "another-project"
            local_git("init", "--quiet", other)
            local_git("-C", other, "remote", "add", "origin",
                      "https://github.com/rvburov/scripts.git")
            renamed_script = root / "renamed-account-checker.py"
            shutil.copyfile(MODULE_PATH, renamed_script)
            result = subprocess.run(
                [sys.executable, "-X", "utf8", str(renamed_script), "check", "--root", str(root)],
                capture_output=True, text=True, encoding="utf-8", timeout=20,
            )
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("--owner romanburov05", result.stderr)
            self.assertIn("--owner rvburov", result.stderr)
            self.assertNotIn("GitHub /", result.stdout)


class SshAliasTests(unittest.TestCase):
    def command_result(self, output):
        return subprocess.CompletedProcess(["ssh", "-G"], 0, output, "")

    def test_alias_is_resolved_to_github_without_connecting(self):
        with mock.patch.object(sync, "command", return_value=self.command_result(
                "host account-alias\nhostname github.com\nport 22\n")) as command:
            self.assertTrue(sync.ssh_github_host("account-alias"))
        args = command.call_args.args[0]
        self.assertEqual(args[0], "ssh")
        self.assertIn("-G", args)
        self.assertEqual(args[-1], "account-alias")

    def test_ssh_over_443_is_accepted(self):
        with mock.patch.object(sync, "command", return_value=self.command_result(
                "hostname ssh.github.com\nport 443\n")):
            self.assertTrue(sync.ssh_github_host("github-443-test"))

    def test_non_github_alias_and_unexpected_port_are_rejected(self):
        for alias, output in (
            ("evil-host-test", "hostname github.com.evil.example\nport 22\n"),
            ("wrong-port-test", "hostname github.com\nport 2222\n"),
            ("wrong-ssh-port-test", "hostname ssh.github.com\nport 22\n"),
        ):
            with self.subTest(alias=alias), mock.patch.object(
                    sync, "command", return_value=self.command_result(output)):
                self.assertFalse(sync.ssh_github_host(alias))

    def test_failed_ssh_config_lookup_is_rejected(self):
        with mock.patch.object(sync, "command", side_effect=sync.SyncError("ssh unavailable")):
            self.assertFalse(sync.ssh_github_host("unavailable-alias-test"))

    def test_alias_urls_preserve_owner_and_repository(self):
        with mock.patch.object(sync, "ssh_github_host", return_value=True):
            for url in ("git@work-alias:RomanBurov05/doc-registry.git",
                        "ssh://git@work-alias/RomanBurov05/doc-registry.git"):
                with self.subTest(url=url):
                    self.assertEqual(sync.github_id(url), "romanburov05/doc-registry")

    def test_alias_resolution_does_not_authorize_https_host(self):
        with mock.patch.object(sync, "ssh_github_host", return_value=True):
            self.assertIsNone(sync.github_id("https://work-alias/romanburov05/project.git"))

    def test_direct_https_url_never_invokes_ssh(self):
        with mock.patch.object(sync, "command", side_effect=AssertionError("SSH was invoked")):
            self.assertEqual(sync.github_id("https://github.com/rvburov/project.git"),
                             "rvburov/project")

    def test_direct_ssh_uri_never_invokes_config_resolution(self):
        with mock.patch.object(sync, "command", side_effect=AssertionError("SSH was invoked")):
            self.assertEqual(sync.github_id("ssh://git@github.com/romanburov05/project.git"),
                             "romanburov05/project")

    def test_malformed_or_hostile_urls_are_rejected(self):
        for url in (
            "git@-option:romanburov05/project.git",
            "git@bad host:romanburov05/project.git",
            "ssh://git@-option/romanburov05/project.git",
            "ssh://git@github.com:bad/romanburov05/project.git",
            "ssh://root@github.com/romanburov05/project.git",
            "https://github.com/romanburov05/project.git?redirect=evil",
            "https://github.com/romanburov05/project.git#fragment",
            "git@github.com:romanburov05/../project.git",
            "file:///romanburov05/project.git",
        ):
            with self.subTest(url=url), mock.patch.object(
                    sync, "command", side_effect=AssertionError("SSH was invoked")):
                self.assertIsNone(sync.github_id(url))


if __name__ == "__main__":
    unittest.main()
