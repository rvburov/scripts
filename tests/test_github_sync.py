"""Offline checks for account selection and its existing safety boundaries."""

import contextlib
import importlib.util
import io
import os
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
        for name in ("OWNER", "SETTINGS_PATH", "TIMEOUT", "NO_COLOR", "API_MODE", "SSH_ACTIVE", "PROJECTS_ROOT"):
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

    def test_inventory_excludes_other_owners(self):
        sync.configure_owner("romanburov05")
        own = {"full_name": "RomanBurov05/project"}
        with mock.patch.object(sync, "api", return_value=[own, {"full_name": "rvburov/project"}]) as api:
            self.assertEqual(sync.inventory(), {"romanburov05/project": own})
        api.assert_called_once_with("users/romanburov05/repos?type=owner&per_page=100", pages=True)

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

    def test_other_github_origin_never_switches_to_my_upstream(self):
        sync.configure_owner("mine")
        with mock.patch.object(sync, "remote_urls", return_value=["git@github.com:other/fork.git"]) as urls:
            remote, identity, _ = sync.select_remote(Path("fork"), ["upstream", "origin"])
            self.assertEqual((remote, identity), ("", ""))
            urls.assert_called_once_with(Path("fork"), "origin")

    def test_menu_combines_local_and_saved_names_and_removes_only_saved_copy(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(sync, "ACCOUNTS_PATH", Path(tmp) / "_accounts.json"), \
                mock.patch.object(sync, "local_owners", return_value=({"local"}, [])), \
                contextlib.redirect_stdout(io.StringIO()):
            with mock.patch.object(sync, "menu", side_effect=["+", "save"]), \
                    mock.patch.object(sync, "prompt", return_value="Local"):
                self.assertEqual(sync.choose_owner(Path(tmp), None), "local")
            self.assertEqual(sync.saved_owners(), {"local"})
            with mock.patch.object(sync, "menu", side_effect=["-", "local"]) as menu, \
                    mock.patch.object(sync, "pick", return_value="local"), \
                    mock.patch.object(sync, "confirm", return_value=True):
                self.assertEqual(sync.choose_owner(Path(tmp), None), "local")
            first = menu.call_args_list[0].args[1]
            self.assertEqual([key for key, _ in first].count("local"), 1)
            self.assertEqual(sync.saved_owners(), set())
            self.assertIn("local", dict(menu.call_args_list[-1].args[1]))

    def test_once_does_not_create_saved_list(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(sync, "ACCOUNTS_PATH", Path(tmp) / "_accounts.json"), \
                mock.patch.object(sync, "local_owners", return_value=(set(), [])), \
                mock.patch.object(sync, "menu", side_effect=["+", "once"]), \
                mock.patch.object(sync, "prompt", return_value="New-Owner"), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(sync.choose_owner(Path(tmp), None), "new-owner")
            self.assertFalse(sync.ACCOUNTS_PATH.exists())

    @staticmethod
    def ssh_responses(login):
        options = "user git\nhostname github.com\nport 22\n"
        reply = f"Hi {login}! You've successfully authenticated, but GitHub does not provide shell access."
        return [subprocess.CompletedProcess([], 0, options, ""), subprocess.CompletedProcess([], 1, "", reply)]

    def test_explicit_key_isolated_and_used_for_git_even_if_original_url_is_https(self):
        sync.configure_owner("mine")
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.object(sync, "ssh_executable", return_value="ssh"), \
                mock.patch.object(sync, "command", side_effect=self.ssh_responses("Mine")) as command:
            key = Path(folder).resolve() / "example key"
            key.touch()
            connection = sync.connect_ssh("mine", {"key": str(key)})
            self.assertIn("IdentitiesOnly=yes", connection.argv)
            self.assertIn("StrictHostKeyChecking=yes", connection.argv)
            self.assertIn("BatchMode=yes", connection.argv)
            self.assertIn(key.as_posix(), connection.argv)
            self.assertIn("-F", connection.argv)
            self.assertEqual(command.call_args.args[0], [*connection.argv, "-T", "--", "git@github.com"])
            sync.SSH_ACTIVE = connection
            self.assertEqual(sync.github_url(sync.github_id("https://github.com/mine/project.git")),
                             "git@github.com:mine/project.git")
            with self.assertRaises(sync.SyncError):
                sync.github_url("other/project")
            with self.assertRaises(sync.SyncError):
                sync.connect_ssh("mine", {"key": str(key) + ".pub"})
        with mock.patch.dict(sync.os.environ, {"GH_TOKEN": "unused", "GITHUB_TOKEN": "unused",
                                               "GITHUB_SYNC_TOKEN": "unused", "GIT_SSH_COMMAND": "wrong"}), \
                mock.patch.object(sync.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as run:
            sync.command(["git", "ls-remote", "git@github.com:mine/project.git"])
            env = run.call_args.kwargs["env"]
            self.assertEqual(env["GIT_ALLOW_PROTOCOL"], "ssh")
            self.assertEqual(sync.shlex.split(env["GIT_SSH_COMMAND"]), list(connection.argv))
            self.assertFalse({"GITHUB_TOKEN", "GITHUB_SYNC_TOKEN", "GH_TOKEN"} & env.keys())

    def test_wrong_login_does_not_save_or_fall_back_to_another_account(self):
        sync.configure_owner("mine")
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(sync, "ACCOUNTS_PATH", Path(tmp) / "_accounts.json"), \
                mock.patch.object(sync, "ssh_executable", return_value="ssh"), \
                mock.patch.object(sync, "menu", side_effect=["host", ""]), \
                mock.patch.object(sync, "prompt", return_value="github-mine"), \
                mock.patch.object(sync, "command", side_effect=self.ssh_responses("other")), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertFalse(sync.configure_ssh("mine"))
            self.assertIn("принадлежит other", output.getvalue())
            self.assertFalse(sync.ACCOUNTS_PATH.exists())
            self.assertIsNone(sync.SSH_ACTIVE)

    def test_unexpected_host_and_unsuccessful_auth_are_rejected(self):
        options, reply = self.ssh_responses("mine")
        with mock.patch.object(sync, "ssh_executable", return_value="ssh"), \
                mock.patch.object(sync, "command", return_value=subprocess.CompletedProcess(
                    [], 0, "user git\nhostname example.org\nport 22\n", "")) as call:
            with self.assertRaises(sync.SyncError):
                sync.connect_ssh("mine", {"host": "wrong"})
            self.assertEqual(call.call_count, 1)
        reply.returncode = 255
        with mock.patch.object(sync, "ssh_executable", return_value="ssh"), \
                mock.patch.object(sync, "command", side_effect=[options, reply]):
            with self.assertRaises(sync.SyncError):
                sync.connect_ssh("mine", {"host": "github.com"})

    def test_manual_ssh_setup_preserves_other_profile_and_existing_owner_list(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(sync, "ACCOUNTS_PATH", Path(tmp) / "_accounts.json"), \
                mock.patch.object(sync, "local_owners", return_value=(set(), [])), \
                mock.patch.object(sync, "menu", side_effect=["+", "ssh", "host", ":", "key"]), \
                mock.patch.object(sync, "pick", return_value="other"), \
                mock.patch.object(sync, "prompt", side_effect=["Mine", "github-mine", "~/.ssh/example"]), \
                mock.patch.object(sync, "connect_ssh", side_effect=[
                    sync.SSHConnection("mine", "github-mine", ("ssh",)),
                    sync.SSHConnection("other", "github.com", ("ssh",))]), \
                contextlib.redirect_stdout(io.StringIO()):
            sync.write_config(sync.ACCOUNTS_PATH, {"owners": ["other"]})
            self.assertEqual(sync.choose_owner(Path(tmp), None), "mine")
            self.assertEqual(sync.choose_owner(Path(tmp), None), "other")
            self.assertEqual(sync.account_data(), ({"mine", "other"}, {
                "mine": {"host": "github-mine"}, "other": {"key": "~/.ssh/example"}}))

    def test_failed_ssh_recheck_clears_previous_connection_and_disables_network(self):
        sync.configure_owner("mine")
        sync.SSH_ACTIVE = sync.SSHConnection("mine", "github.com", ("ssh",))
        session = sync.Session(Path("."), None, sync.Settings(known={"mine/project"}), [], [])
        with mock.patch.object(sync, "account_data", return_value=({"mine"}, {"mine": {"host": "github.com"}})), \
                mock.patch.object(sync, "connect_ssh", side_effect=sync.SyncError("wrong account")), \
                mock.patch.object(sync, "discover", return_value=([], [], [])), \
                mock.patch.object(sync, "api", side_effect=AssertionError("unexpected API call")), \
                mock.patch.object(sync, "command", side_effect=AssertionError("unexpected Git command")), \
                contextlib.redirect_stdout(io.StringIO()):
            session.scan()
        self.assertFalse(session.authenticated)
        self.assertTrue(session.notices)
        self.assertFalse(session.missing)
        with self.assertRaises(sync.SyncError):
            sync.github_url("mine/project")

    def test_ssh_only_checks_saved_addresses_without_cloning_or_touching_archive(self):
        sync.configure_owner("mine")
        sync.SSH_ACTIVE = sync.SSHConnection("mine", "github.com", ("ssh",))
        settings = sync.Settings(known={"mine/project", "mine/archived", "mine/skip"}, excluded={"mine/skip"})
        self.assertEqual(sync._settings_decode(sync._settings_data(settings)), settings)
        with self.assertRaises(sync.SyncError):
            sync._settings_decode({"known": ["other/project"]})
        session = sync.Session(Path("."), None, settings, [], [], force_git=True)

        def discover(root, depth, archived):
            archived.add("archived")
            return [], [], []

        with mock.patch.object(sync, "start_ssh", return_value=""), \
                mock.patch.object(sync, "discover", side_effect=discover), \
                mock.patch.object(sync, "api", side_effect=AssertionError("unexpected API call")), \
                mock.patch.object(sync, "fetch_ssh_refs", return_value=({"main": "a" * 40}, {})) as refs, \
                mock.patch.object(sync, "command", side_effect=AssertionError("unexpected subprocess")), \
                contextlib.redirect_stdout(io.StringIO()):
            session.scan()
        self.assertEqual(session.missing, {"mine/project": {"main": "a" * 40}})
        refs.assert_called_once_with("mine/project")

    def test_push_verifies_login_and_rejects_missing_probe(self):
        sync.configure_owner("mine")
        sync.SSH_ACTIVE = sync.SSHConnection("mine", "github-mine", ("ssh",))
        url = "git@github-mine:mine/project.git"
        with mock.patch.object(sync, "verify_ssh_login") as verify, \
                mock.patch.object(sync, "git", side_effect=[url, ""]):
            with self.assertRaises(sync.SyncError):
                sync.ssh_url("mine/project", Path("repo"), push=True)
            verify.assert_called_once_with(sync.SSH_ACTIVE)

    def test_direct_catalog_is_public_without_login_and_filters_owner(self):
        sync.configure_owner("mine")
        first = io.BytesIO(b'[{"full_name":"mine/first"}]')
        first.headers = {"Link": '<https://api.github.com/users/mine/repos?page=2>; rel="next"'}
        second = io.BytesIO(b'[{"full_name":"other/ignore"},{"full_name":"mine/second"}]')
        second.headers = {}
        with mock.patch.dict(sync.os.environ, {"GH_TOKEN": "unused", "GITHUB_TOKEN": "unused", "GITHUB_SYNC_TOKEN": "unused"}), \
                mock.patch.object(sync, "command", side_effect=AssertionError("subprocess")), \
                mock.patch.object(sync, "build_opener") as factory:
            fetch = factory.return_value.open
            fetch.side_effect = [first, second]
            repos, reason = sync.open_catalog(force_git=False)
        self.assertEqual(sync.API_MODE, "public")
        self.assertEqual(reason, "")
        self.assertEqual(set(repos), {"mine/first", "mine/second"})
        self.assertEqual(fetch.call_count, 2)
        self.assertIn("&page=2", fetch.call_args.args[0].full_url)
        for call in fetch.call_args_list:
            request = call.args[0]
            self.assertTrue(request.full_url.startswith("https://api.github.com/users/mine/repos?"))
            self.assertFalse(request.has_header("Authorization"))

    def test_cross_host_redirect_is_rejected(self):
        request = sync.Request("https://api.github.com/user")
        with self.assertRaises(sync.SyncError):
            sync.GitHubRedirect().redirect_request(request, None, 302, "", {}, "https://example.org/user")

    def test_git_only_scans_known_projects_and_does_not_claim_an_empty_catalog(self):
        sync.configure_owner("mine")
        with tempfile.TemporaryDirectory() as tmp, contextlib.ExitStack() as stack:
            root = Path(tmp).resolve()
            path = root / "different-local-name"
            output = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            def replace(name, **kwargs):
                return stack.enter_context(mock.patch.object(sync, name, **kwargs))

            sync.SSH_ACTIVE = sync.SSHConnection("mine", "github.com", ("ssh",))
            replace("start_ssh", return_value="")
            replace("discover", return_value=([path], [], []))
            replace("inventory", side_effect=AssertionError("gh inventory"))
            replace("api", side_effect=AssertionError("gh api"))
            replace("command", side_effect=AssertionError("unexpected subprocess"))
            replace("remote_urls", return_value=["git@github.com:mine/project.git"])
            replace("partial_clone", return_value=False)
            replace("current_branch", return_value="main")
            replace("blockers", return_value=[])
            replace("status_files", return_value=["?? local.txt"])
            replace("special_tree", return_value=[])
            replace("refs", side_effect=lambda p, prefix: {"main": "a" * 40} if prefix.endswith("/heads") else {})

            def fake_git(folder, *args):
                if args == ("remote",):
                    return "origin"
                if args[:2] == ("ls-remote", "--get-url"):
                    return args[-1]
                if args[0] == "stash" or "fetch" in args:
                    return ""
                if args[0] == "for-each-ref":
                    return "main\0" + "a" * 40 + "\0origin\0refs/heads/main"
                self.fail(args)

            replace("git", side_effect=fake_git)
            session = sync.Session(root, None, sync.Settings(), [], [], force_git=True)
            session.scan()
            row, = session.rows
            self.assertTrue(row.fetched)
            self.assertEqual(sync.active_branch(row).state, "equal")
            self.assertEqual(row.dirty, ["?? local.txt"])
            self.assertIn("mine/project", session.catalog)
            self.assertEqual(session.maintenance_candidates(), [])
            sync.show_report(session.rows, session.catalog, [], [], {}, git_only=True)
            self.assertIn("Проверены только известные адреса", output.getvalue())
            self.assertNotIn("ИЗВЕСТНЫЕ РЕПОЗИТОРИИ БЕЗ ПРИВЯЗАННОЙ КОПИИ", output.getvalue())

    def test_shallow_git_refs_have_unknown_counts_without_api(self):
        row = sync.Repo("project", git_only=True, comparison="git-refs", blockers=[sync.SHALLOW])
        branch = sync.Branch("main", local="1" * 40, remote="2" * 40)
        with mock.patch.object(sync, "api", side_effect=AssertionError("gh api")):
            sync.compare_branch(row, branch)
        self.assertEqual(branch.state, "different")
        self.assertIsNone(branch.behind)

    def test_git_only_push_rejects_generic_yes(self):
        sync.configure_owner("mine")
        row = sync.Repo("project", identity="mine/project", remote_identity="mine/project",
                        remote="origin", fetched=True, git_only=True, comparison="git")
        branch = sync.Branch("main", remote_name="main", local="a" * 40, remote="b" * 40)
        with mock.patch.object(sync, "remote_urls", return_value=["git@github.com:mine/project.git"]), \
                mock.patch.object(sync, "config", return_value=""), \
                mock.patch.object(sync, "remote_sha", return_value=branch.remote), \
                mock.patch.object(sync, "preview"), mock.patch.object(sync, "prompt", return_value="да"), \
                mock.patch.object(sync, "command", side_effect=AssertionError("unexpected push")), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(sync.push_branch(row, branch, branch.local, {}))


@unittest.skipUnless(shutil.which("git"), "Нужен Git для локальной проверки адресов")
class PushAddressTests(unittest.TestCase):
    identity = "mine/project"
    url = "git@github.com:mine/project.git"

    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        home = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        stack.enter_context(mock.patch.dict(sync.os.environ, {
            "HOME": str(home), "USERPROFILE": str(home), "XDG_CONFIG_HOME": str(home / "config"),
        }))
        stack.enter_context(mock.patch.object(sync, "OWNER", "mine"))
        stack.enter_context(mock.patch.object(sync, "SSH_ACTIVE",
                                              sync.SSHConnection("mine", "github.com", ("no-ssh-in-tests",))))
        self.verify = stack.enter_context(mock.patch.object(sync, "verify_ssh_login"))
        self.repo = home / "repo"
        self.repo.mkdir()
        sync.git(self.repo, "init", "--quiet")
        sync.git(self.repo, "remote", "add", "origin", "https://github.com/mine/project.git")

    def check_address(self):
        config = self.repo / ".git" / "config"
        before = config.read_bytes()
        try:
            return sync.ssh_url(self.identity, self.repo, push=True)
        finally:
            self.assertEqual(config.read_bytes(), before)
            self.verify.assert_called_once_with(sync.SSH_ACTIVE)

    def test_accepts_explicit_ssh_without_adding_a_remote(self):
        sync.git(self.repo, "config", "url.git@github.com:other/.pushInsteadOf", "git@github.com:elsewhere/")
        self.assertEqual(self.check_address(), self.url)
        self.assertEqual(sync.git(self.repo, "remote"), "origin")

    def test_rejects_push_only_rewrite_even_with_https_origin(self):
        sync.git(self.repo, "config", "url.git@github.com:other/.pushInsteadOf", "git@github.com:mine/")
        self.assertEqual(sync.git(self.repo, "ls-remote", "--get-url", self.url), self.url)
        with self.assertRaisesRegex(sync.SyncError, "pushInsteadOf"):
            self.check_address()

    def test_rejects_fetch_rewrite(self):
        sync.git(self.repo, "config", "url.git@github.com:other/.insteadOf", "git@github.com:mine/")
        with self.assertRaisesRegex(sync.SyncError, "insteadOf"):
            self.check_address()

    def test_rejects_remote_named_like_the_literal_url(self):
        sync.git(self.repo, "config", f"remote.{self.url}.url", self.url)
        sync.git(self.repo, "config", f"remote.{self.url}.pushurl", "git@github.com:other/project.git")
        with self.assertRaisesRegex(sync.SyncError, "remote"):
            self.check_address()


class ArchiveScopeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "archive" / "projects"
        self.root.mkdir(parents=True)
        scope = mock.patch.object(sync, "PROJECTS_ROOT", self.root)
        scope.start()
        self.addCleanup(scope.stop)

    def test_only_root_archive_supplies_excluded_names(self):
        hidden = self.root / "ArChIvE" / "hidden"
        visible = self.root / "group" / "archive" / "visible"
        for repo in (hidden, visible):
            (repo / ".git").mkdir(parents=True)
        linked = self.root / "linked"
        linked.mkdir()
        (linked / ".git").write_text("gitdir: ../ArChIvE/hidden/.git/worktrees/linked\n")
        names = set()
        paths, notices, plain = sync.discover(self.root, archived_names=names)
        self.assertEqual((paths, notices, plain), ([visible], [], []))
        self.assertEqual(names, {"hidden"})
        self.assertTrue(sync.in_archive(hidden))
        self.assertFalse(sync.in_archive(visible))
        self.assertFalse(sync.in_archive(self.base / "other" / "archive" / "repo"))

    def test_conversion_backup_includes_empty_and_ignored_archive_contents(self):
        project = self.root / "project"
        (project / ".git" / "objects").mkdir(parents=True)
        empty = Path("artifacts/bin/Client.Tests.Network/release/EmptyFiles/archive")
        (project / empty).mkdir(parents=True)
        (project / "archive").mkdir()
        (project / ".gitignore").write_text("/archive/\n")
        local = Path("archive/local.bin")
        (project / local).write_bytes(b"uncommitted\x00")
        dest = self.base / "backups" / "run" / project.name
        before = sync.project_snapshot(project)
        with contextlib.redirect_stdout(io.StringIO()):
            sync.backup_for_conversion(project, dest, before)
        self.assertTrue((dest / empty).is_dir())
        self.assertEqual((dest / local).read_bytes(), b"uncommitted\x00")
        self.assertEqual(sync.project_snapshot(dest), before)
        expected = sync.project_snapshot(project, include_objects=False)
        (project / local).write_bytes(b"changed")
        self.assertNotEqual(sync.project_snapshot(project, include_objects=False), expected)
        self.assertEqual(sync.project_snapshot(dest), before)

    def test_snapshot_refuses_the_protected_tree(self):
        hidden = self.root / "archive" / "hidden"
        hidden.mkdir(parents=True)
        for path in (self.root, hidden):
            with self.subTest(path=path), self.assertRaises(sync.SyncError):
                sync.project_snapshot(path)

    def test_alias_to_projects_root_cannot_bypass_archive_checks(self):
        hidden = self.root / "archive" / "hidden"
        (hidden / ".git").mkdir(parents=True)
        linked = self.root / "linked"
        linked.mkdir()
        (linked / ".git").write_text("gitdir: ../archive/hidden/.git/worktrees/linked\n")
        alias = self.base / "alias"
        try:
            alias.symlink_to(self.root, target_is_directory=True)
        except OSError as exc:
            self.skipTest(str(exc))
        with self.assertRaises(sync.SyncError):
            sync.project_snapshot(alias)
        self.assertEqual(sync.discover(alias), ([], [], []))

    def test_project_links_to_root_archive_are_copied_without_following_them(self):
        hidden = self.root / "archive" / "hidden"
        hidden.mkdir(parents=True)
        project = self.root / "project"
        project.mkdir()
        link = project / "archive"
        try:
            link.symlink_to(hidden, target_is_directory=True)
        except OSError as exc:
            self.skipTest(str(exc))
        snapshot = sync.project_snapshot(project)
        self.assertEqual(set(snapshot), {Path("archive")})
        dest = self.base / "backups" / "run" / project.name
        with contextlib.redirect_stdout(io.StringIO()):
            sync.backup_for_conversion(project, dest, snapshot)
        self.assertTrue((dest / "archive").is_symlink())
        self.assertEqual((dest / "archive").readlink(), hidden)
        with self.assertRaises(sync.SyncError):
            sync.project_snapshot(link)

    def test_init_still_checks_for_git_repositories_inside_nested_archive(self):
        project = self.root / "new"
        nested = project / "archive" / "other"
        nested.mkdir(parents=True)
        with mock.patch.object(sync, "confirm", return_value=False) as confirm:
            self.assertFalse(sync.init_project(project))
            confirm.assert_called_once()
            (nested / ".git").mkdir()
            with self.assertRaisesRegex(sync.SyncError, "вложенный Git-проект"):
                sync.init_project(project)

    def test_custom_root_allows_json_in_project_archive(self):
        root = self.base / "custom"
        dest = root / "project" / "archive" / "report.json"
        dest.parent.mkdir(parents=True)
        argv = ["github_sync.py", "check", "--root", str(root), "--json", str(dest)]
        with mock.patch.object(sys, "argv", argv), mock.patch.object(sync.shutil, "which", return_value="git"), \
                mock.patch.object(sync, "command", return_value=mock.Mock(stdout="git version 2.47.1")), \
                mock.patch.object(sync, "detect_owner", side_effect=EOFError) as detect:
            self.assertEqual(sync.main(), 0)
        detect.assert_called_once_with(root, None)
        self.assertFalse(sync.in_archive(dest))
        self.assertTrue(sync.in_archive(root / "archive" / "other"))

    def test_custom_root_controls_json_exclusion_before_owner_detection(self):
        root = self.base / "custom"
        root.mkdir()
        argv = ["github_sync.py", "check", "--root", str(root), "--json", str(root / "Archive" / "report.json")]
        with mock.patch.object(sys, "argv", argv), mock.patch.object(sync, "command") as command, \
                contextlib.redirect_stderr(io.StringIO()) as errors, self.assertRaises(SystemExit) as stopped:
            sync.main()
        self.assertEqual(stopped.exception.code, 2)
        self.assertIn("--json", errors.getvalue())
        self.assertIn("archive", errors.getvalue())
        command.assert_not_called()


class LearningModeTests(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.base = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.profile = self.base / "config"
        stack.enter_context(mock.patch.object(sync, "CONFIG_DIR", self.profile))
        stack.enter_context(mock.patch.object(sync, "DISPLAY_MODE", 3))
        stack.enter_context(mock.patch.object(sync, "NO_COLOR", True))
        stack.enter_context(mock.patch.object(sync, "OWNER", "mine"))
        stack.enter_context(mock.patch.object(sync, "SSH_ACTIVE", None))
        self.output = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.session = sync.Session(self.base, None, sync.Settings(), [], [], catalog={})

    def output_since_last_call(self):
        value = self.output.getvalue()
        self.output.seek(0)
        self.output.truncate()
        return value

    def test_settings_menu_persists_across_accounts_no_git_or_rescan(self):
        self.assertEqual(sync.read_display_mode(), 3)
        self.assertFalse(self.profile.exists())
        with mock.patch.object(sync, "prompt", side_effect=["13", "1", "4", "0"]), \
                mock.patch.object(sync, "command", side_effect=AssertionError("unexpected Git command")), \
                mock.patch.object(self.session, "scan", side_effect=AssertionError("unexpected scan")), \
                mock.patch.object(self.session, "refresh_working_files", side_effect=AssertionError("unexpected refresh")):
            self.session.run(report_shown=True)
        self.assertEqual(sync.DISPLAY_MODE, 4)
        with mock.patch.object(sync, "OWNER", "another"):
            self.assertEqual(sync.read_display_mode(), 4)
        self.assertEqual([p.name for p in self.profile.iterdir()], ["_display.json"])
        with mock.patch.object(sync, "prompt", side_effect=["1", ""]):
            self.session.preferences()
        self.assertEqual(sync.read_display_mode(), 4)
        for mode in (1, 2, 3):
            with mock.patch.object(sync, "prompt", side_effect=["1", str(mode)]):
                self.session.preferences()
            self.assertEqual(sync.DISPLAY_MODE, mode)
            self.assertEqual(sync.read_display_mode(), mode)

    def test_saved_mode_applies_before_first_command_on_next_launch(self):
        sync.write_config(self.profile / "_display.json", {"mode": 4})
        argv = ["github_sync.py", "check", "--root", str(self.base), "--no-color"]
        with mock.patch.object(sys, "argv", argv), mock.patch.object(sync, "PROJECTS_ROOT", self.base), \
                mock.patch.object(sync, "TIMEOUT", 120), mock.patch.object(sync, "detect_owner", side_effect=EOFError), \
                mock.patch.object(sync.shutil, "which", return_value="git"), \
                mock.patch.object(sync.subprocess, "run", return_value=subprocess.CompletedProcess(
                    [], 0, "git version 2.47.1", "")) as run:
            self.assertEqual(sync.main(), 0)
            self.assertEqual(sync.DISPLAY_MODE, 4)
            self.assertIn("$ git --version", self.output.getvalue())
            self.assertEqual(run.call_count, 1)

    def test_main_menu_hint_does_not_change_number_or_remove_count_on_small_screen(self):
        from os import terminal_size
        with mock.patch.object(sync.shutil, "get_terminal_size", return_value=terminal_size((48, 24))), \
                mock.patch.object(sync, "prompt", return_value="1"):
            self.assertEqual(self.session.main_menu([]), "batch")
        out = self.output.getvalue()
        self.assertIn("(git merge --ff-only)", out)
        self.assertIn("(git status)", out)
        self.assertIn("(0)", out)
        self.assertIn("↑↓ выбрать пункт", out)

    def test_learning_labels_for_common_actions(self):
        for args, label in [
            (["git", "-c", "x=y", "clone", "--", "url", "dir"], "git clone"),
            (["git", "--literal-pathspecs", "add", "--all"], "git add"),
            (["git", "commit", "-m", "text"], "git commit"),
            (["git", "-c", "x=y", "push", "--no-follow-tags"], "git push"),
            (["git", "merge", "--ff-only", "sha"], "git merge --ff-only"),
            (["git", "fetch", "--no-filter"], "git fetch --no-filter"),
            (["git", "worktree", "add", "--detach"], "git worktree add"),
            (["git", "update-ref", "refs/tags/v1", "sha"], "git update-ref"),
            (["ssh", "-T", "--", "git@github.com"], "ssh -T"),
        ]:
            with self.subTest(args=args):
                self.assertEqual(sync.short_command(args, False)[0], label)

    def test_invalid_mode_and_write_error_do_not_change_session(self):
        for value in (True, 0, 5, "4", None):
            with mock.patch.object(sync, "read_config", return_value={"mode": value}), self.assertRaises(sync.SyncError):
                sync.read_display_mode()
        with mock.patch.object(sync, "prompt", return_value="4"), \
                mock.patch.object(sync, "write_config", side_effect=sync.SyncError("cannot write")), \
                self.assertRaises(sync.SyncError):
            sync.choose_display_mode()
        self.assertEqual(sync.DISPLAY_MODE, 3)

    def test_same_operation_in_four_modes_preserves_selection_and_argv(self):
        path = self.base / "project with spaces"
        choices = [("diff", "Различия"), ("send", "Отправить")]
        expected = ["git", "-C", str(path), "-c", "submodule.recurse=false", "diff", "--cached", "--stat"]
        for mode in (1, 2, 3, 4):
            sync.DISPLAY_MODE = mode
            with self.subTest(mode=mode), mock.patch.object(sync, "prompt", return_value="1") as prompt, \
                    mock.patch.object(sync.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "OK", "")) as run:
                self.assertEqual(sync.menu("Тест", choices, hints=sync.FILE_HINTS), "diff")
                self.assertEqual(prompt.call_args.args[1], ["Различия", "Отправить"])
                self.assertEqual(sync.git(path, "diff", "--cached", "--stat"), "OK")
                self.assertEqual(run.call_count, 1)
                self.assertEqual(run.call_args.args[0], expected)
                out = self.output_since_last_call()
                self.assertEqual("(git diff)" in out, mode >= 2)
                self.assertEqual("(git commit → git push)" in out, mode >= 2)
                self.assertEqual("✓ git diff --cached --stat" in out, mode == 3)
                self.assertEqual("$ git -C" in out, mode == 4)
                self.assertEqual("submodule.recurse=false" in out, mode == 4)
                self.assertNotIn("\033", out)

    def test_actual_diff_sequence_does_not_invent_staged_changes(self):
        row = sync.Repo(str(self.base), dirty=[" M doc"])
        with mock.patch.object(sync.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "diff body", "")):
            sync.Session.file_diff(row, "diff")
            out = self.output_since_last_call()
            self.assertNotIn("--cached", out)
            self.assertIn("git diff —", out)
            row.dirty = ["MM doc"]
            sync.Session.file_diff(row, "diff")
            out = self.output_since_last_call()
            self.assertLess(out.index("git diff --cached"), out.index("git diff —"))

    def test_automatic_checks_group_only_in_short_mode(self):
        with mock.patch.object(sync.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "", "")) as run:
            for mode in (3, 4):
                sync.DISPLAY_MODE = mode
                with sync.lesson_summary("Сканирование"):
                    for _ in range(3):
                        sync.command(["status"], self.base)
                        sync.command(["-c", "key=value", "fetch", "--no-tags"], self.base)
                out = self.output_since_last_call()
                if mode == 3:
                    self.assertLess(out.index("git status ×3"), out.index("git fetch ×3"))
                else:
                    self.assertEqual(out.count("$ git -C"), 6)
                    self.assertEqual(out.count("fetch --no-tags"), 3)
            self.assertEqual(run.call_count, 12)

    def test_full_mode_does_not_expose_secrets_or_command_output(self):
        sync.DISPLAY_MODE = 4
        with mock.patch.object(sync.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "hidden-output", "")):
            sync.command(["git", "-c", "http.extraHeader=Authorization: Bearer secret-header", "fetch",
                          "https://user:secret-url@github.com/proj?token=secret-param"])
            sync.command(["ssh", "-i", "private-key-path", "-T", "git@github.com"])
            sync.command(["commit", "-m", "private-comment"], self.base, index_file=self.base / "index",
                         input_text="hidden-input")
            sync.command(["git", "fetch", "ghp_abcdef123456", "github_pat_abcdef123456", "\033[31m"])
        out = self.output.getvalue()
        for private in ("secret-header", "secret-url", "secret-param", "private-key-path", "private-comment",
                        "hidden-input", "hidden-output", "abcdef123456", "\033"):
            self.assertNotIn(private, out)
        self.assertIn("временный индекс", out)
        self.assertIn("stdin", out)

    def test_full_mode_reports_expected_nonzero_and_failure_without_false_success(self):
        sync.DISPLAY_MODE = 4
        with mock.patch.object(sync.subprocess, "run", return_value=subprocess.CompletedProcess([], 1, "", "")):
            self.assertEqual(sync.command(["ssh", "-T", "git@github.com"], ok=(0, 1)).returncode, 1)
        self.assertNotIn("Ошибка", self.output_since_last_call())
        with mock.patch.object(sync.subprocess, "run", return_value=subprocess.CompletedProcess([], 128, "", "failed")), \
                self.assertRaises(sync.SyncError):
            sync.git(self.base, "push")
        out = self.output_since_last_call()
        self.assertIn("Ошибка", out)
        self.assertIn("128", out)
        self.assertNotIn("✓", out)
        with mock.patch.object(sync.subprocess, "run", side_effect=subprocess.TimeoutExpired("git", 1)), \
                self.assertRaises(sync.SyncError):
            sync.git(self.base, "fetch")
        self.assertIn("Ошибка", self.output_since_last_call())

    def test_disabled_mode_has_no_hints_and_preserves_project_counts(self):
        sync.DISPLAY_MODE = 1
        with mock.patch.object(sync, "prompt", return_value="13"):
            self.assertEqual(self.session.main_menu([]), "settings")
        out = self.output.getvalue()
        self.assertNotIn("(git ", out)
        self.assertIn("(0)", out)
        self.assertIn("↑↓ выбрать пункт", out)


class DeletionGuardTests(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.row = sync.Repo("project", identity="mine/sample", remote="origin", current="main")
        self.meta = {"default_branch": "main", "id": 1}
        self.branch = sync.Branch("topic", local="a" * 40, remote_name="topic", remote="a" * 40)
        stack.enter_context(mock.patch.object(sync, "assert_ready"))
        stack.enter_context(mock.patch.object(sync, "check_destination"))
        self.verify = stack.enter_context(mock.patch.object(sync, "verify_repository", return_value=self.meta))
        self.git = stack.enter_context(mock.patch.object(sync, "git", return_value=""))
        self.prompt = stack.enter_context(mock.patch.object(sync, "prompt", return_value=""))
        self.out = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))

    def test_primary_branch_is_rejected_by_backend_on_both_sides(self):
        for default in ("main", "master", "production"):
            self.meta["default_branch"] = default
            branch = sync.Branch(default, local="a" * 40, remote_name=default, remote="a" * 40)
            for remote in (False, True):
                with self.subTest(default=default, remote=remote), self.assertRaisesRegex(sync.SyncError, "Основную"):
                    sync.delete_branch(self.row, branch, self.meta, remote)
        self.prompt.assert_not_called()
        self.assertFalse(any("update-ref" in call.args or "push" in call.args for call in self.git.call_args_list))

    def test_unknown_or_changed_default_branch_blocks_deletion(self):
        for original, fresh in (({}, {}), (self.meta, {"default_branch": "production"})):
            self.verify.return_value = fresh
            with self.subTest(original=original), self.assertRaises(sync.SyncError):
                sync.delete_branch(self.row, self.branch, original, False)
        self.prompt.assert_not_called()

    def test_current_or_occupied_or_unmerged_branch_is_rejected(self):
        with mock.patch.object(sync, "ensure_direct_ref"), \
                mock.patch.object(sync, "current_branch", return_value="topic"), \
                mock.patch.object(sync, "worktrees", return_value={}):
            with self.assertRaisesRegex(sync.SyncError, "Текущая"):
                sync.delete_branch(self.row, self.branch, self.meta, False)
        with mock.patch.object(sync, "ensure_direct_ref"), \
                mock.patch.object(sync, "current_branch", return_value="main"), \
                mock.patch.object(sync, "worktrees", return_value={"refs/heads/topic": "another"}):
            with self.assertRaisesRegex(sync.SyncError, "занятая"):
                sync.delete_branch(self.row, self.branch, self.meta, False)
        with mock.patch.object(sync, "ensure_direct_ref"), \
                mock.patch.object(sync, "current_branch", return_value="main"), \
                mock.patch.object(sync, "worktrees", return_value={}), \
                mock.patch.object(sync, "_local_sha", side_effect=[self.branch.local, "b" * 40]), \
                mock.patch.object(sync, "_merged_into", return_value=False):
            with self.assertRaisesRegex(sync.SyncError, "Не доказано"):
                sync.delete_branch(self.row, self.branch, self.meta, False)
        self.prompt.assert_not_called()

    def test_remote_tag_deletion_is_atomic_and_leased_only_for_selected_tag_refs(self):
        selected = {"v1": "a" * 40, "v2": "b" * 40}
        state = {name: (oid, oid) for name, oid in selected.items()}
        self.prompt.return_value = "УДАЛИТЬ ТЕГИ НА GITHUB mine/sample"
        with mock.patch.object(sync, "_delete_tags_state", return_value=state), \
                mock.patch.object(sync, "command", return_value=subprocess.CompletedProcess([], 0, "", "")) as command, \
                mock.patch.object(sync, "ssh_url", return_value="git@github.com:mine/sample.git"), \
                mock.patch.object(sync, "fetch_ssh_refs", return_value=({}, {})):
            self.assertTrue(sync.delete_tags(self.row, selected, self.meta, True))
        args = self.git.call_args.args
        self.assertIn("--atomic", args)
        for name, oid in selected.items():
            self.assertIn(f"--force-with-lease=refs/tags/{name}:{oid}", args)
            self.assertIn(f":refs/tags/{name}", args)
        self.assertFalse(any("refs/heads/" in arg for arg in args if isinstance(arg, str)))
        self.assertNotIn("delete refs/tags/", command.call_args.kwargs["input_text"])

    def test_cancelling_tag_deletion_writes_nothing(self):
        with mock.patch.object(sync, "_delete_tags_state", return_value={"v1": ("a" * 40, "")}), \
                mock.patch.object(sync, "command", side_effect=AssertionError("unexpected write")):
            self.assertFalse(sync.delete_tags(self.row, {"v1": "a" * 40}, self.meta, False))
        self.git.assert_not_called()


class BackupPathTests(unittest.TestCase):
    def test_backup_with_long_nested_paths_is_copied_and_verified(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        base = Path(directory.name).resolve()

        def cleanup():
            self.assertEqual(base.resolve().parent, Path(tempfile.gettempdir()).resolve())
            shutil.rmtree(sync.filesystem_path(base))

        self.addCleanup(cleanup)
        source = base / "source"
        relative = Path("refs/codex/turn-diffs/checkpoints") / ("a" * 32) / ("b" * 32) / ("c" * 36)
        target = source / relative
        Path(sync.filesystem_path(target.parent)).mkdir(parents=True)
        with open(sync.filesystem_path(target), "wb") as output:
            output.write(b"preserved reference\n")
        destination = base / ("verified-backup-" + "d" * 80) / "git-data"
        self.assertGreater(len(str(destination / relative)), 260)
        snapshot = sync.project_snapshot(source)
        with contextlib.redirect_stdout(io.StringIO()):
            sync.backup_for_conversion(source, destination, snapshot)
        self.assertEqual(sync.project_snapshot(destination), snapshot)
        with open(sync.filesystem_path(destination / relative), "rb") as restored:
            self.assertEqual(restored.read(), b"preserved reference\n")
        self.assertFalse((destination.parent / ".incomplete").exists())


class WorktreePathTests(unittest.TestCase):
    def test_registered_worktree_accepts_git_path_separators(self):
        with tempfile.TemporaryDirectory() as folder:
            expected = Path(folder).resolve() / "working copy"
            for value in (str(expected), expected.as_posix()):
                with self.subTest(value=value):
                    self.assertTrue(sync.worktree_registered_at({"refs/heads/topic": value}, "topic", expected))

    def test_registered_worktree_rejects_other_missing_and_relative_locations(self):
        with tempfile.TemporaryDirectory() as folder:
            expected = Path(folder).resolve() / "working copy"
            for value in (str(expected.parent / "other"), "", "working copy"):
                with self.subTest(value=value):
                    self.assertFalse(sync.worktree_registered_at({"refs/heads/topic": value}, "topic", expected))
            self.assertFalse(sync.worktree_registered_at({}, "topic", expected))
            self.assertFalse(sync.worktree_registered_at({}, None, expected))


class CommandInputTests(unittest.TestCase):
    def setUp(self):
        mode = mock.patch.object(sync, "DISPLAY_MODE", 1)
        mode.start()
        self.addCleanup(mode.stop)

    def test_stdin_preserves_utf8_lf_crlf_and_nul_bytes(self):
        payload = "первая\nвторая\r\nтретья\rконец\0\n"
        child = "import sys; print(sys.stdin.buffer.read().hex(), end='')"
        result = sync.command([sys.executable, "-c", child], input_text=payload)
        self.assertEqual(result.stdout, payload.encode("utf-8").hex())
        self.assertEqual(result.stderr, "")

    def test_output_remains_normalized_utf8_text_with_or_without_input(self):
        child = ("import sys; sys.stdin.buffer.read(); "
                 "sys.stdout.buffer.write('ответ\\r\\n'.encode('utf-8') + b'\\xff\\r'); "
                 "sys.stderr.buffer.write('ошибка\\r\\n'.encode('utf-8') + b'\\xff\\r')")
        for payload in (None, "", "данные\n"):
            with self.subTest(payload=payload):
                result = sync.command([sys.executable, "-c", child], input_text=payload)
                self.assertEqual(result.stdout, "ответ\n\ufffd\n")
                self.assertEqual(result.stderr, "ошибка\n\ufffd\n")

    def test_command_failure_with_input_keeps_readable_error(self):
        child = ("import sys; sys.stdin.buffer.read(); "
                 "sys.stderr.buffer.write('ошибка передачи\\r\\n'.encode('utf-8')); sys.exit(3)")
        with self.assertRaisesRegex(sync.SyncError, "ошибка передачи"):
            sync.command([sys.executable, "-c", child], input_text="данные\n")

    @unittest.skipUnless(shutil.which("git"), "Git is required for local integration checks")
    def test_update_ref_stdin_creates_three_local_tags(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder).resolve()
            sync.git(repo, "init", "--bare", "--quiet")
            oid = sync.command(["hash-object", "-w", "--stdin"], repo,
                               input_text="release\n").stdout.strip()
            tags = ["v3.0.0", "v3.0.1", "v3.0.2"]
            commands = "".join(f"create refs/tags/{tag} {oid}\n" for tag in tags)
            sync.command(["update-ref", "--no-deref", "--stdin"], repo, input_text=commands)
            self.assertEqual(sync.refs(repo, "refs/tags"), {tag: oid for tag in tags})


class FileMenuTests(unittest.TestCase):
    """Use local Git repositories. No GitHub or SSH connection is made."""

    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.home = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.root = self.home / "projects"
        self.path = self.root / "sample"
        self.path.mkdir(parents=True)
        self.identity = "mine/sample"
        stack.enter_context(mock.patch.object(sync, "OWNER", "mine"))
        stack.enter_context(mock.patch.object(sync, "PROJECTS_ROOT", self.root))
        stack.enter_context(mock.patch.object(Path, "home", return_value=self.home))
        stack.enter_context(mock.patch.object(sync, "SSH_ACTIVE", sync.SSHConnection("mine", "github.com", ("false",))))
        self.login = stack.enter_context(mock.patch.object(sync, "verify_ssh_login"))
        self.out = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.session = sync.Session(self.root, None, sync.Settings(), [], [], catalog={self.identity: {"git_only": True}})
        self.git("init", "-q", "-b", "main", "--template=")
        self.git("config", "user.name", "Tester")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "core.autocrlf", "false")
        self.url = "git@github.com:mine/sample.git"
        self.git("remote", "add", "origin", self.url)
        self.first = self.path / "first.txt"
        self.second = self.path / "second.txt"
        self.first.write_bytes(b"first\n")
        self.second.write_bytes(b"second\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        self.base = self.git("rev-parse", "HEAD")
        self.tip = stack.enter_context(mock.patch.object(sync, "remote_sha", return_value=self.base))
        self.first.write_bytes(b"mine\n")
        self.b = sync.Branch("main", self.base, "main", self.base, state="equal")
        self.row = sync.Repo(str(self.path), identity=self.identity, remote_identity=self.identity,
                             remote="origin", current="main", fetched=True, comparison="git", git_only=True,
                             branches=[self.b], dirty=sync.status_files(self.path))
        self.session.rows = [self.row]
        stack.enter_context(mock.patch.object(self.session, "inspect", return_value=self.row))

    def git(self, *args):
        return sync.git(self.path, *args)

    def menu(self, *answers):
        self.row.dirty = sync.status_files(self.path)
        with mock.patch.object(sync, "prompt", side_effect=answers):
            self.session.projects("projects")

    def test_commit_one_preserves_other_staged_and_working_versions(self):
        self.second.write_bytes(b"staged\n")
        self.git("add", "second.txt")
        self.second.write_bytes(b"later\n")
        self.menu("1", "3", "1", "one file", "да")
        self.assertEqual(self.git("log", "-1", "--format=%s"), "one file", self.out.getvalue())
        self.assertEqual(self.git("show", "HEAD:first.txt"), "mine")
        self.assertEqual(self.git("show", "HEAD:second.txt"), "second")
        self.assertEqual(self.git("show", ":second.txt"), "staged")
        self.assertEqual(self.second.read_bytes(), b"later\n")
        self.assertEqual(sync.status_files(self.path), ["MM second.txt"])
        self.tip.assert_not_called()

    def test_selected_staged_version_leaves_later_edits_unstaged(self):
        self.git("add", "first.txt")
        self.first.write_bytes(b"later\n")
        self.menu("1", "3", "все", "подготовленное", "да")
        self.assertEqual(self.git("show", "HEAD:first.txt"), "mine", self.out.getvalue())
        self.assertEqual(self.first.read_bytes(), b"later\n")
        self.assertEqual(sync.status_files(self.path), [" M first.txt"])

    def test_untracked_only_and_literal_filenames(self):
        self.first.write_bytes(b"first\n")
        names = ["--one", "two [1].txt", "two 1.txt", "файл.txt"]
        for name in names:
            (self.path / name).write_bytes(b"new file\n")
        edits = sync.file_edits(self.path)
        keep = {"--one", "two [1].txt", "файл.txt"}
        numbers = ",".join(str(i) for i, e in enumerate(edits, 1) if e.name in keep)
        self.menu("1", "3", numbers, "new files", "да")
        self.assertEqual(set(self.git("ls-tree", "-r", "--name-only", "-z", "HEAD").strip("\0").split("\0")),
                         keep | {"first.txt", "second.txt"}, self.out.getvalue())
        self.assertEqual(sync.status_files(self.path), ["?? two 1.txt"])

    def test_range_includes_deletions_and_staged_addition(self):
        self.first.unlink()
        self.git("rm", "-q", "second.txt")
        (self.path / "new.txt").write_bytes(b"added\n")
        self.git("add", "new.txt")
        self.menu("1", "3", "1-2,3", "replace", "да")
        self.assertEqual(self.git("ls-tree", "--name-only", "HEAD"), "new.txt", self.out.getvalue())
        self.assertFalse(sync.status_files(self.path))

    def test_staged_rename_is_one_selection(self):
        self.first.write_bytes(b"first\n")
        self.git("mv", "first.txt", "renamed.txt")
        self.menu("1", "3", "1", "rename", "да")
        self.assertEqual(self.git("show", "HEAD:renamed.txt"), "first", self.out.getvalue())
        self.assertFalse(sync.status_files(self.path))

    def test_send_pushes_only_selected_commit_over_verified_ssh_route(self):
        self.second.write_bytes(b"unselected\n")
        self.git("add", "second.txt")
        original = sync.git
        pushed = []

        def offline_git(path, *args):
            if "push" in args:
                self.assertEqual(args[-2], self.url)
                sha = args[-1].split(":")[0]
                self.assertEqual(args[-1], sha + ":refs/heads/main")
                self.assertIn("--no-follow-tags", args)
                self.assertFalse(any("force" in arg for arg in args))
                self.assertEqual(original(path, "show", sha + ":second.txt"), "second")
                self.tip.return_value = sha
                pushed.append(sha)
                return ""
            return original(path, *args)

        with mock.patch.object(sync, "git", side_effect=offline_git):
            self.menu("1", "4", "1", "publish", "да", self.identity)
        self.assertEqual(pushed, [self.git("rev-parse", "HEAD")], self.out.getvalue())
        self.login.assert_called_once()
        self.assertEqual(sync.status_files(self.path), ["M  second.txt"])

    def test_cancel_push_keeps_commit(self):
        self.menu("1", "4", "1", "save", "да", "")
        self.assertNotEqual(self.git("rev-parse", "HEAD"), self.base, self.out.getvalue())
        self.assertIn("Отправка отменена", self.out.getvalue())
        self.login.assert_not_called()

    def test_remote_moved_after_commit_and_refused_push(self):
        self.tip.side_effect = [self.base, "f" * 40]
        self.menu("1", "4", "1", "save", "да")
        self.assertNotEqual(self.git("rev-parse", "HEAD"), self.base)
        self.assertEqual(self.session.results[-1]["result"], "error")
        self.login.assert_not_called()

    def test_cancel_before_commit_does_not_stage_new_files(self):
        (self.path / "extra").write_bytes(b"new")
        self.menu("1", "3", "все", "message", "")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.base)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")
        self.assertIn("?? extra", sync.status_files(self.path))

    def test_changed_content_during_confirmation_stops_before_commit(self):
        def edit_then_confirm(question):
            self.first.write_bytes(b"changed again\n")
            return True
        with mock.patch.object(sync, "confirm", side_effect=edit_then_confirm):
            self.menu("1", "3", "1", "message")
        self.assertEqual(self.session.results[-1]["result"], "error")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.base)
        self.assertEqual(self.first.read_bytes(), b"changed again\n")

    def test_restore_only_selected_file_with_full_backup(self):
        self.second.write_bytes(b"keep\n")
        self.git("add", "second.txt")
        self.menu("1", "5", "1", "да")
        self.assertEqual(self.first.read_bytes(), b"first\n", self.out.getvalue())
        self.assertEqual(self.git("show", ":second.txt"), "keep")
        copy, = (self.home / "GitHubSync-Backups/mine").glob("*/sample")
        self.assertEqual((copy / "first.txt").read_bytes(), b"mine\n")
        self.assertEqual(sync.git(copy, "show", ":second.txt"), "keep")

    def test_menu_two_preview_and_leave_changes_local(self):
        (self.path / "extra").write_bytes(b"preview only\n")
        self.row.dirty = sync.status_files(self.path)
        with mock.patch.object(sync, "prompt", side_effect=["2", "1", "1", "2", "1", "6", "0"]):
            self.session.run(report_shown=True)
        self.assertIn("+preview only", self.out.getvalue())
        self.assertIn("+mine", self.out.getvalue())
        self.assertEqual(self.git("rev-parse", "HEAD"), self.base)
        self.assertEqual(sync.status_files(self.path), self.row.dirty)
        self.tip.assert_not_called()

    def test_retry_existing_commits_does_not_commit_leftovers(self):
        self.second.write_bytes(b"remaining\n")
        self.menu("1", "3", "1", "first", "да")
        self.b.local = self.git("rev-parse", "HEAD")
        self.b.state = "ahead"
        with mock.patch.object(sync, "push_branch", return_value=True) as send:
            self.menu("1", "7")
        self.assertEqual(send.call_args.args[2], self.b.local)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.b.local)
        self.assertEqual(sync.status_files(self.path), [" M second.txt"])

    def test_unexpected_commit_tree_never_pushed(self):
        self.second.write_bytes(b"added by hook\n")
        original = sync.command

        def hook(args, path=None, *rest, **kwargs):
            if args[0] == "commit":
                original(["add", "second.txt"], path, index_file=kwargs["index_file"])
            return original(args, path, *rest, **kwargs)

        with mock.patch.object(sync, "command", side_effect=hook), \
                mock.patch.object(sync, "push_branch", side_effect=AssertionError("unexpected push")):
            self.menu("1", "4", "1", "test hook", "да")
        self.assertEqual(self.session.results[-1]["result"], "error")
        self.assertIn("состав файлов", self.out.getvalue())

    def test_behind_branch_cannot_commit_and_send(self):
        self.b.state = "behind"
        self.menu("1", "4", "0", "0")
        self.assertNotIn("Создать коммит и отправить", self.out.getvalue())
        self.assertIn("истории веток разойдутся", self.out.getvalue())
        self.assertFalse(self.session.results)
        with self.assertRaisesRegex(sync.SyncError, "Отправка недоступна"):
            self.session.commit_or_send(self.row, self.b, sync.file_edits(self.path), "no push", True)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.base)
        self.tip.assert_not_called()

    def test_abort_comment_and_cancel_commit_never_publish(self):
        self.menu("1", "4", "1", "", "4", "1", "заголовок", "")
        self.assertIn("Коммит отменён", self.out.getvalue())
        self.assertEqual(self.session.results[-1]["result"], "skipped")
        self.session.inspect.assert_not_called()
        self.assertEqual(self.git("rev-parse", "HEAD"), self.base)
        self.assertEqual(sync.status_files(self.path), [" M first.txt"])
        self.login.assert_not_called()

    def test_clean_ahead_shows_only_ready_commit_and_readonly_blocks_it(self):
        self.menu("1", "3", "1", "готовый коммит", "да")
        self.b.local = self.git("rev-parse", "HEAD")
        self.b.state, self.b.ahead = "ahead", 1
        self.row.dirty = []
        self.assertEqual(self.session.menu_counts([])["projects"], 1)
        self.row.readonly = True
        self.out.seek(0)
        self.out.truncate()
        self.menu("1", "0")
        self.assertNotIn("Отправить уже готовые", self.out.getvalue())
        self.row.readonly = False
        with mock.patch.object(sync, "push_branch", return_value=True) as push:
            self.menu("1", "2")
        self.assertEqual(push.call_args.args[2], self.b.local)
        self.assertNotIn("Создать коммит", self.out.getvalue())
        self.assertFalse(sync.status_files(self.path))
        self.assertEqual(self.git("rev-parse", "HEAD"), self.b.local)

    def test_readonly_and_duplicate_projects_offer_view_only(self):
        self.row.readonly = True
        self.menu("1", "0")
        self.assertNotIn("Создать коммит", self.out.getvalue())
        self.row.readonly = False
        self.session.rows.append(sync.replace(self.row, path=str(self.root / "duplicate")))
        self.assertTrue(self.session.file_reasons(self.row))

    def test_changed_origin_prevents_local_and_remote_operations(self):
        self.git("remote", "set-url", "origin", "git@github.com:other/sample.git")
        self.menu("1", "4", "1", "message")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.base)
        self.login.assert_not_called()
        self.tip.assert_not_called()


class IncomingUpdateTests(unittest.TestCase):
    """Real offline Git histories. Only the remote tip and interactive answers are stubbed."""

    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.home = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.root = self.home / "projects"
        self.path = self.root / "sample"
        self.path.mkdir(parents=True)
        self.identity = "mine/sample"
        stack.enter_context(mock.patch.object(sync, "OWNER", "mine"))
        stack.enter_context(mock.patch.object(sync, "PROJECTS_ROOT", self.root))
        stack.enter_context(mock.patch.object(Path, "home", return_value=self.home))
        stack.enter_context(mock.patch.object(sync, "SSH_ACTIVE", None))
        self.tip = stack.enter_context(mock.patch.object(sync, "remote_sha"))
        self.out = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.session = sync.Session(self.root, None, sync.Settings(), [], [], catalog={self.identity: {}})
        self.git("init", "-q", "-b", "main", "--template=")
        self.git("config", "user.name", "Tester")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "core.autocrlf", "false")
        self.git("remote", "add", "origin", "git@github.com:mine/sample.git")
        self.doc = self.path / "doc file.md"
        self.version = self.path / "версия.txt"
        self.text = "version 2\n" + "body\n" * 10 + "old\n"
        self.doc.write_bytes(self.text.encode())
        self.version.write_bytes(b"2\n")
        (self.path / ".gitignore").write_bytes(b"ignored\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base")

    def git(self, *args):
        return sync.git(self.path, *args)

    def prepare(self, *, conflict=False, submodule="", dirty=True, second_conflict=False):
        if submodule:
            (self.path / ".gitmodules").write_text('[submodule "dep"]\n\tpath = dep\n\turl = ./dep.git\n')
            self.git("add", ".gitmodules")
            self.git("update-index", "--add", "--cacheinfo", "160000", self.git("rev-parse", "HEAD"), "dep")
            self.git("commit", "-qm", "dependency")
            self.git("config", "diff.ignoreSubmodules", "all")
            (self.path / "dep").mkdir(exist_ok=True)
        base = self.git("rev-parse", "HEAD")
        self.git("switch", "-qc", "incoming")
        self.doc.write_bytes(self.text.replace("old", "new").replace("version 2", "version 3" if conflict else "version 2").encode())
        self.git("add", "--", self.doc.name)
        if second_conflict:
            self.version.write_bytes(b"3\n")
            self.git("add", "--", self.version.name)
        if submodule == "move":
            self.git("update-index", "--add", "--cacheinfo", "160000", base, "dep")
        elif submodule == "config":
            (self.path / ".gitmodules").write_text('[submodule "dep"]\n\tpath = dep\n\turl = ./other.git\n')
            self.git("add", ".gitmodules")
        self.git("commit", "-qm", "new version")
        tip = self.git("rev-parse", "HEAD")
        self.git("switch", "-q", "main")
        if dirty:
            self.doc.write_bytes(self.text.replace("version 2", "version 1").encode())
            self.version.write_bytes(b"1\n")
        self.tip.return_value = tip
        self.b = sync.Branch("main", base, "main", tip, ahead=0, behind=1, state="behind")
        self.row = sync.Repo(str(self.path), identity=self.identity, current="main", remote="origin",
                             remote_identity=self.identity, branches=[self.b], fetched=True,
                             dirty=sync.status_files(self.path), blockers=sync.blockers(self.path))
        self.session.rows = [self.row]
        sync.check_incoming(self.row)
        self.old = base

    def batch(self, action="keep", confirm=True):
        with mock.patch.object(sync, "menu", side_effect=["all", action]), \
                mock.patch.object(sync, "confirm", return_value=confirm), \
                mock.patch.object(self.session, "inspect", return_value=self.row):
            self.session.batch()

    def backup(self):
        copies = list((self.home / "GitHubSync-Backups" / "mine").glob("*/sample"))
        self.assertEqual(len(copies), 1, self.out.getvalue())
        return copies[0]

    def test_preserve_non_overlapping_edits_in_same_file_and_separate_file(self):
        self.prepare()
        self.assertTrue(self.session.eligible(), self.row.trial)
        self.assertTrue(self.session.reasons(self.row))
        self.assertFalse(self.session.conflicts())
        (self.path / "ignored").write_bytes(b"private\x00")
        self.batch()
        self.assertEqual(self.git("rev-parse", "HEAD"), self.b.remote, self.out.getvalue())
        self.assertEqual(self.doc.read_bytes(), self.text.replace("old", "new").replace("version 2", "version 1").encode())
        self.assertEqual(self.version.read_bytes(), b"1\n")
        self.assertFalse(self.git("diff", "--cached", "--name-only"))
        self.assertFalse(self.git("stash", "list"))
        backup = self.backup()
        self.assertEqual((backup / self.doc.name).read_bytes(), self.text.replace("version 2", "version 1").encode())
        self.assertEqual((backup / "ignored").read_bytes(), b"private\x00")
        self.assertEqual(sync.git(backup, "rev-parse", "HEAD"), self.old)

    def test_github_option_keeps_local_edits_only_in_backup(self):
        self.prepare()
        self.batch("github")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.b.remote, self.out.getvalue())
        self.assertFalse(sync.status_files(self.path))
        self.assertEqual((self.backup() / self.version.name).read_bytes(), b"1\n")

    def test_conflict_is_reported_without_touching_index_or_worktree(self):
        self.prepare(conflict=True)
        self.assertEqual(self.row.trial.conflicts, [self.doc.name], self.row.trial)
        self.assertFalse(self.session.eligible())
        self.assertEqual(self.session.menu_counts(self.session.conflicts())["conflicts"], 1)
        before = sync.project_snapshot(self.path)
        self.batch()
        with mock.patch.object(sync, "menu", return_value=""):
            self.session.resolve_incoming(self.row, self.b)
        self.assertEqual(sync.project_snapshot(self.path), before)
        self.assertFalse((self.home / "GitHubSync-Backups").exists())
        self.doc.write_bytes(self.text.encode())
        self.session.refresh_working_files()
        self.assertFalse(self.session.conflicts())

    def test_resolve_one_file_with_github_preserves_other_local_edits(self):
        self.prepare(conflict=True)
        with mock.patch.object(sync, "menu", side_effect=["diff", "github"]), \
                mock.patch.object(sync, "confirm", return_value=True), \
                mock.patch.object(self.session, "inspect", return_value=self.row):
            self.session.resolve_incoming(self.row, self.b)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.b.remote, self.out.getvalue())
        self.assertIn(b"version 3", self.doc.read_bytes())
        self.assertEqual(self.version.read_bytes(), b"1\n")
        self.assertFalse(self.git("ls-files", "-u"))

    def test_conflict_local_version_requires_confirmation(self):
        self.prepare(conflict=True)
        old = self.doc.read_bytes()
        with mock.patch.object(sync, "menu", return_value="local"), \
                mock.patch.object(sync, "confirm", side_effect=[False, True]), \
                mock.patch.object(self.session, "inspect", return_value=self.row):
            self.session.resolve_incoming(self.row, self.b)
            self.assertEqual(self.git("rev-parse", "HEAD"), self.old)
            self.session.resolve_incoming(self.row, self.b)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.b.remote, self.out.getvalue())
        self.assertEqual(self.doc.read_bytes(), old)
        self.assertFalse(self.git("ls-files", "-u"))

    def test_unchanged_submodule_is_only_allowed_for_incoming_update(self):
        self.prepare(submodule="same", dirty=False)
        self.assertIn(sync.SUBMODULES, self.row.blockers)
        with self.assertRaises(sync.SyncError):
            sync.assert_ready(self.row, self.b)
        self.assertEqual(self.row.dirty, [])
        self.assertTrue(self.session.eligible(), self.row.trial)
        link = self.git("ls-tree", "HEAD", "--", "dep")
        self.batch()
        self.assertEqual(self.git("rev-parse", "HEAD"), self.b.remote, self.out.getvalue())
        self.assertEqual(self.git("ls-tree", "HEAD", "--", "dep"), link)

    def test_changed_gitlink_is_blocked(self):
        self.prepare(submodule="move", dirty=False)
        self.assertFalse(self.session.eligible())
        self.assertTrue(self.row.trial.error)

    def test_changed_submodule_settings_are_blocked(self):
        self.prepare(submodule="config", dirty=False)
        self.assertFalse(self.session.eligible())
        self.assertTrue(self.row.trial.error)

    def test_edit_after_preview_with_unchanged_status_stops_update(self):
        self.prepare()
        self.version.write_bytes(b"another value\n")
        self.batch()
        self.assertEqual(self.session.results[-1]["result"], "error")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.old)
        self.assertEqual(self.version.read_bytes(), b"another value\n")

    def test_fast_forward_failure_restores_original_unstaged_edits(self):
        self.prepare()
        old = self.doc.read_bytes()
        with mock.patch.object(sync, "apply_local", side_effect=sync.SyncError("blocked")):
            self.batch()
        self.assertEqual(self.session.results[-1]["result"], "error")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.old)
        self.assertEqual(self.doc.read_bytes(), old)
        self.assertEqual(self.version.read_bytes(), b"1\n")
        self.assertFalse(self.git("diff", "--cached", "--name-only"))

    def test_remote_change_after_backup_stops_before_removing_edits(self):
        self.prepare()
        self.tip.side_effect = [self.b.remote, self.old]
        old = self.doc.read_bytes()
        self.batch()
        self.assertEqual(self.session.results[-1]["result"], "error")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.old)
        self.assertEqual(self.doc.read_bytes(), old)

    def test_late_apply_failure_keeps_backup_and_recovery_patch(self):
        self.prepare()
        real_git = sync.git

        def fail_merged(path, *args):
            if path == self.path and args[0] == "apply" and args[-1].endswith("merged.patch"):
                raise sync.SyncError("apply failed")
            return real_git(path, *args)

        with mock.patch.object(sync, "git", side_effect=fail_merged):
            self.batch()
        self.assertEqual(self.session.results[-1]["result"], "error")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.b.remote, self.out.getvalue())
        saved = self.backup()
        self.assertEqual((saved / self.version.name).read_bytes(), b"1\n")
        patch, = saved.parent.glob("edits-*.patch")
        self.assertIn(str(patch), self.out.getvalue())
        self.git("apply", "--check", str(patch))

    def test_modified_vs_deleted_is_visible_but_never_overwritten(self):
        self.prepare()
        self.b.remote = self.git("commit-tree", self.git("mktree"), "-p", self.b.local, "-m", "remove")
        sync.check_incoming(self.row)
        self.assertIn(self.doc.name, self.row.trial.conflicts)
        self.assertFalse(self.session.eligible())
        self.assertEqual(self.session.menu_counts(self.session.conflicts())["conflicts"], 1)
        with mock.patch.object(sync, "confirm", side_effect=AssertionError("unsafe choice")):
            self.session.resolve_incoming(self.row, self.b)
        self.assertEqual(self.version.read_bytes(), b"1\n")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.old)

    def test_menu_one_preview_and_skip_via_numbers(self):
        self.prepare()
        replies = ["1", "2", "1", "2", "4", "0"]
        with mock.patch.object(sync, "prompt", side_effect=replies):
            self.session.run(report_shown=True)
        self.assertIn("Сравнить локальные и входящие правки", self.out.getvalue())
        self.assertIn("+version 1", self.out.getvalue())
        self.assertIn("+new", self.out.getvalue())
        self.tip.assert_not_called()
        self.assertEqual(self.git("rev-parse", "HEAD"), self.old)

    def test_menu_five_preview_and_postpone_via_numbers(self):
        self.prepare(conflict=True)
        replies = ["5", "1", "1", "", "0"]
        with mock.patch.object(sync, "prompt", side_effect=replies):
            self.session.run(report_shown=True)
        self.assertIn("+version 3", self.out.getvalue())
        self.assertIn("+version 1", self.out.getvalue())
        self.tip.assert_not_called()
        self.assertEqual(self.git("rev-parse", "HEAD"), self.old)

    def test_second_copy_allows_comparison_without_writes_or_failed_action(self):
        self.prepare(conflict=True)
        other = sync.replace(self.row, path=str(self.root / "other"), trial=None)
        self.session.rows.append(other)
        self.assertIn(self.row.path, self.session.conflicts()[0][1])
        with mock.patch.object(sync, "prompt", side_effect=["5", "1", "1", "0", "0"]), \
                mock.patch.object(self.session, "refresh_working_files"), \
                mock.patch.object(sync, "update_with_edits", side_effect=AssertionError("write")):
            self.session.run(report_shown=True)
        shown = self.out.getvalue()
        self.assertIn("Только сравнение", shown)
        self.assertIn("+version 1", shown)
        self.assertIn("+version 3", shown)
        self.assertNotIn("Взять мой файл", shown)
        self.assertFalse(self.session.results)
        self.assertFalse(self.session.eligible())
        self.assertEqual(self.git("rev-parse", "HEAD"), self.old)

    def test_two_conflicts_can_compare_all_and_postpone_everything(self):
        self.prepare(conflict=True, second_conflict=True)
        self.assertEqual(len(self.row.trial.conflicts), 2)
        with mock.patch.object(sync, "SSH_ACTIVE", sync.SSHConnection("mine", "github.com", ("false",))), \
                mock.patch.object(sync, "prompt", side_effect=["2", "1", "4", "0", "5", "1", "4", "2", "0", "0"]):
            self.session.run(report_shown=True)
        shown = self.out.getvalue()
        self.assertNotIn("Создать коммит и отправить", shown)
        self.assertIn("пункте 5", " ".join(shown.split()))
        self.assertIn("[2/2]", shown)
        self.assertGreaterEqual(shown.count("+version 3"), 2)
        self.assertGreaterEqual(shown.count("+3"), 2)
        self.assertIn("Проект отложен", shown)
        self.tip.assert_not_called()
        self.assertFalse(self.session.results)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.old)
        self.assertEqual(self.version.read_bytes(), b"1\n")

    def test_skip_and_cancel_leave_no_backup_or_change(self):
        self.prepare()
        before = sync.project_snapshot(self.path)
        self.batch("skip")
        self.batch(confirm=False)
        self.tip.assert_not_called()
        self.assertEqual(before, sync.project_snapshot(self.path))
        self.assertFalse((self.home / "GitHubSync-Backups").exists())

    def test_new_files_staging_and_readonly_stay_blocked(self):
        self.prepare()
        self.row.readonly = True
        self.assertFalse(self.session.eligible())
        self.row.readonly = False
        self.git("add", self.doc.name)
        self.session.refresh_working_files()
        self.assertFalse(self.session.eligible())
        self.git("restore", "--staged", self.doc.name)
        (self.path / "new").write_bytes(b"new")
        self.session.refresh_working_files()
        self.assertFalse(self.session.eligible())


class LocalTransportTests(unittest.TestCase):
    """Real fetch and push over Git's pack protocol. No network, credentials or user's repositories."""

    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.home = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.path = self.home / "projects" / "sample"
        self.path.mkdir(parents=True)
        self.peer = self.home / "peer"
        self.peer.mkdir()
        self.remote = self.home / "server.git"
        stack.enter_context(mock.patch.object(sync, "SETTINGS_PATH", self.home / "mine.json"))
        self.identity = "mine/sample"
        adapter = self.home / "local transport.py"
        # Replace only the transport. Reject other hosts, commands and repositories.
        adapter.write_text("""import shlex, subprocess, sys
remote, *args = sys.argv[1:]
if '-G' in args:
    print('user git', 'hostname github.com', 'port 22', sep=chr(10))
elif '-T' in args:
    print("Hi mine! You've successfully authenticated, but GitHub does not provide shell access.")
    sys.exit(1)
else:
    command, repo = shlex.split(args[-1])
    if args[-2] != 'git@github.com' or repo != 'mine/sample.git' or command not in ('git-upload-pack', 'git-receive-pack'):
        sys.exit(2)
    sys.exit(subprocess.call(['git', command[4:], remote]))
""", encoding="utf-8")
        self.out = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        stack.enter_context(mock.patch.object(Path, "home", return_value=self.home))
        stack.enter_context(mock.patch.object(sync, "PROJECTS_ROOT", self.path.parent))
        stack.enter_context(mock.patch.object(sync, "OWNER", "mine"))
        stack.enter_context(mock.patch.object(sync, "DISPLAY_MODE", 3))
        stack.enter_context(mock.patch.object(sync, "SSH_ACTIVE", sync.SSHConnection(
            "mine", "github.com", (sys.executable, str(adapter), str(self.remote)))))
        stack.enter_context(mock.patch.object(sync, "api", side_effect=AssertionError("network")))
        self.remote.mkdir()
        sync.git(self.remote, "init", "--bare", "-b", "main", "--template=")
        for project in (self.path, self.peer):
            sync.git(project, "init", "-b", "main", "--template=")
            sync.git(project, "config", "user.name", "Tester")
            sync.git(project, "config", "user.email", "test@example.invalid")
            sync.git(project, "config", "core.autocrlf", "false")
            sync.git(project, "remote", "add", "origin", "git@github.com:mine/sample.git")
        self.filename = "Programming tasks.md"
        for filename in (self.filename, "version.txt"):
            (self.peer / filename).write_bytes(b"2\n")
        sync.git(self.peer, "add", ".")
        sync.git(self.peer, "commit", "-m", "base")
        sync.git(self.peer, "push", "origin", "main")
        sync.git(self.path, "fetch", "origin", "main")
        sync.git(self.path, "merge", "--ff-only", "FETCH_HEAD")
        self.session = sync.Session(self.path.parent, None, sync.Settings(), [], [], catalog={})
        self.addCleanup(sync.cleanup_refs, self.session.cleanup)

    def steps(self, *answers):
        self.session.rows = [self.session.inspect(self.path)]
        self.assertFalse(self.session.rows[0].errors)
        with mock.patch.object(sync, "prompt", side_effect=[*answers, "0"]):
            self.session.run(report_shown=True)
        self.assertFalse([r for r in self.session.results if r["result"] == "error"], self.out.getvalue()[-2000:])

    def test_tag_deletion_local_preserves_dirty_files_and_annotated_backups(self):
        for name in ("v1.3.0", "v1.3.1"):
            sync.git(self.path, "tag", "-am", "incomplete release " + name, name)
        selected = sync.refs(self.path, "refs/tags")
        initial = sync.git(self.path, "rev-parse", "HEAD")
        (self.path / self.filename).write_bytes(b"uncommitted\n")
        row = self.session.inspect(self.path)
        with mock.patch.object(sync, "prompt", return_value="УДАЛИТЬ ТЕГИ ЛОКАЛЬНО mine/sample"):
            self.assertTrue(sync.delete_tags(row, selected, {}, False))
        self.assertEqual(sync.refs(self.path, "refs/tags"), {})
        self.assertEqual(sync.refs(self.remote, "refs/tags"), {})
        self.assertEqual(sync.git(self.path, "rev-parse", "HEAD"), initial)
        self.assertEqual((self.path / self.filename).read_bytes(), b"uncommitted\n")
        saved = sync.reserves(self.path, "tags")
        self.assertEqual({key.partition('/')[2]: oid for key, oid in saved.items()}, selected)
        for oid in saved.values():
            self.assertEqual(sync.git(self.path, "cat-file", "-t", oid), "tag")
        self.session.rows = [self.session.inspect(self.path)]
        self.assertEqual(len(self.session.reserve_options("tags", True)), 2)

    def test_tag_deletion_on_github_preserves_local_tags_and_main(self):
        for name in ("v1.3.0", "v1.3.1"):
            sync.git(self.path, "tag", "-am", "release " + name, name)
        sync.git(self.path, "push", "origin", "refs/tags/v1.3.0", "refs/tags/v1.3.1")
        selected = sync.refs(self.path, "refs/tags")
        initial = sync.git(self.remote, "rev-parse", "refs/heads/main")
        row = self.session.inspect(self.path)
        with mock.patch.object(sync, "prompt", return_value="УДАЛИТЬ ТЕГИ НА GITHUB mine/sample"):
            self.assertTrue(sync.delete_tags(row, selected, {}, True))
        self.assertEqual(sync.refs(self.remote, "refs/tags"), {})
        self.assertEqual(sync.refs(self.path, "refs/tags"), selected)
        self.assertEqual(sync.git(self.remote, "rev-parse", "refs/heads/main"), initial)
        self.assertEqual(set(sync.reserves(self.path, "tags").values()), set(selected.values()))

    def test_tag_deletion_cancellation_and_concurrent_change_write_no_backups(self):
        for name in ("victim", "replacement"):
            sync.git(self.path, "tag", "-am", name, name)
        tags = sync.refs(self.path, "refs/tags")
        selected = {"victim": tags["victim"]}
        row = self.session.inspect(self.path)
        with mock.patch.object(sync, "prompt", return_value=""):
            self.assertFalse(sync.delete_tags(row, selected, {}, False))
        self.assertEqual(sync.refs(self.path, "refs/tags"), tags)

        def changed(_):
            sync.git(self.path, "update-ref", "refs/tags/victim", tags["replacement"], tags["victim"])
            return "УДАЛИТЬ ТЕГИ ЛОКАЛЬНО mine/sample"

        with mock.patch.object(sync, "prompt", side_effect=changed):
            with self.assertRaisesRegex(sync.SyncError, "изменился"):
                sync.delete_tags(row, selected, {}, False)
        self.assertEqual(sync.refs(self.path, "refs/tags")["victim"], tags["replacement"])
        self.assertEqual(sync.reserves(self.path, "tags"), {})

    def test_branch_deletion_merged_local_and_remote_keeps_primary_and_restore_options(self):
        sync.git(self.path, "branch", "topic")
        sync.git(self.path, "push", "origin", "refs/heads/topic")
        initial = sync.git(self.path, "rev-parse", "HEAD")
        row = self.session.inspect(self.path)
        branch = sync.Branch("topic", local=initial, remote_name="topic", remote=initial)
        meta = {"default_branch": "main"}
        with mock.patch.object(sync, "verify_repository", return_value=meta), \
                mock.patch.object(sync, "prompt", return_value="УДАЛИТЬ ЛОКАЛЬНО mine/sample:topic"):
            self.assertTrue(sync.delete_branch(row, branch, meta, False))
        self.assertNotIn("topic", sync.refs(self.path, "refs/heads"))
        self.assertIn("topic", sync.refs(self.remote, "refs/heads"))
        with mock.patch.object(sync, "verify_repository", return_value=meta), \
                mock.patch.object(sync, "prompt", return_value="УДАЛИТЬ mine/sample:topic"):
            self.assertTrue(sync.delete_branch(row, branch, meta, True))
        self.assertEqual(sync.refs(self.remote, "refs/heads"), {"main": initial})
        self.assertEqual(sync.current_branch(self.path), "main")
        self.assertEqual(sync.git(self.path, "rev-parse", "HEAD"), initial)
        self.assertTrue(sync.reserves(self.path, "heads"))

    def test_branch_deletion_symbolic_ref_race_cannot_delete_primary(self):
        sync.git(self.path, "branch", "topic")
        initial = sync.git(self.path, "rev-parse", "HEAD")
        row = self.session.inspect(self.path)
        branch = sync.Branch("topic", local=initial)
        calls = iter((False, True))

        def state(*args):
            if next(calls):
                sync.git(self.path, "symbolic-ref", "refs/heads/topic", "refs/heads/main")
            return "topic", initial, "main", initial

        with mock.patch.object(sync, "_delete_state", side_effect=state), \
                mock.patch.object(sync, "prompt", return_value="УДАЛИТЬ ЛОКАЛЬНО mine/sample:topic"), \
                mock.patch.object(sync, "git", wraps=sync.git) as git:
            try:
                sync.delete_branch(row, branch, {"default_branch": "main"}, False)
            except sync.SyncError:
                pass
            self.assertTrue(any(call.args[1:4] == ("update-ref", "--no-deref", "-d") for call in git.call_args_list))
        self.assertEqual(sync.git(self.path, "rev-parse", "refs/heads/main"), initial)
        self.assertEqual(sync.git(self.path, "rev-parse", "HEAD"), initial)

    def test_worktree_main_menu_shows_folders_without_changing_files_or_branches(self):
        before = sync.refs(self.path, "refs/heads")
        self.steps("10", "5")
        self.assertIn("основная папка", self.out.getvalue())
        self.assertEqual(sync.refs(self.path, "refs/heads"), before)
        self.assertEqual(sync.status_files(self.path), [])
        self.assertEqual(self.session.results, [])

    def test_selected_commit_cancel_then_send_without_new_edits_and_receive(self):
        start = sync.git(self.remote, "rev-parse", "main")
        (self.path / self.filename).write_bytes(b"local\n")
        self.steps("2", "1", "2", "4", "1", "изменение заголовка", "да", "")
        local = sync.git(self.path, "rev-parse", "HEAD")
        self.assertNotEqual(local, start)
        self.assertEqual(sync.git(self.remote, "rev-parse", "main"), start)
        self.assertEqual(self.session.menu_counts([])["projects"], 1)
        self.steps("2", "1", "2", self.identity)
        self.assertEqual(sync.git(self.remote, "rev-parse", "main"), local)
        self.assertEqual(sync.git(self.remote, "log", "-1", "--format=%s"), "изменение заголовка")
        self.assertEqual(self.session.menu_counts([])["projects"], 0)
        self.assertIn("Отправка подтверждена", self.out.getvalue())
        self.assertIn("git push —", self.out.getvalue())
        sync.git(self.peer, "fetch", "origin", "main")
        sync.git(self.peer, "merge", "--ff-only", "FETCH_HEAD")
        self.assertEqual((self.peer / self.filename).read_bytes(), b"local\n")
        (self.peer / "version.txt").write_bytes(b"3\n")
        sync.git(self.peer, "commit", "-am", "version")
        sync.git(self.peer, "push", "origin", "main")
        self.steps("1", "1", "да")
        self.assertEqual(sync.git(self.path, "rev-parse", "HEAD"), sync.git(self.remote, "rev-parse", "main"))
        self.assertEqual((self.path / "version.txt").read_bytes(), b"3\n")
        self.assertIn("git merge --ff-only", self.out.getvalue())

    def test_two_conflicts_backup_both_and_send_only_kept_edit(self):
        for name in (self.filename, "version.txt"):
            (self.path / name).write_bytes(b"1\n")
            (self.peer / name).write_bytes(b"3\n")
        sync.git(self.peer, "commit", "-am", "v3")
        sync.git(self.peer, "push", "origin", "main")
        incoming = sync.git(self.remote, "rev-parse", "main")
        self.steps("1", "5", "1", "4", "2", "3", "да")
        self.assertEqual(sync.git(self.path, "rev-parse", "HEAD"), incoming)
        self.assertEqual((self.path / self.filename).read_bytes(), b"1\n")
        self.assertEqual((self.path / "version.txt").read_bytes(), b"3\n")
        copies = list((self.home / "GitHubSync-Backups" / "mine").glob("*/sample"))
        self.assertEqual(len(copies), 1)
        for name in (self.filename, "version.txt"):
            self.assertEqual((copies[0] / name).read_bytes(), b"1\n")
        self.steps("2", "1", "4", "1", "оставить мою правку", "да", self.identity)
        self.assertEqual(sync.git(self.remote, "rev-parse", "main^"), incoming)
        self.assertEqual(sync.git(self.remote, "show", "main:" + self.filename), "1")
        self.assertEqual(sync.git(self.remote, "show", "main:version.txt"), "3")
        self.assertFalse(sync.status_files(self.path))
        self.assertEqual(self.session.menu_counts([])["projects"], 0)


    def test_decisions_restart_and_undo(self):
        sync.git(self.path, "branch", "local/topic")
        sync.git(self.path, "tag", "beta")
        (self.path / self.filename).write_bytes(b"here\n")
        self.steps("3", "5", "все", "да", "4", "4", "1", "да", "2", "2", "1", "да")
        settings = sync.load_settings()
        self.assertEqual(len(settings.decisions), 3)
        self.session.settings = settings
        self.steps()
        for view in ("branches", "tags", "projects"):
            self.assertFalse(self.session.project_rows(view))
        self.assertEqual(len(self.session.matched), 3)
        (self.path / self.filename).write_bytes(b"edit\n")
        self.steps()
        self.assertTrue(self.session.project_rows("projects"))
        self.assertEqual(len(self.session.matched), 2)
        self.steps("13", "2", "все", "да")
        self.assertFalse(sync.load_settings().decisions)
        for view in ("branches", "tags", "projects"):
            self.assertTrue(self.session.project_rows(view))
        self.assertEqual((self.path / self.filename).read_bytes(), b"edit\n")

    def test_keep_version_and_local_refs_only_until_remote_changes(self):
        base = sync.git(self.path, "rev-parse", "HEAD")
        sync.git(self.path, "branch", "local")
        sync.git(self.path, "tag", "beta")
        sync.git(self.peer, "commit", "--allow-empty", "-m", "update")
        sync.git(self.peer, "push", "origin", "main")
        self.steps("1", "4", "1", "да", "3", "5", "1", "да", "4", "4", "1", "да")
        self.assertFalse(self.session.incoming())
        self.assertFalse(self.session.eligible())
        self.assertEqual(len(self.session.matched), 3)
        sync.git(self.peer, "commit", "--allow-empty", "-m", "new")
        sync.git(self.peer, "tag", "beta")
        sync.git(self.peer, "push", "origin", "main", "main:local", "--tags")
        self.steps()
        self.assertTrue(self.session.incoming())
        self.assertTrue(self.session.project_rows("tags"))
        self.assertFalse(self.session.matched)
        self.assertEqual(sync.git(self.path, "rev-parse", "HEAD"), base)
        self.assertEqual(sync.git(self.path, "rev-parse", "beta"), base)

    def test_decision_refuses_stale_settings_or_wrong_owner(self):
        sync.git(self.path, "branch", "local")
        row = self.session.inspect(self.path)
        choice, = sync.decisions_for(row, {"branch"})
        protected = sync.Settings(readonly={self.identity})
        sync.save_settings(protected)
        with self.assertRaises(sync.SyncError):
            self.session.store_decisions([choice])
        self.assertEqual(sync.load_settings(), protected)
        self.assertFalse(sync.SETTINGS_PATH.with_suffix(".decisions.lock").exists())
        bad = sync.replace(choice, repo="other/sample")
        with self.assertRaises(sync.SyncError):
            sync.save_settings(sync.Settings(decisions=[bad]))
        self.assertEqual(sync.load_settings(), protected)

    def test_archive_rechecks_entire_plan_after_selection(self):
        for name in ("keep", "moved"):
            sync.git(self.path, "branch", name)
        row = self.session.inspect(self.path)
        changes = {name: (oid, "", "") for name, oid in sync.archive_candidates(row).items()}
        self.assertEqual(set(changes), {"keep", "moved"})
        sync.git(self.path, "commit", "--allow-empty", "-m", "new tip")
        sync.git(self.path, "branch", "-f", "moved", "HEAD")
        before = sync.refs(self.path, "refs/heads")
        with self.assertRaises(sync.SyncError):
            sync.change_refs(row, self.session.root, "heads", changes)
        self.assertEqual(sync.refs(self.path, "refs/heads"), before)
        self.assertFalse(sync.reserves(self.path, "heads"))

    def test_archive_free_merged_branches_and_restore(self):
        for name in ("merged/a", "merged/b", "occupied"):
            sync.git(self.path, "branch", name)
        sync.git(self.path, "worktree", "add", str(self.home / "busy"), "occupied")
        sync.git(self.path, "checkout", "-b", "unique")
        sync.git(self.path, "commit", "--allow-empty", "-m", "private commit")
        sync.git(self.path, "checkout", "main")
        before = sync.refs(self.path, "refs/heads")
        self.steps("3", "4", "все", "да")
        self.assertEqual(set(sync.refs(self.path, "refs/heads")), {"main", "occupied", "unique"})
        self.assertEqual(len(sync.reserves(self.path, "heads")), 2)
        self.assertTrue(list(self.home.glob("GitHubSync-Backups/mine/*/git-data/HEAD")))
        self.steps("3", "6", "все", "да")
        self.assertEqual(sync.refs(self.path, "refs/heads"), before)
        self.assertEqual(sync.current_branch(self.path), "main")

    def test_swap_annotated_tag_and_restore_both_objects(self):
        for where, message in ((self.path, "original"), (self.peer, "published")):
            sync.git(where, "tag", "-am", message, "release/v1")
        sync.git(self.peer, "push", "origin", "--tags")
        local, remote = (sync.git(where, "rev-parse", "release/v1") for where in (self.path, self.peer))
        self.assertNotEqual(local, remote)
        self.steps("4", "3", "1", "да")
        self.assertEqual(sync.git(self.path, "rev-parse", "release/v1"), remote)
        self.assertIn(local, sync.reserves(self.path, "tags").values())
        self.steps("4", "5", "1", "да")
        self.assertEqual(sync.git(self.path, "rev-parse", "release/v1"), local)
        self.assertEqual(set(sync.reserves(self.path, "tags").values()), {local, remote})
        self.assertEqual(sync.git(self.remote, "rev-parse", "release/v1"), remote)

    def add_linked(self, name="topic"):
        folder = self.home / name
        sync.git(self.path, "worktree", "add", "-b", name, str(folder))
        return folder

    def test_worktree_only_selected_main_with_shared_linked_copy(self):
        other = self.add_linked("other")
        main = self.session.inspect(self.path)
        linked = self.session.inspect(other)
        self.session.rows = [main, linked]
        self.assertTrue(self.session.can_receive_refs(main, tracking=True))
        self.assertFalse(self.session.can_receive_refs(main))
        self.assertEqual(len(self.session.registered_worktrees()), 1)
        self.session.main_menu = mock.Mock(return_value="")
        self.session.run(report_shown=True)

    def test_worktree_search_preserves_ambiguous_or_returning_folder(self):
        folder = self.add_linked()
        new = self.home / "moved"
        folder.rename(new)
        shutil.copytree(new, self.home / "copy")
        row = self.session.inspect(self.path)
        item, = sync.worktree_links(self.path)
        matches, _ = sync.find_markers(item, self.session.root)
        self.assertEqual(len(matches), 2)
        expected = sync.completed_worktree(row, item)
        with self.assertRaises(sync.SyncError):
            sync.archive_worktree(row, self.session.root, item, expected)
        self.assertTrue(item.admin.exists())
        self.assertEqual(Path(sync.worktrees(self.path)["refs/heads/topic"]), folder)
        new.rename(folder)
        with self.assertRaises(sync.SyncError):
            sync.archive_worktree(row, self.session.root, item, expected)
        self.assertEqual(sync.current_branch(folder), "topic")

    def test_worktree_race_while_backing_up_and_failed_postcheck(self):
        folder = self.add_linked()
        moved = self.home / "moved"
        folder.rename(moved)
        row = self.session.inspect(self.path)
        item, = sync.worktree_links(self.path)
        snapshot = sync.backup_for_conversion
        def changing(*args):
            snapshot(*args)
            if args[0] == moved:
                (moved / "new").write_bytes(b"local")
        with mock.patch.object(sync, "backup_for_conversion", side_effect=changing):
            with self.assertRaises(sync.SyncError):
                sync.repair_link(row, self.session.root, item, moved / ".git")
        self.assertEqual((moved / "new").read_bytes(), b"local")
        self.assertEqual(sync.worktree_links(self.path), [item])
        original = sync.current_branch
        with mock.patch.object(sync, "current_branch", side_effect=lambda p: "changed" if p == moved else original(p)):
            with self.assertRaises(sync.SyncError):
                sync.repair_link(row, self.session.root, item, moved / ".git")
        self.assertEqual(sync.worktree_links(self.path), [item])

    def test_worktree_missing_staged_edits_protect_registration(self):
        folder = self.add_linked()
        (folder / self.filename).write_bytes(b"staged")
        sync.git(folder, "add", "--", self.filename)
        shutil.rmtree(folder)
        row = self.session.inspect(self.path)
        item, = sync.worktree_links(self.path)
        with self.assertRaises(sync.SyncError):
            sync.completed_worktree(row, item)
        self.assertTrue((item.admin / "index").is_file())

    def test_worktree_repair_external_after_main_moves(self):
        folder = self.add_linked()
        (folder / "new").write_bytes(b"local")
        self.add_linked("other")
        dest = self.path.parent / "new" / self.path.name
        dest.parent.mkdir()
        self.path.rename(dest)
        self.path = dest
        self.steps()
        self.assertEqual(self.session.menu_counts([])["worktrees"], 2)
        self.steps("10", "1", "2", "да")
        self.assertEqual(sync.current_branch(folder), "topic")
        self.assertEqual((folder / "new").read_bytes(), b"local")
        self.assertEqual(self.session.menu_counts([])["worktrees"], 1)
        self.assertEqual(len(list(self.home.glob("GitHubSync-Backups/mine/*/working-copy/topic/new"))), 1)

    def test_worktree_find_moved_folder_and_block_cleanup(self):
        folder = self.add_linked()
        new = self.home / "moved"
        folder.rename(new)
        (new / self.filename).write_bytes(b"local")
        self.steps("10", "3", "1")
        self.assertEqual(self.session.menu_counts([])["worktrees"], 1)
        self.assertFalse(sync.reserves(self.path, "heads"))
        self.steps("10", "2", "1", "", "да")
        self.assertEqual(self.session.menu_counts([])["worktrees"], 0)
        self.assertEqual(sync.current_branch(new), "topic")
        self.assertEqual((new / self.filename).read_bytes(), b"local")
        self.assertEqual(Path(sync.worktrees(self.path)["refs/heads/topic"]), new)

    def test_worktree_clean_missing_only_preserves_refs_and_other_registrations(self):
        for name in ("first", "other"):
            shutil.rmtree(self.add_linked(name))
        refs = sync.refs(self.path, "refs/heads")
        self.steps("10", "3", "1", "да")
        self.assertEqual(sync.refs(self.path, "refs/heads"), refs)
        self.assertEqual(list(sync.reserves(self.path, "heads").values()), [refs["first"]])
        self.assertEqual([i.branch for i in sync.worktree_links(self.path)], ["other"])
        self.assertTrue(list(self.home.glob("GitHubSync-Backups/mine/*/registration/index")))
        self.assertTrue(list(self.home.glob("GitHubSync-Backups/mine/*/git-data/worktrees/first/index")))

    def test_worktree_occupied_missing_or_unmerged_cannot_be_archived(self):
        folder = self.add_linked()
        sync.git(folder, "commit", "--allow-empty", "-m", "unique")
        row = self.session.inspect(self.path)
        item, = sync.worktree_links(self.path)
        with self.assertRaises(sync.SyncError):
            sync.completed_worktree(row, item)
        shutil.rmtree(folder)
        with self.assertRaises(sync.SyncError):
            sync.completed_worktree(row, item)
        missing, = sync.worktree_links(self.path)
        with self.assertRaises(sync.SyncError):
            sync.completed_worktree(row, missing)
        (missing.admin / "locked").touch()
        with self.assertRaises(sync.SyncError):
            sync.checked_worktree(row, missing)
        self.assertEqual(self.session.settings, sync.Settings())

    def test_worktree_archive_clean_preserves_data_and_registration(self):
        folder = self.add_linked()
        self.steps("10", "4", "1", "да")
        self.assertFalse(folder.exists())
        item, = sync.worktree_links(self.path)
        self.assertEqual(item.state, "archived")
        self.assertEqual((item.folder / self.filename).read_bytes(), b"2\n")
        self.assertEqual(sync.current_branch(item.folder), "topic")
        self.assertEqual(self.session.menu_counts([])["worktrees"], 0)

    def test_worktree_do_not_archive_edits_or_ignore_orphaned_contents(self):
        folder = self.add_linked()
        row = self.session.inspect(self.path)
        item, = sync.worktree_links(self.path)
        (folder / self.filename).write_bytes(b"local\n")
        with self.assertRaises(sync.SyncError):
            sync.completed_worktree(row, item)
        (folder / ".git").unlink()
        item, = sync.worktree_links(self.path)
        self.assertEqual(item.state, "blocked")
        with self.assertRaises(sync.SyncError):
            sync.checked_worktree(row, item)
        self.assertEqual((folder / self.filename).read_bytes(), b"local\n")

    def test_repair_relocated_worktree_keeps_uncommitted_edit(self):
        folder = Path(".agents/worktrees/topic")
        (self.path / ".git/info").mkdir(exist_ok=True)
        (self.path / ".git/info/exclude").write_text(".agents/\n")
        sync.git(self.path, "worktree", "add", "-b", "topic", str(self.path / folder))
        (self.path / folder / self.filename).write_bytes(b"uncommitted\n")
        dest = self.path.parent / "relocated" / "sample"
        dest.parent.mkdir()
        self.path.rename(dest)
        self.path = dest
        self.assertEqual(sync.worktree_links(dest)[0].state, "repair")
        self.steps("10", "1", "1", "да")
        self.assertEqual(sync.worktree_links(dest)[0].state, "ok")
        self.assertEqual(sync.current_branch(dest / folder), "topic")
        self.assertEqual((dest / folder / self.filename).read_bytes(), b"uncommitted\n")

    def test_batch_only_creates_missing_refs_without_checkout(self):
        initial = sync.git(self.path, "rev-parse", "HEAD")
        (self.path / self.filename).write_bytes(b"local\n")
        sync.git(self.peer, "push", "origin", "main:topic/a", "main:topic/b", "main:topic/c")
        sync.git(self.peer, "tag", "-am", "release", "v1")
        sync.git(self.peer, "tag", "-am", "second", "v2")
        sync.git(self.peer, "push", "origin", "--tags")
        sync.git(self.path, "tag", "v2")
        with mock.patch.object(sync, "load_settings", return_value=self.session.settings):
            self.steps("3", "1", "1-2", "да", "4", "1", "все", "да")
        self.assertEqual(set(sync.refs(self.path, "refs/heads")), {"main", "topic/a", "topic/b"})
        self.assertEqual(sync.git(self.path, "rev-parse", "refs/tags/v2"), initial)
        self.assertEqual(sync.git(self.path, "rev-parse", "refs/tags/v1"),
                         sync.git(self.peer, "rev-parse", "refs/tags/v1"))
        self.assertEqual(sync.current_branch(self.path), "main")
        self.assertEqual((self.path / self.filename).read_bytes(), b"local\n")
        self.assertTrue(self.session.rows[0].tags)

    def test_batch_rechecks_all_targets_and_refuses_readonly_or_collision(self):
        sync.git(self.peer, "push", "origin", "main:topic/a", "main:topic/b")
        row = self.session.inspect(self.path)
        selection = sync.missing_refs(row, "heads")
        self.assertEqual(len(selection), 2)
        with self.assertRaises(sync.SyncError):
            sync.create_missing_refs(sync.replace(row, readonly=True), "heads", selection)
        sync.git(self.path, "branch", "topic/b")
        with self.assertRaises(sync.SyncError):
            sync.create_missing_refs(row, "heads", selection)
        with mock.patch.object(sync, "fetch_ssh_refs", return_value=({}, {})):
            with self.assertRaises(sync.SyncError):
                sync.create_missing_refs(row, "heads", {"topic/a": selection["topic/a"]})
        self.assertEqual(set(sync.refs(self.path, "refs/heads")), {"main", "topic/b"})

    def test_tracking_refresh_is_explicit_and_preserves_checkout(self):
        sync.git(self.path, "branch", "--set-upstream-to=origin/main", "main")
        before = sync.git(self.path, "rev-parse", "HEAD")
        (self.peer / "version.txt").write_bytes(b"3\n")
        sync.git(self.peer, "commit", "-am", "new")
        sync.git(self.peer, "push", "origin", "main")
        new = sync.git(self.peer, "rev-parse", "HEAD")
        (self.path / self.filename).write_bytes(b"local\n")
        with mock.patch.object(sync, "load_settings", return_value=self.session.settings):
            self.steps("3", "8", "все", "0")
            self.assertEqual(sync.git(self.path, "rev-parse", "@{u}"), before)
            self.steps("3", "8", "все", "да")
        self.assertEqual(sync.git(self.path, "rev-parse", "@{u}"), new)
        self.assertEqual(sync.git(self.path, "rev-parse", "HEAD"), before)
        self.assertEqual((self.path / self.filename).read_bytes(), b"local\n")
        self.assertIsNone(sync.tracking_change(self.session.rows[0]))

    def test_tracking_does_not_rewind_or_overwrite_moved_refs(self):
        sync.git(self.path, "branch", "--set-upstream-to=origin/main", "main")
        before = sync.git(self.path, "rev-parse", "HEAD")
        (self.peer / "version.txt").write_bytes(b"3\n")
        sync.git(self.peer, "commit", "-am", "new")
        sync.git(self.peer, "push", "origin", "main")
        row = self.session.inspect(self.path)
        plan = sync.tracking_change(row)
        self.assertIsNotNone(plan)
        self.assertIsNone(sync.tracking_change(sync.replace(row, readonly=True)))
        ref, old, new = plan
        sync.git(self.path, "update-ref", ref, new, old)
        with self.assertRaises(sync.SyncError):
            sync.refresh_tracking(row, plan)
        sync.active_branch(row).remote = before
        with self.assertRaises(sync.SyncError):
            sync.tracking_change(row)
        self.assertEqual(sync.git(self.path, "rev-parse", ref), new)


    def test_release_selection_stops_before_latest_and_preserves_backup(self):
        for name in (self.filename, "version.txt"):
            (self.path / name).write_bytes(b"1\n")
            (self.peer / name).write_bytes(b"3\n")
        sync.git(self.peer, "commit", "-am", "release")
        sync.git(self.peer, "tag", "-am", "published", "v3")
        release = sync.git(self.peer, "rev-parse", "HEAD")
        (self.peer / "version.txt").write_bytes(b"4\n")
        sync.git(self.peer, "commit", "-am", "latest")
        sync.git(self.peer, "push", "origin", "main", "refs/tags/v3")
        self.steps("5", "1", "5", "1", "3", "3", "да")
        self.assertEqual(sync.git(self.path, "rev-parse", "HEAD"), release)
        self.assertEqual(sync.current_branch(self.path), "main")
        self.assertEqual(sync.active_branch(self.session.rows[0]).state, "behind")
        self.assertFalse(sync.status_files(self.path))
        copy, = (self.home / "GitHubSync-Backups" / "mine").glob("*/sample")
        self.assertEqual((copy / "version.txt").read_bytes(), b"1\n")
        self.assertEqual((self.path / "version.txt").read_bytes(), b"3\n")

    def test_related_worktree_keeps_its_own_edits_and_main_combines_insertions(self):
        second = self.path.parent / "second"
        sync.git(self.path, "worktree", "add", "-b", "other", str(second))
        for d in (self.path, second):
            (d / self.filename).write_bytes(b"local\n2\n")
        (self.peer / self.filename).write_bytes(b"remote\n2\n")
        sync.git(self.peer, "commit", "-am", "add")
        sync.git(self.peer, "push", "origin", "main")
        previous = sync.git(second, "rev-parse", "HEAD")
        self.session.rows = [self.session.inspect(d) for d in (self.path, second)]
        row, other = self.session.rows
        self.assertEqual(row.trial.combinable, [self.filename])
        self.assertFalse(self.session.reasons(row, incoming=True))
        self.assertTrue(self.session.reasons(row))
        self.assertTrue(self.session.file_reasons(other))
        with mock.patch.object(sync, "prompt", side_effect=["5", "1", "4", "да", "да", "0"]):
            self.session.run(report_shown=True)
        self.assertEqual((self.path / self.filename).read_bytes(), b"remote\nlocal\n2\n")
        self.assertEqual((second / self.filename).read_bytes(), b"local\n2\n")
        self.assertEqual(sync.git(second, "rev-parse", "HEAD"), previous)
        self.assertFalse(self.session.file_reasons(self.session.rows[0]))
        self.assertTrue(self.session.file_reasons(self.session.rows[1]))


class TerminalColorTests(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(mock.patch.dict(os.environ, {
            "NO_COLOR": "1", "TERM": "xterm-256color", "COLORTERM": "truecolor",
            "TERM_PROGRAM": "Apple_Terminal", "WT_SESSION": "",
        }))
        stack.enter_context(mock.patch.object(sync, "NO_COLOR", False))
        self.tty = stack.enter_context(mock.patch.object(sys, "stdout", io.StringIO()))
        self.tty.isatty = lambda: True

    def test_inherited_no_color_does_not_disable_graphite_or_modify_environment(self):
        self.assertTrue(sync.colors_enabled())
        label = sync.colored("Сравнение", "question")
        self.assertEqual(label, "\033[38;2;140;189;195mСравнение\033[0m")
        self.assertEqual(os.environ["NO_COLOR"], "1")
        os.environ["TERM_PROGRAM"] = "Herdr"
        del os.environ["NO_COLOR"]
        del os.environ["COLORTERM"]
        self.assertEqual(sync.colored("Сравнение", "question"), label)
        os.environ["TERM_PROGRAM"] = ""
        os.environ["WT_SESSION"] = "session"
        self.assertEqual(sync.colored("Сравнение", "question"), label)

    def test_ansi_fallbacks_keep_normal_weight_and_reset(self):
        os.environ["COLORTERM"] = ""
        for term, code in [("xterm-256color", "38;5;109"), ("xterm", "36")]:
            os.environ["TERM"] = term
            self.assertEqual(sync.colored("group", "question"), f"\033[{code}mgroup\033[0m")
            for style in sync.STYLES:
                label = sync.colored("value", style)
                self.assertNotRegex(label, r"\x1b\[1[;m]")
                self.assertTrue(label.endswith("\033[0m"))

    def test_redirect_no_color_argument_and_dumb_terminal(self):
        self.tty.isatty = lambda: False
        self.assertEqual(sync.colored("x", "error"), "x")
        self.tty.isatty = lambda: True
        os.environ["TERM"] = "dumb"
        self.assertEqual(sync.colored("x", "error"), "x")
        os.environ["TERM"] = "xterm-256color"
        with mock.patch.object(sync, "NO_COLOR", True):
            self.assertEqual(sync.colored("x", "error"), "x")

    def test_windows_vt_mode_enabled_temporarily(self):
        import ctypes
        console = mock.Mock()
        def get_mode(handle, mode):
            ctypes.cast(mode, ctypes.POINTER(ctypes.wintypes.DWORD))[0] = 3
            return 1
        console.GetConsoleMode.side_effect = get_mode
        console.SetConsoleMode.return_value = 1
        with mock.patch.dict(sys.modules, {"msvcrt": mock.Mock(get_osfhandle=lambda fd: 42)}), \
                mock.patch.object(ctypes, "windll", mock.Mock(kernel32=console), create=True), \
                mock.patch.object(self.tty, "fileno", return_value=1), \
                mock.patch("atexit.register") as register:
            self.assertTrue(sync.enable_windows_colors())
            handle, mode = console.SetConsoleMode.call_args.args
            self.assertEqual(mode, 7)
            register.assert_called_once_with(console.SetConsoleMode, handle, 3)
            console.SetConsoleMode.return_value = 0
            self.assertFalse(sync.enable_windows_colors())


class SyncMenuTests(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(mock.patch.object(sync, "OWNER", "rvburov"))
        stack.enter_context(mock.patch.object(sync, "SSH_ACTIVE", sync.SSHConnection("rvburov", "github.com", ("ssh",))))
        stack.enter_context(mock.patch.object(sync, "command", side_effect=AssertionError("unexpected process")))
        self.output = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.session = sync.Session(Path("."), None, sync.Settings(), [], [], catalog={}, mode="public")

    def project(self, name, state="equal", *, extra=(), tags=0, dirty=0, partial=False, renamed=False):
        identity = f"rvburov/{name}"
        row = sync.Repo(name, identity=identity, current="main", remote="origin",
                        remote_identity=identity + "-old" if renamed else identity,
                        branches=[sync.Branch("main", local="a", remote="b", state=state)],
                        tags=[f"v{i}" for i in range(tags)], dirty=[" M local"] * dirty,
                        blockers=[sync.PARTIAL] if partial else [])
        row.branches.extend(sync.Branch(str(i), state=value) for i, value in enumerate(extra))
        self.session.rows.append(row)
        self.session.catalog[identity] = {"id": len(self.session.rows)}
        return row

    def counts(self):
        return self.session.menu_counts(self.session.conflicts())

    def test_counts_include_blocked_updates_and_count_projects_not_objects(self):
        self.project("one", extra=["local-only"])
        self.project("two", "behind", partial=True, renamed=True)
        self.project("three", tags=1)
        self.project("four", "behind", extra=["remote-only"]).blockers.append(sync.SUBMODULES)
        self.project("five", extra=["local-only"], dirty=1)
        self.project("six", "behind", extra=["remote-only"] * 25, tags=3, partial=True)
        self.project("seven", extra=["remote-only"] * 8)
        self.project("eight", "behind", extra=["local-only"] * 2, dirty=2, tags=1, partial=True)
        self.session.plain = [".vscode"]
        self.assertFalse(self.session.eligible())
        self.assertEqual(self.counts(), {"batch": 4, "projects": 2, "branches": 7, "tags": 3,
                                         "conflicts": 0, "missing": 0, "clone": 0, "origin": 1, "full": 3, "worktrees": 0})

    def test_conflicts_and_duplicate_copies_count_once_and_changes_refresh(self):
        row = self.project("one", "conflict", extra=["diverged-clean", "conflict"], tags=4)
        row.dirty = ["UU path", "AA another"]
        copy = self.project("one", "behind", dirty=2, tags=1)
        copy.path = "another-copy"
        self.assertEqual(len(self.session.conflicts()), 4)
        for key in ("conflicts", "projects", "branches", "tags"):
            self.assertEqual(self.counts()[key], 1)
        row.dirty = copy.dirty = []
        self.assertEqual(self.counts()["projects"], 0)
        hidden = self.project("hidden", extra=["remote-only", "stale", "unknown", "other-upstream"])
        hidden.ignored = ["0"]
        self.assertNotIn(hidden, self.session.project_rows("branches"))

    def test_only_cloneable_repositories_count_toward_download(self):
        self.session.plain = [".hidden", "plain"]
        self.session.rows.append(sync.Repo("local", unlinked=True))
        self.session.missing = {"rvburov/free": {}, "rvburov/readonly": {}, "rvburov/failed": None}
        self.session.catalog = {name: {"name": name.split("/")[1]} for name in self.session.missing}
        self.session.settings.readonly.add("rvburov/readonly")
        with tempfile.TemporaryDirectory() as tmp:
            self.session.root = Path(tmp)
            self.assertEqual(self.counts()["missing"], 5)
            self.assertEqual(self.counts()["clone"], 1)

    def test_only_actual_conflicts_turn_counter_red(self):
        row = self.project("dirty", "diverged-clean")
        with mock.patch.object(sync, "colors_enabled", return_value=True), \
                mock.patch.dict(os.environ, {"COLORTERM": "truecolor"}), \
                mock.patch.object(sync, "prompt", return_value=""):
            self.session.main_menu(self.session.conflicts())
            self.assertNotIn("\033[38;2;220;140;149m(1)", self.output.getvalue())
            row.branches[0].state = "behind"
            row.trial = sync.UpdateTrial(fingerprint="abc", conflicts=["first", "second"])
            self.session.main_menu(self.session.conflicts())
            self.assertIn("\033[38;2;220;140;149m(1)", self.output.getvalue())

    def test_group_headings_colors_and_keyboard_navigation(self):
        self.project("local", "conflict", dirty=1)
        keys = iter(["UP", "\r"])

        def navigate(message, labels):
            self.assertEqual(len(labels), 13)
            self.assertEqual(labels[0], "Получить обновления с GitHub")
            self.assertEqual(labels[9], "Рабочие папки Git")
            self.assertEqual(labels[12], "Настройки и исключения")
            self.assertFalse(any("\033" in label for label in labels))
            return sync.edit_line(message, labels, lambda: next(keys))

        with mock.patch.object(sync, "colors_enabled", return_value=True), \
                mock.patch.dict(os.environ, {"COLORTERM": "truecolor"}), \
                mock.patch.object(sync, "prompt", side_effect=navigate):
            self.assertEqual(self.session.main_menu(self.session.conflicts()), "settings")
        out = self.output.getvalue()
        for header in ("ОБНОВЛЕНИЯ И ИЗМЕНЕНИЯ", "ВЕТКИ И ТЕГИ", "РЕПОЗИТОРИИ", "ОБСЛУЖИВАНИЕ",
                       "ПРОВЕРКА И НАСТРОЙКИ"):
            self.assertIn(f"\033[38;2;140;189;195m  {header}\033[0m\n", out)
        self.assertIn("\033[38;2;166;189;145m(0)\033[0m", out)
        self.assertIn("\033[38;2;216;190;135m(1)\033[0m", out)
        self.assertIn("\033[38;2;220;140;149m(1)\033[0m", out)
        self.assertIn("0.  Выйти  (Enter)     ↑↓ выбрать пункт, Enter открыть", out)

    def test_stable_numbers_offline_no_color_and_enter_to_exit(self):
        with mock.patch.object(sync, "SSH_ACTIVE", None), mock.patch.object(sync, "NO_COLOR", True), \
                mock.patch.object(sync, "prompt", side_effect=["7", "8", "9", "10", "11", "12", "13", ""]), \
                mock.patch.object(self.session, "refresh_working_files"), \
                mock.patch.object(self.session, "check_worktrees") as worktrees, \
                mock.patch.object(self.session, "maintenance") as maintenance, \
                mock.patch.object(self.session, "clone_many") as clone, \
                mock.patch.object(self.session, "show") as show, \
                mock.patch.object(sync, "load_settings", return_value=sync.Settings()), \
                mock.patch.object(self.session, "scan") as scan, \
                mock.patch.object(self.session, "preferences") as preferences:
            self.session.run(report_shown=True)
        self.assertEqual(show.call_count, 2)
        scan.assert_called_once()
        preferences.assert_called_once()
        worktrees.assert_called_once()
        clone.assert_not_called()
        maintenance.assert_not_called()
        self.assertIn("(—)", self.output.getvalue())
        self.assertNotIn("\033", self.output.getvalue())

    def test_tags_and_maintenance_open_matching_projects_and_cancel(self):
        old = self.project("old", renamed=True)
        partial = self.project("short", partial=True)
        tagged = self.project("tagged", tags=2)
        with mock.patch.object(self.session, "refresh_working_files"), \
                mock.patch.object(self.session, "tags") as tags, \
                mock.patch.object(sync, "prepare_maintenance") as prepare, \
                mock.patch.object(sync, "prompt", side_effect=["4", "2", "1", "8", "", "9", "0", ""]) as prompt:
            self.session.run(report_shown=True)
        tags.assert_called_once_with(tagged)
        prepare.assert_not_called()
        self.assertEqual(prompt.call_args_list[4].args[1], [old.identity])
        self.assertEqual(prompt.call_args_list[6].args[1], [partial.identity])

    def test_worktree_entry_is_selectable_under_maintenance_with_explicit_problem_count(self):
        row = self.project("worktree-menu")
        pairs = [(row, sync.WorktreeLink(Path(str(i)), Path(str(i)) / ".git", state))
                 for i, state in enumerate(("missing", "repair", "ok"))]
        with mock.patch.object(self.session, "registered_worktrees", return_value=pairs), \
                mock.patch.object(sync, "NO_COLOR", True), \
                mock.patch.object(sync, "prompt", return_value="10"):
            self.assertEqual(self.session.main_menu([]), "worktrees")
        out = self.output.getvalue()
        line = next(line for line in out.splitlines() if "10.  Рабочие папки Git" in line)
        self.assertIn("(2)", line)
        self.assertNotIn("проблемных папок:", out)
        self.assertLess(out.index("ОБСЛУЖИВАНИЕ"), out.index("10.  Рабочие папки Git"))
        self.assertLess(out.index("10.  Рабочие папки Git"), out.index("ПРОВЕРКА И НАСТРОЙКИ"))
        self.assertNotIn("Рабочие папки с ошибками", out)

    def test_branch_submenu_no_longer_has_worktree_maintenance(self):
        with mock.patch.object(self.session, "ref_menu_counters", return_value={}), \
                mock.patch.object(sync, "menu", return_value="") as menu:
            self.session.ref_menu("branches")
        keys = [key for key, _ in menu.call_args.args[1]]
        self.assertNotIn("repair", keys)
        self.assertEqual(keys[6:], ["all", "tracking", "delete"])

    def test_tag_submenu_updates_missing_tags_separately_from_local_differences(self):
        row = self.project("tags")
        local = ["v1.3.0: только локально", "v1.3.1: только локально"]
        row.tags = local + [f"v3.0.{i}: только GitHub" for i in range(3)]
        decisions = {sync.Decision(row.identity, row.path, "tag", name, "fingerprint"): row
                     for name in ("v1.3.0", "v1.3.1")}
        with mock.patch.object(self.session, "receivable_refs", return_value=[(row, str(i), "sha") for i in range(3)]) as receive, \
                mock.patch.object(self.session, "decision_choices", return_value=decisions) as keep, \
                mock.patch.object(self.session, "reserve_options", side_effect=lambda kind, restore: [1, 2] if restore else []), \
                mock.patch.object(sync, "menu", return_value="") as menu:
            self.session.ref_menu("tags")
            counters = menu.call_args.kwargs["counters"]
            self.assertEqual(counters["receive"][0], "(тегов: 3)")
            self.assertEqual(counters["compare"][0], "(различий: 5)")
            self.assertEqual(counters["keep"][0], "(тегов: 2)")
            self.assertEqual(counters["restore"][0], "(версий: 2)")
            self.assertEqual(counters["all"][0], "(проектов: 1)")
            receive.return_value = []
            row.tags = local
            self.session.ref_menu("tags")
            counters = menu.call_args.kwargs["counters"]
            self.assertEqual(counters["receive"][0], "(тегов: 0)")
            self.assertEqual(counters["compare"], ("(различий: 2)", "muted"))
            self.assertEqual(counters["keep"][0], "(тегов: 2)")
            keep.return_value = {}
            self.session.ref_menu("tags")
            self.assertEqual(menu.call_args.kwargs["counters"]["keep"][0], "(тегов: 0)")

    def test_submenu_counters_do_not_claim_zero_when_ssh_or_checks_are_unavailable(self):
        self.project("tags", tags=2)
        for unavailable in ("ssh", "read-error"):
            with self.subTest(unavailable=unavailable), contextlib.ExitStack() as stack:
                if unavailable == "ssh":
                    stack.enter_context(mock.patch.object(sync, "SSH_ACTIVE", None))
                    failure = AssertionError("offline counters must not read protected candidates")
                else:
                    failure = sync.SyncError("cannot read refs")
                for method in ("receivable_refs", "decision_choices", "reserve_options"):
                    stack.enter_context(mock.patch.object(self.session, method, side_effect=failure))
                counters = self.session.ref_menu_counters("tags")
                for key in ("receive", "keep", "archive", "restore"):
                    self.assertIn("—", counters[key][0])
                    self.assertEqual(counters[key][1], "muted")
                self.assertEqual(counters["compare"][0], "(различий: 2)")

    def test_branch_counters_respect_hidden_branches_and_do_not_probe_github(self):
        row = self.project("branches", "ahead")
        row.branches += [sync.Branch("topic", local="a", state="local-only"),
                         sync.Branch("hidden", remote="b", state="remote-only")]
        row.ignored = ["hidden"]
        with mock.patch.object(self.session, "receivable_refs", return_value=[]), \
                mock.patch.object(self.session, "decision_choices", return_value={}), \
                mock.patch.object(self.session, "reserve_options", return_value=[]), \
                mock.patch.object(self.session, "metadata_rows", return_value=[row]), \
                mock.patch.object(self.session, "registered_worktrees", return_value=[]), \
                mock.patch.object(self.session, "can_receive_refs", return_value=True), \
                mock.patch.object(sync, "verified_default", side_effect=AssertionError("network probe")), \
                mock.patch.object(sync, "tracking_change", side_effect=AssertionError("upstream probe")):
            counters = self.session.ref_menu_counters("branches")
        self.assertEqual(counters["send"][0], "(веток: 2)")
        self.assertEqual(counters["merge"][0], "(веток: 2)")
        self.assertEqual(counters["all"][0], "(проектов: 1)")
        self.assertEqual(counters["archive"], ("(веток: —)", "muted"))
        self.assertEqual(counters["tracking"], ("(веток: —)", "muted"))

    def test_worktree_counters_include_all_folders_and_skip_detached_archive_candidate(self):
        row = self.project("worktrees")
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            states = [("repair", "one"), ("missing", "two"), ("ok", "three"),
                      ("ok", ""), ("archived", "old")]
            pairs = [(row, sync.WorktreeLink(base / str(i), base / str(i) / ".git", state, branch))
                     for i, (state, branch) in enumerate(states)]
            with mock.patch.object(self.session, "registered_worktrees", return_value=pairs), \
                    mock.patch.object(self.session, "can_receive_refs", return_value=True), \
                    mock.patch.object(sync, "menu", return_value="") as menu:
                self.session.check_worktrees()
        counters = menu.call_args.kwargs["counters"]
        self.assertEqual(counters["repair"][0], "(1)")
        self.assertEqual(counters["search"][0], "(1)")
        self.assertEqual(counters["clean"][0], "(1)")
        self.assertEqual(counters["archive"][0], "(1)")
        self.assertEqual(counters["show"][0], "(5)")

    def test_file_counters_separate_changed_files_restore_candidates_and_ready_commits(self):
        row = self.project("files", "ahead")
        row.dirty = [" M tracked", "?? new", "A  staged", " D removed"]
        row.branches[0].ahead = 3
        row.branches[0].remote_name = "main"
        with mock.patch.object(self.session, "file_reasons", return_value=[]), \
                mock.patch.object(self.session, "send_blocker", return_value=""), \
                mock.patch.object(sync, "show_working_files"), \
                mock.patch.object(sync, "menu", return_value="") as menu:
            self.session.local_changes(row)
        counters = menu.call_args.kwargs["counters"]
        self.assertEqual(counters["commit"][0], "(файлов: 4)")
        self.assertEqual(counters["send"][0], "(файлов: 4)")
        self.assertEqual(counters["undo"][0], "(файлов: 2)")
        self.assertEqual(counters["push"][0], "(коммитов: 3)")

    def test_update_clone_and_maintenance_plans_show_project_units(self):
        row = self.project("update", "behind")
        with mock.patch.object(self.session, "eligible", return_value=[(row, row.branches[0])]), \
                mock.patch.object(self.session, "incoming", return_value=[(row, row.branches[0])]), \
                mock.patch.object(self.session, "decision_choices", return_value={}), \
                mock.patch.object(sync, "menu", return_value="") as menu:
            self.session.batch()
        self.assertEqual(menu.call_args.kwargs["counters"]["all"][0], "(проектов: 1)")
        plan = [("rvburov/a", {}, Path("a")), ("rvburov/b", {}, Path("b"))]
        with mock.patch.object(self.session, "clone_candidates", return_value=plan), \
                mock.patch.object(sync, "menu", return_value="") as menu:
            self.session.clone_many()
        self.assertEqual(menu.call_args.kwargs["counters"]["all"][0], "(проектов: 2)")
        self.project("old", partial=True, renamed=True)
        self.project("another-old", renamed=True)
        with mock.patch.object(sync, "menu", return_value="") as menu:
            self.session.maintenance()
        counters = menu.call_args.kwargs["counters"]
        self.assertEqual(counters["origin"][0], "(проектов: 2)")
        self.assertEqual(counters["full"][0], "(проектов: 1)")
        self.assertEqual(counters["both"][0], "(проектов: 2)")

    def test_submenu_counter_units_remain_visible_in_a_small_terminal(self):
        choices = [("receive", "Получить недостающие теги"), ("compare", "Сравнить различающиеся теги")]
        counters = {"receive": sync.menu_counter(0, "тегов"),
                    "compare": sync.menu_counter(2, "различий", total=True)}
        with mock.patch.object(sync.shutil, "get_terminal_size", return_value=os.terminal_size((48, 24))), \
                mock.patch.object(sync, "DISPLAY_MODE", 3), \
                mock.patch.object(sync, "NO_COLOR", True), \
                mock.patch.object(sync, "prompt", return_value=""):
            sync.menu("Теги", choices, counters=counters,
                      hints={"receive": "git update-ref", "compare": "git show"})
        out = self.output.getvalue()
        for text in ("(тегов: 0)", "(различий: 2)", "git update-ref", "git show"):
            self.assertIn(text, out)
        self.assertNotIn("\033", out)

    def test_tag_list_summarizes_matching_local_remote_and_different_versions(self):
        row = self.project("tags")
        row.fetch_prefix = "refs/test"
        local = {"same": "a", "local-one": "b", "local-two": "c", "changed": "d"}
        remote = {"same": "a", "remote": "e", "changed": "f"}
        with mock.patch.object(sync, "refs", side_effect=[local, remote]), \
                mock.patch.object(sync, "pick", return_value=None):
            self.session.tags(row)
        out = " ".join(self.output.getvalue().split())
        for summary in ("Тегов: 5", "Совпадают: 1", "только локально: 2", "только GitHub: 1", "разные версии: 1"):
            self.assertIn(summary, out)

    def test_deletion_entries_are_appended_without_changing_existing_menu_numbers(self):
        for view, kind, number in (("branches", "heads", 9), ("tags", "tags", 7)):
            with self.subTest(view=view), \
                    mock.patch.object(self.session, "ref_menu_counters", return_value={}), \
                    mock.patch.object(self.session, "delete_refs_menu") as delete, \
                    mock.patch.object(sync, "menu", return_value="delete") as menu:
                self.session.ref_menu(view)
                choices = menu.call_args.args[1]
                self.assertEqual(choices[0][0], "receive")
                self.assertEqual(choices[number - 1][0], "delete")
                self.assertEqual(menu.call_args.kwargs["size"], number)
                delete.assert_called_once_with(kind)

    def test_branch_deletion_choices_exclude_primary_current_and_occupied_upstreams(self):
        row = self.project("delete")
        self.session.catalog[row.identity]["default_branch"] = "main"
        row.branches = [sync.Branch(name, local="a" * 40, remote_name=remote, remote="b" * 40)
                        for name, remote in (("main", "main"), ("topic", "topic"),
                                             ("used", "upstream-used"), ("alias", "main"))]
        row.branches.append(sync.Branch("hidden", remote_name="hidden", remote="c" * 40, state="remote-only"))
        row.ignored = ["hidden"]
        with mock.patch.object(self.session, "metadata_rows", return_value=[row]), \
                mock.patch.object(self.session, "reasons", return_value=[]), \
                mock.patch.object(sync, "worktrees", return_value={"refs/heads/main": "here", "refs/heads/used": "other"}):
            choices = self.session.deletion_options("heads")
        self.assertEqual({entry[0][1] for entry in choices[False]}, {"topic", "alias"})
        self.assertEqual({entry[0][1] for entry in choices[True]}, {"topic", "hidden"})

    def test_tag_deletion_choices_show_local_only_tags_first(self):
        row = self.project("delete-tags")
        row.fetch_prefix = "refs/test"
        with mock.patch.object(self.session, "metadata_rows", return_value=[row]), \
                mock.patch.object(sync, "refs", side_effect=[{"published": "a", "obsolete": "b"}, {"published": "a"}]):
            choices = self.session.deletion_options("tags")
        self.assertEqual([entry[0][1] for entry in choices[False]], ["obsolete", "published"])
        self.assertIn("только локально", choices[False][0][1])
        self.assertEqual([entry[0][1] for entry in choices[True]], ["published"])

    def test_tag_deletion_menu_groups_selected_tags_and_passes_only_selected_side(self):
        row = self.project("tags")
        selected = [(row, "one", "a" * 40), (row, "two", "b" * 40)]
        options = {False: [(value, value[1]) for value in selected], True: [(value, value[1]) for value in selected]}
        for action, remote in (("local", False), ("remote", True)):
            with self.subTest(action=action), \
                    mock.patch.object(self.session, "deletion_options", return_value=options), \
                    mock.patch.object(sync, "menu", return_value=action), \
                    mock.patch.object(sync, "choose_many", return_value=selected), \
                    mock.patch.object(self.session, "metadata_change") as change, \
                    mock.patch.object(sync, "delete_tags", return_value=True) as delete:
                self.session.delete_refs_menu("tags")
                change.assert_called_once()
                change.call_args.args[2]()
                self.assertEqual(delete.call_args.args[1], {"one": "a" * 40, "two": "b" * 40})
                self.assertIs(delete.call_args.args[3], remote)

    def test_metadata_cancellation_is_skipped_and_primary_card_has_no_delete_actions(self):
        row = self.project("main")
        self.session.catalog[row.identity]["default_branch"] = "main"
        row.branches[0].remote_name = "main"
        with mock.patch.object(self.session, "can_receive_refs", return_value=True), \
                mock.patch.object(sync, "load_settings", return_value=self.session.settings), \
                mock.patch.object(self.session, "inspect", return_value=sync.replace(row, errors=[])):
            self.session.metadata_change(row, "delete-tags-local", lambda: False)
        self.assertEqual(self.session.results[-1]["result"], "skipped")
        with mock.patch.object(self.session, "reasons", return_value=[]), \
                mock.patch.object(sync, "menu", return_value="") as menu:
            self.session.branch_menu(row, row.branches[0])
        keys = {key for key, _ in menu.call_args.args[1]}
        self.assertFalse(keys & {"local", "remote"})
        self.assertIn("защищена от удаления", self.output.getvalue())

    def test_other_owner_cannot_start_maintenance(self):
        with mock.patch.object(sync, "OWNER", "other"), \
                mock.patch.object(sync, "SSH_ACTIVE", sync.SSHConnection("other", "github.com", ("ssh",))), \
                mock.patch.object(sync, "prompt", side_effect=["8", "9", "0"]), \
                mock.patch.object(self.session, "refresh_working_files"), \
                mock.patch.object(self.session, "maintenance") as perform:
            self.session.run(report_shown=True)
            self.assertIsNone(self.counts()["origin"])
            self.assertIsNone(self.counts()["full"])
            perform.assert_not_called()


class InteractionTests(unittest.TestCase):
    """Изолированный ввод и искусственные профили без процессов Git и SSH."""

    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.home = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.keys = self.home / ".ssh"
        self.keys.mkdir()
        stack.enter_context(mock.patch.object(Path, "home", return_value=self.home))
        stack.enter_context(mock.patch.dict(sync.os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home)}))
        stack.enter_context(mock.patch.object(sync, "ACCOUNTS_PATH", self.home / "accounts.json"))
        stack.enter_context(mock.patch.object(sync, "SSH_ACTIVE", None))
        stack.enter_context(mock.patch.object(sync, "OWNER", "mine"))
        stack.enter_context(mock.patch.object(sync, "command", side_effect=AssertionError("unexpected command")))
        stack.enter_context(mock.patch.object(sync, "ssh_executable", return_value="/fake/ssh"))
        self.output = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))

    def edit(self, seq, labels=None):
        chars = iter(seq)
        get_key = lambda: sync.terminal_key(lambda continuation=False: next(chars, ""))
        return sync.edit_line("› ", labels or [], get_key)

    def test_arrows_application_and_normal_mode(self):
        labels = ["one", "two", "three"]
        self.assertEqual(self.edit("\x1bOB\x1b[B\r", labels), "2")
        self.assertEqual(self.edit("\x1bOA\x1b[A\r", labels), "2")
        self.assertIn("two", self.output.getvalue())
        self.assertEqual(self.edit("\x1bOB\x1bOA\r", labels), "")
        self.assertEqual(self.edit("\r", labels), "")
        self.assertEqual(self.edit("10\r", ["project"] * 10), "10")
        self.assertEqual(self.edit("/поиск\r", labels), "/поиск")
        self.assertEqual(self.edit(">\r", labels), ">")

    def test_edit_inside_text_and_no_confirmation_history(self):
        self.assertEqual(self.edit("акунт\x1bOD\x1b[D\x1bODка\x1bOC\x1b[C\r"), "аккаунт")
        self.assertEqual(self.edit("abx\x1b[H\x1b[C\x1b[3~\x1b[F\x7fc\r"), "ac")
        self.assertEqual(self.edit("\x1bOA\x1b[B\r"), "")
        self.assertEqual(self.edit("\x1b[200~test\n\x1b[201~\r"), "test")
        with self.assertRaises(KeyboardInterrupt):
            self.edit("\x03")
        with self.assertRaises(EOFError):
            self.edit("\x04")

    @unittest.skipIf(sync.os.name == "nt", "Требуется POSIX-терминал")
    def test_terminal_input_restores_settings(self):
        import os
        import pty
        import select
        import tty
        import termios

        for typed, expected in [(b"\x1bOB\x1b[B\r", "2"), ("мак\x1bODс\r".encode(), "маск")]:
            master, slave = pty.openpty()
            with contextlib.ExitStack() as stack:
                stack.callback(os.close, master)
                stack.callback(os.close, slave)
                stdin = stack.enter_context(os.fdopen(os.dup(slave), "r", encoding="utf-8"))
                stdout = stack.enter_context(os.fdopen(os.dup(slave), "w", encoding="utf-8"))
                initial = termios.tcgetattr(slave)
                real_setcbreak = tty.setcbreak

                def inject(fd, when):
                    real_setcbreak(fd, when)
                    os.write(master, typed)

                with mock.patch.object(sys, "stdin", stdin), mock.patch.object(sys, "stdout", stdout), \
                        mock.patch.dict(os.environ, {"TERM": "xterm-256color"}), \
                        mock.patch.object(tty, "setcbreak", side_effect=inject):
                    answer = sync.prompt("Выбор", ["first", "second"])
                self.assertEqual(answer, expected)
                # На macOS при возврате ICANON ядро ставит PENDIN до следующего ввода.
                # Проверяем обычное чтение строки после редактора и затем все параметры.
                os.write(master, b"ok\n")
                self.assertTrue(select.select([slave], [], [], 1)[0])
                self.assertEqual(os.read(slave, 10), b"ok\n")
                self.assertEqual(termios.tcgetattr(slave), initial)

    def test_discovery_does_not_walk_disk_or_offer_server_key_automatically(self):
        for name in ("github_mine", "github_mine.pub", "github_other", "github_other.pub",
                     "server", "server.pub", "known_hosts", "config", "github_key.old", "id_ed25519"):
            (self.keys / name).touch()
        external = self.home / "external-key"
        external.touch()
        sub = self.keys / "sub"
        sub.mkdir()
        (sub / "github_key").touch()
        profiles = {"other": {"key": "~/.ssh/github_other"}}
        with mock.patch.object(sync, "github_host_options", side_effect=[
                [], [("identityfile", str(external)), ("identityfile", "~/.ssh/id_ed25519")]]):
            preferred, files = sync.ssh_choices("mine", profiles)
        self.assertEqual(preferred[0], {"key": "~/.ssh/github_mine"})
        self.assertIn({"key": "~/external-key"}, preferred)
        self.assertIn({"key": "~/.ssh/server"}, files)
        self.assertNotIn({"key": "~/.ssh/server"}, preferred)
        self.assertEqual({p["key"] for p in files},
                         {"~/.ssh/github_mine", "~/.ssh/server", "~/.ssh/id_ed25519", "~/external-key"})

    def test_apple_keychain_is_enabled_for_one_explicit_key(self):
        path = self.keys / "github_key"
        path.touch()
        with mock.patch.object(sync.sys, "platform", "darwin"), mock.patch.object(sync, "verify_ssh_login"):
            connection = sync.connect_ssh("mine", {"key": "~/.ssh/github_key"})
        self.assertIn("UseKeychain=yes", connection.argv)
        self.assertIn("IdentitiesOnly=yes", connection.argv)
        self.assertEqual(connection.argv.count("-i"), 1)
        self.assertEqual(connection.argv[connection.argv.index("-i") + 1], path.as_posix())

    def test_auto_setup_checks_owner_and_saves_only_matching_profile(self):
        profiles = [{"key": "~/.ssh/wrong"}, {"key": "~/.ssh/mine"}]
        ok = sync.SSHConnection("mine", "github.com", ("ssh",))
        with mock.patch.object(sync, "ssh_choices", return_value=(profiles, profiles)), \
                mock.patch.object(sync, "menu", return_value="auto"), \
                mock.patch.object(sync, "connect_ssh", side_effect=[sync.SSHKeyError("wrong"), ok]):
            self.assertIs(sync.configure_ssh("mine"), ok)
        self.assertEqual(sync.account_data(), ({"mine"}, {"mine": profiles[1]}))

    def test_two_accounts_use_distinct_files_verified_by_greeting(self):
        first = self.keys / "github_key"
        second = self.keys / "github_second"
        first.touch()
        second.touch()
        checked = []

        def fake_ssh(args, **kwargs):
            self.assertEqual(args[0], "/fake/ssh")
            if "-G" in args:
                host = args[-1].removeprefix("git@")
                info = f"user git\nhostname {host}\nport 22\n"
                if host == "github.com":
                    info += f"identityfile {first}\nidentityfile {second}\n"
                return subprocess.CompletedProcess(args, 0, info, "")
            self.assertIn("-T", args)
            self.assertEqual(args[-1], "git@github.com")
            chosen = args[args.index("-i") + 1]
            checked.append(chosen)
            login = {first.as_posix(): "mine", second.as_posix(): "second"}[chosen]
            reply = f"Hi {login}! You've successfully authenticated, but GitHub does not provide shell access."
            return subprocess.CompletedProcess(args, 1, "", reply)

        # У двух разных логинов первоначально одинаковый путь. Чужое приветствие
        # не даёт доступа к проектам и не считается успешным входом.
        sync.write_config(sync.ACCOUNTS_PATH, {"owners": ["second"], "ssh": {"second": {"key": "~/.ssh/github_key"}}})
        with mock.patch.object(sync, "command", side_effect=fake_ssh), \
                mock.patch.object(sync, "menu", side_effect=["auto", "auto"]):
            self.assertEqual(sync.configure_ssh("second").owner, "second")
            self.assertEqual(sync.configure_ssh("mine").owner, "mine")
        self.assertEqual(checked, [first.as_posix(), second.as_posix(), first.as_posix()])
        self.assertIn("Ключ принадлежит mine, выбран second", self.output.getvalue())
        self.assertEqual(sync.account_data()[1], {
            "mine": {"key": "~/.ssh/github_key"}, "second": {"key": "~/.ssh/github_second"}})

    def test_windows_extended_key_codes(self):
        keyboard = mock.Mock()
        keyboard.getwch.side_effect = ["\xe0", "P", "\x00", "P", "\r", "a", "c", "\xe0", "K", "b", "\r"]
        with mock.patch.dict(sys.modules, {"msvcrt": keyboard}), \
                mock.patch.object(sys, "stdin", mock.Mock()), \
                mock.patch.object(sys, "stdout", mock.Mock()), \
                mock.patch.object(sync.os, "name", "nt"), \
                mock.patch.dict(sync.os.environ, {"TERM": "xterm"}):
            self.assertEqual(sync.prompt("Выбор", ["one", "two"]), "2")
            self.assertEqual(sync.prompt("Текст"), "abc")

    def test_auto_stops_on_network_failure_and_limits_attempts(self):
        profiles = [{"key": str(n)} for n in range(8)]
        for exc, count in [(sync.SyncError("host verification"), 1), (sync.SSHKeyError("wrong"), 3)]:
            with mock.patch.object(sync, "ssh_choices", return_value=(profiles, [])), \
                    mock.patch.object(sync, "connect_ssh", side_effect=exc) as connect:
                with self.assertRaises(sync.SyncError):
                    sync.auto_ssh("mine", {})
                self.assertEqual(connect.call_count, count)
        self.assertFalse(sync.ACCOUNTS_PATH.exists())

    def test_saved_login_failure_offers_recovery_only_in_interactive_mode(self):
        profile = {"key": "~/.ssh/example"}
        ok = sync.SSHConnection("mine", "github.com", ("ssh",))
        with mock.patch.object(sync, "account_data", return_value=({"mine"}, {"mine": profile})), \
                mock.patch.object(sync, "connect_ssh", side_effect=sync.SSHKeyError("publickey")), \
                mock.patch.object(sync, "configure_ssh", return_value=ok) as setup:
            self.assertIn("publickey", sync.start_ssh())
            setup.assert_not_called()
            self.assertIsNone(sync.SSH_ACTIVE)
            self.assertEqual(sync.start_ssh(interactive=True), "")
            self.assertIs(sync.SSH_ACTIVE, ok)
            setup.assert_called_once()

    def test_diagnostic_is_specific_and_does_not_echo_banner(self):
        conn = sync.SSHConnection("mine", "github.com", ("ssh", "-i", "fake"))
        for text, expected in [("Permission denied (publickey).", "publickey"),
                               ("Host key verification failed.", "Ключ сервера"),
                               ("Could not resolve hostname", "DNS"),
                               ("Connection timed out", "сеть"),
                               ("agent refused operation", "Агент")]:
            exc = sync.ssh_failure(255, "private-banner\n" + text, conn)
            self.assertIn(expected, str(exc))
            self.assertNotIn("private-banner", str(exc))


class SshExecutableTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()

    def select(self, executables, *, platform="win32", os_name="nt"):
        with mock.patch.object(sync, "os") as system, \
                mock.patch.object(sync.sys, "platform", platform), \
                mock.patch.object(sync.shutil, "which", side_effect=executables.get):
            system.name = os_name
            system.environ = {"SystemRoot": str(self.root)}
            return sync.ssh_executable()

    def test_windows_uses_native_openssh_before_git_on_path(self):
        native = self.root / "System32" / "OpenSSH" / "ssh.exe"
        native.parent.mkdir(parents=True)
        native.touch()
        self.assertEqual(self.select({"ssh": "git-ssh"}), str(native))

    def test_windows_without_native_openssh_uses_path(self):
        self.assertEqual(self.select({"ssh": "path-ssh"}), "path-ssh")

    def test_windows_without_ssh_on_path_uses_bundled_git_client(self):
        bundled = self.root / "Git" / "usr" / "bin" / "ssh.exe"
        bundled.parent.mkdir(parents=True)
        bundled.touch()
        git = self.root / "Git" / "cmd" / "git.exe"
        self.assertEqual(self.select({"git": str(git)}), str(bundled))

    def test_windows_without_any_client_returns_none(self):
        self.assertIsNone(self.select({}))

    def test_linux_still_uses_path(self):
        native = self.root / "System32" / "OpenSSH" / "ssh.exe"
        native.parent.mkdir(parents=True)
        native.touch()
        self.assertEqual(self.select({"ssh": "linux-ssh"}, platform="linux", os_name="posix"),
                         "linux-ssh")


class SshAliasTests(unittest.TestCase):
    def command_result(self, output):
        return subprocess.CompletedProcess(["ssh", "-G"], 0, output, "")

    def test_alias_is_resolved_to_github_without_connecting(self):
        with mock.patch.object(sync, "command", return_value=self.command_result(
                "host account-alias\nhostname github.com\nport 22\n")) as command:
            self.assertTrue(sync.ssh_github_host("account-alias"))
        args = command.call_args.args[0]
        self.assertEqual(args[0], sync.ssh_executable() or "ssh")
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
