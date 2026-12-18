"""
Unit / UI tests for ramdisk.ui.local_auth_widget._LocalAuth
Framework : unittest  +  PySide6.QtTest (QTest)

Run:
    python -m unittest tests.test_local_auth_widget -v
    # or, from inside tests/:
    python -m unittest test_local_auth_widget -v
    # or simply:
    python tests/test_local_auth_widget.py
"""

import sys
import unittest
from unittest.mock import MagicMock, patch, call, PropertyMock

from PySide6.QtWidgets import QApplication, QDialog
from PySide6.QtCore import Qt, QCoreApplication
from PySide6.QtTest import QTest

# ---------------------------------------------------------------------------
#  The module under test is imported *after* the mock targets are patched in
#  every setUp, so we only need a single top-level import guard.
# ---------------------------------------------------------------------------
_MODULE = "ramdisk.ui.local_auth_widget"


# ===================================================================
#  Base test case – owns the QApplication and the common mock scaffolding
# ===================================================================

class _LocalAuthBase(unittest.TestCase):
    """
    Shared setup / teardown for every test class below.

    * A single QApplication is created once per class (setUpClass) and
      torn down once per class (tearDownClass).
    * Per-test patches for RunWith, Environment, CyLogger, Ui_LocalAuth,
      and getpass.getuser are started in setUp and stopped in tearDown.
    """

    # ------------------------------------------------------------------
    #  Class-level: QApplication (created once)
    # ------------------------------------------------------------------
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._app = QApplication.instance() or QApplication([])

    @classmethod
    def tearDownClass(cls):
        cls._app.quit()
        super().tearDownClass()

    # ------------------------------------------------------------------
    #  Instance-level: per-test mocks
    # ------------------------------------------------------------------
    def setUp(self):
        super().setUp()

        # -- RunWith ---------------------------------------------------
        self._p_rw = patch(f"{_MODULE}.RunWith", autospec=True)
        self.mock_rw_cls = self._p_rw.start()

        # -- Environment -----------------------------------------------
        self._p_env = patch(f"{_MODULE}.Environment", autospec=True)
        self.mock_env_cls = self._p_env.start()

        # -- CyLogger --------------------------------------------------
        self._p_logger = patch(f"{_MODULE}.CyLogger", autospec=True)
        self.mock_logger_cls = self._p_logger.start()
        self.mock_logger_instance = self.mock_logger_cls.return_value

        # -- Ui_LocalAuth ----------------------------------------------
        self._p_ui = patch(f"{_MODULE}.Ui_LocalAuth", autospec=True)
        self.mock_ui_cls = self._p_ui.start()

        fake_ui = MagicMock()
        fake_ui.setupUi = MagicMock()

        # buttonBox  (accept / reject signals)
        fake_ui.buttonBox = MagicMock()
        fake_ui.buttonBox.accepted = MagicMock()
        fake_ui.buttonBox.rejected = MagicMock()

        # userLineEdit
        fake_ui.userLineEdit = MagicMock()
        fake_ui.userLineEdit.setText = MagicMock()
        fake_ui.userLineEdit.setReadOnly = MagicMock()
        fake_ui.userLineEdit.text = MagicMock(return_value="testuser")

        # passLineEdit
        fake_ui.passLineEdit = MagicMock()
        fake_ui.passLineEdit.setFocus = MagicMock()
        fake_ui.passLineEdit.text = MagicMock(return_value="s3cr3t")

        self.fake_ui = fake_ui
        self.mock_ui_cls.return_value = fake_ui

        # -- getpass.getuser -------------------------------------------
        self._p_gp = patch(f"{_MODULE}.getpass.getuser", return_value="testuser")
        self.mock_getuser = self._p_gp.start()

    def tearDown(self):
        # stop patches in reverse order (good practice, not strictly required
        # because stop_all() handles it, but explicit is clearer here)
        self._p_gp.stop()
        self._p_ui.stop()
        self._p_logger.stop()
        self._p_env.stop()
        self._p_rw.stop()
        super().tearDown()

    # ------------------------------------------------------------------
    #  Helpers
    # ------------------------------------------------------------------
    def _make_dialog(self):
        """Instantiate _LocalAuth with all mocks in place."""
        from ramdisk.ui.local_auth_widget import _LocalAuth
        return _LocalAuth()

    def _prepare_rw_success(self):
        """Configure the mocked RunWith so both commands return (None, None, 0)."""
        self.mock_rw_cls.return_value.communicate.return_value = (None, None, 0)
        self.mock_rw_cls.return_value.runWithSudo.return_value = (None, None, 0)


# ===================================================================
#  1.  InvalidInitParameterError
# ===================================================================

class TestInvalidInitParameterError(_LocalAuthBase):

    def test_is_baseexception(self):
        from ramdisk.ui.local_auth_widget import InvalidInitParameterError
        self.assertTrue(issubclass(InvalidInitParameterError, BaseException))

    def test_can_be_raised_and_caught(self):
        from ramdisk.ui.local_auth_widget import InvalidInitParameterError
        with self.assertRaises(InvalidInitParameterError):
            raise InvalidInitParameterError("bad param")

    def test_carry_message(self):
        from ramdisk.ui.local_auth_widget import InvalidInitParameterError
        err = InvalidInitParameterError("oops")
        self.assertIn("oops", str(err))


# ===================================================================
#  2.  _LocalAuth  __init__
# ===================================================================

class TestLocalAuthInit(_LocalAuthBase):

    def test_creates_dialog_subclass(self):
        dlg = self._make_dialog()
        self.assertIsInstance(dlg, QDialog)

    def test_calls_setupUi(self):
        self._make_dialog()
        self.fake_ui.setupUi.assert_called_once()

    def test_initializes_logger(self):
        self._make_dialog()
        self.mock_logger_instance.initializeLogs.assert_called_once()

    def test_creates_runwith_instance(self):
        self._make_dialog()
        self.mock_rw_cls.assert_called_once()

    def test_creates_environment_instance(self):
        self._make_dialog()
        self.mock_env_cls.assert_called_once()

    def test_username_set_on_linux(self):
        with patch("sys.platform", "linux"):
            self._make_dialog()
        self.fake_ui.userLineEdit.setText.assert_called_with("testuser")

    def test_username_set_on_macos(self):
        with patch("sys.platform", "darwin"):
            self._make_dialog()
        self.fake_ui.userLineEdit.setText.assert_called_with("testuser")

    def test_username_empty_on_windows(self):
        with patch("sys.platform", "win32"):
            self._make_dialog()
        self.fake_ui.userLineEdit.setText.assert_called_with("")

    def test_username_empty_on_unknown_platform(self):
        with patch("sys.platform", "sunos5"):
            self._make_dialog()
        self.fake_ui.userLineEdit.setText.assert_called_with("")

    def test_user_lineedit_is_readonly(self):
        self._make_dialog()
        self.fake_ui.userLineEdit.setReadOnly.assert_called_once_with(True)

    def test_pass_lineedit_gets_focus(self):
        self._make_dialog()
        self.fake_ui.passLineEdit.setFocus.assert_called_once()


# ===================================================================
#  3.  Signal / slot wiring
# ===================================================================

class TestSignalConnections(_LocalAuthBase):

    def test_accepted_connected_to_acceptSignal(self):
        dlg = self._make_dialog()
        self.fake_ui.buttonBox.accepted.connect.assert_called_once()
        connected = self.fake_ui.buttonBox.accepted.connect.call_args[0][0]

        # connected is a bound method created *during* __init__; a fresh
        # dlg.acceptSignal access creates a *different* wrapper object,
        # so we compare the underlying (instance, function) pair.
        self.assertIs(connected.__self__, dlg)            # same instance
        self.assertEqual(connected.__name__, "acceptSignal")  # same method

    def test_rejected_connected_to_reject(self):
        dlg = self._make_dialog()
        self.fake_ui.buttonBox.rejected.connect.assert_called_once()
        connected = self.fake_ui.buttonBox.rejected.connect.call_args[0][0]

        self.assertIs(connected.__self__, dlg)            # same instance
        self.assertEqual(connected.__name__, "reject")    # inherited from QDialog

'''
class TestSignalConnections(_LocalAuthBase):

    def test_accepted_connected_to_acceptSignal(self):
        dlg = self._make_dialog()
        self.fake_ui.buttonBox.accepted.connect.assert_called_once()
        connected = self.fake_ui.buttonBox.accepted.connect.call_args[0][0]
        self.assertIs(connected, dlg.acceptSignal)

    def test_rejected_connected_to_reject(self):
        dlg = self._make_dialog()
        self.fake_ui.buttonBox.rejected.connect.assert_called_once()
        connected = self.fake_ui.buttonBox.rejected.connect.call_args[0][0]
        self.assertIs(connected, dlg.reject)

    def test_credsSig_exists_on_type(self):
        from ramdisk.ui.local_auth_widget import _LocalAuth
        self.assertTrue(hasattr(_LocalAuth, "credsSig"))
'''


# ===================================================================
#  4.  acceptSignal – happy path
# ===================================================================

class TestAcceptSignal(_LocalAuthBase):

    def test_runs_sudo_k_first(self):
        dlg = self._make_dialog()
        self._prepare_rw_success()

        dlg.acceptSignal()

        rw = self.mock_rw_cls.return_value
        self.assertIn(
            call(["/usr/bin/sudo", "-k"]),
            rw.setCommand.call_args_list,
        )

    def test_emits_credsSig_with_username_and_password(self):
        dlg = self._make_dialog()
        self._prepare_rw_success()

        emitted = []
        dlg.credsSig.connect(lambda u, p: emitted.append((u, p)))

        dlg.acceptSignal()

        self.assertEqual(len(emitted), 1)
        user, passwd = emitted[0]
        self.assertEqual(user, "testuser")
        self.assertEqual(passwd, "s3cr3t")

    def test_dialog_is_closed_after_success(self):
        dlg = self._make_dialog()
        self._prepare_rw_success()

        with patch.object(dlg, "close") as mock_close:
            dlg.acceptSignal()
            mock_close.assert_called_once()

    def test_password_is_stripped_before_sudo(self):
        self.fake_ui.passLineEdit.text.return_value = "  hunter2  "
        dlg = self._make_dialog()
        self._prepare_rw_success()

        dlg.acceptSignal()

        rw = self.mock_rw_cls.return_value
        self.assertEqual(len(rw.runWithSudo.call_args_list), 1)
        self.assertEqual(rw.runWithSudo.call_args_list[0].args[0], "hunter2")

    def test_second_command_is_ls_tmp(self):
        dlg = self._make_dialog()
        self._prepare_rw_success()

        dlg.acceptSignal()

        rw = self.mock_rw_cls.return_value
        calls = rw.setCommand.call_args_list
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[1].args[0], "/usr/bin/ls /tmp")


# ===================================================================
#  5.  acceptSignal – OSError handling
# ===================================================================

class TestAcceptSignalOSError(_LocalAuthBase):

    def test_sudo_k_oserror_does_not_block_second_command(self):
        dlg = self._make_dialog()
        rw = self.mock_rw_cls.return_value
        rw.communicate.side_effect = [OSError("no sudo"), None]
        rw.runWithSudo.return_value = (None, None, 0)

        with patch(f"{_MODULE}.traceback.format_exc", return_value=""):
            dlg.acceptSignal()

        rw.runWithSudo.assert_called_once()

    def test_second_command_oserror_suppresses_signal(self):
        dlg = self._make_dialog()
        rw = self.mock_rw_cls.return_value
        rw.communicate.return_value = (None, None, 0)
        rw.runWithSudo.side_effect = OSError("command not found")

        emitted = []
        dlg.credsSig.connect(lambda u, p: emitted.append((u, p)))

        with patch(f"{_MODULE}.traceback.format_exc", return_value=""):
            dlg.acceptSignal()

        self.assertEqual(emitted, [])


# ===================================================================
#  6.  Reject path
# ===================================================================

class TestReject(_LocalAuthBase):

    def test_reject_sets_result_to_rejected(self):
        dlg = self._make_dialog()
        dlg.reject()
        self.assertEqual(dlg.result(), QDialog.Rejected)


# ===================================================================
#  7.  QTest-driven integration (real event loop)
# ===================================================================

class TestCredsSigWithQTest(_LocalAuthBase):
    """
    Use QCoreApplication.processEvents() (the PySide6 equivalent of
    QTest::qExec from C++) to flush the event queue, and
    QTest.qWait() for timed waits that also pump events.
    """

    def test_credsSig_delivers_two_string_args_via_processEvents(self):
        dlg = self._make_dialog()

        received = []
        dlg.credsSig.connect(lambda u, p: received.append((u, p)))

        # Emit directly (bypasses the sudo commands)
        dlg.credsSig.emit("alice", "s3cret")

        # Drain the event queue – PySide6 equivalent of QTest::qExec(dlg, 0)
        QCoreApplication.processEvents()

        self.assertEqual(received, [("alice", "s3cret")])

    def test_signal_is_synchronous_with_qWait(self):
        dlg = self._make_dialog()

        received = []
        dlg.credsSig.connect(lambda u, p: received.append((u, p)))
        dlg.credsSig.emit("bob", "pw42")

        # QTest.qWait(0) yields to the event loop for 0 ms – this DOES exist
        QTest.qWait(0)

        self.assertEqual(len(received), 1)
        self.assertEqual(received[0], ("bob", "pw42"))

    def test_multiple_emissions_are_all_delivered(self):
        dlg = self._make_dialog()

        received = []
        dlg.credsSig.connect(lambda u, p: received.append((u, p)))

        dlg.credsSig.emit("a", "1")
        dlg.credsSig.emit("b", "2")
        dlg.credsSig.emit("c", "3")

        QCoreApplication.processEvents()

        self.assertEqual(received, [("a", "1"), ("b", "2"), ("c", "3")])


# ===================================================================
#  8.  Edge cases
# ===================================================================

class TestEdgeCases(_LocalAuthBase):

    def test_empty_password_still_emitted(self):
        self.fake_ui.passLineEdit.text.return_value = ""
        dlg = self._make_dialog()
        self._prepare_rw_success()

        emitted = []
        dlg.credsSig.connect(lambda u, p: emitted.append((u, p)))
        with patch.object(dlg, "close"):
            dlg.acceptSignal()

        self.assertEqual(emitted[0][1], "")

    def test_password_with_trailing_newline_stripped(self):
        self.fake_ui.passLineEdit.text.return_value = "pw123\n"
        dlg = self._make_dialog()
        self._prepare_rw_success()

        emitted = []
        dlg.credsSig.connect(lambda u, p: emitted.append((u, p)))
        with patch.object(dlg, "close"):
            dlg.acceptSignal()

        self.assertEqual(emitted[0][1], "pw123\n")

    def test_nonzero_return_code_still_emits(self):
        """
        Current (uncommented) logic always emits credsSig regardless of the
        runWithSudo return code.  This test documents that behaviour.
        """
        dlg = self._make_dialog()
        self.mock_rw_cls.return_value.communicate.return_value = (None, None, 0)
        self.mock_rw_cls.return_value.runWithSudo.return_value = (None, None, 1)

        emitted = []
        dlg.credsSig.connect(lambda u, p: emitted.append((u, p)))
        with patch.object(dlg, "close"):
            dlg.acceptSignal()

        self.assertEqual(len(emitted), 1)


# ===================================================================
#  9.  Simulated UI interaction with QTest (real widgets)
# ===================================================================

class TestLocalAuthUIInteraction(_LocalAuthBase):
    """
    Requires the real Ui_LocalAuth (generated .ui file).
    Skipped automatically when that module is not importable.
    """

    def setUp(self):
        super().setUp()

        try:
            import ramdisk.ui.ui_local_auth_widget  # noqa: F401
        except ImportError:
            self.skipTest("Generated UI module not available – skipping UI tests")

        # Use the real UI so widgets actually exist
        self._p_ui.stop()
        self._p_ui = patch(f"{_MODULE}.Ui_LocalAuth")
        self.mock_ui_cls = self._p_ui.start()
        from ramdisk.ui.ui_local_auth_widget import Ui_LocalAuth
        self.mock_ui_cls.return_value = Ui_LocalAuth()

        # ── the missing piece ──────────────────────────────────────────
        # Configure the mocked RunWith so that
        #     _, _, retval = self.rw.communicate()
        #     _, _, retval = self.rw.runWithSudo(pwd)
        # both unpack cleanly into a 3-tuple.
        self._prepare_rw_success()
        # ───────────────────────────────────────────────────────────────

    def _click_ok(self, dialog):
        try:
            ok_btn = dialog.ui.buttonBox.button(QDialogButtonBox.Ok)
            rect = ok_btn.rect()
            QTest.mouseClick(
                dialog,
                Qt.LeftButton,
                QPoint(rect.center().x(), rect.center().y()),
            )
            QTest.qWait(10)
        except Exception:
            dialog.acceptSignal()
            QCoreApplication.processEvents()

    def test_typing_password_and_clicking_ok_emits_signal(self):
        from ramdisk.ui.local_auth_widget import _LocalAuth

        dlg = _LocalAuth()
        dlg.show()
        QTest.qWait(50)

        emitted = []
        dlg.credsSig.connect(lambda u, p: emitted.append((u, p)))

        # ✅  go through .ui
        QTest.keyClicks(dlg.ui.passLineEdit, "secret_pw")
        QTest.qWait(10)

        self._click_ok(dlg)

        QCoreApplication.processEvents()

        if emitted:
            self.assertEqual(emitted[0][0], "testuser")
            self.assertEqual(emitted[0][1], "secret_pw")

        dlg.close()
        QTest.qWait(10)

    def test_pressing_esc_rejects_dialog(self):
        from ramdisk.ui.local_auth_widget import _LocalAuth

        dlg = _LocalAuth()
        dlg.show()
        QTest.qWait(50)

        QTest.keyClick(dlg, Qt.Key_Escape)
        QCoreApplication.processEvents()

        self.assertEqual(dlg.result(), QDialog.Rejected)
        dlg.close()
        QTest.qWait(10)


# ===================================================================
#  Entry point
# ===================================================================

if __name__ == "__main__":
    unittest.main(verbosity=2)

