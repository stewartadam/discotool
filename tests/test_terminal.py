# SPDX-FileCopyrightText: Copyright 2026 Neradoc, https://neradoc.me
# SPDX-License-Identifier: MIT

import os
import unittest
from unittest import mock

from discotool import discotool


class ConnectToPortTests(unittest.TestCase):
	def setUp(self):
		self.original_serialtool = discotool.conf["SERIALTOOL"]
		self.original_line_length = discotool.conf["LINE_LENGTH"]
		discotool.conf["SERIALTOOL"] = "screen {port} 115200"
		discotool.conf["LINE_LENGTH"] = 0

	def tearDown(self):
		discotool.conf["SERIALTOOL"] = self.original_serialtool
		discotool.conf["LINE_LENGTH"] = self.original_line_length

	def test_restores_terminal_after_serial_tool_exits(self):
		terminal = mock.Mock()
		terminal.TCSADRAIN = object()
		settings = ["original settings"]
		terminal.tcgetattr.return_value = settings
		stdin = mock.Mock()
		stdin.fileno.return_value = 42

		with mock.patch.object(discotool, "termios", terminal), \
				mock.patch.object(discotool.sys, "stdin", stdin), \
				mock.patch.object(discotool.subprocess, "run") as run:
			discotool.connect_to_port({"name": "Test board"}, "/dev/tty.test")

		run.assert_called_once_with("screen /dev/tty.test 115200", shell=True)
		terminal.tcgetattr.assert_called_once_with(42)
		terminal.tcsetattr.assert_called_once_with(
			42, terminal.TCSADRAIN, settings
		)

	@unittest.skipIf(discotool.termios is None, "termios is unavailable")
	def test_restores_actual_terminal_echo_setting(self):
		master_fd, slave_fd = os.openpty()
		original_settings = discotool.termios.tcgetattr(slave_fd)
		stdin = mock.Mock()
		stdin.fileno.return_value = slave_fd

		def disable_echo(*args, **kwargs):
			settings = discotool.termios.tcgetattr(slave_fd)
			settings[3] &= ~discotool.termios.ECHO
			discotool.termios.tcsetattr(
				slave_fd, discotool.termios.TCSANOW, settings
			)

		try:
			with mock.patch.object(discotool.sys, "stdin", stdin), \
					mock.patch.object(
						discotool.subprocess, "run", side_effect=disable_echo
					):
				discotool.connect_to_port(
					{"name": "Test board"}, "/dev/tty.test"
				)

			restored_settings = discotool.termios.tcgetattr(slave_fd)
			self.assertEqual(
				restored_settings[3] & discotool.termios.ECHO,
				original_settings[3] & discotool.termios.ECHO,
			)
		finally:
			os.close(master_fd)
			os.close(slave_fd)

	def test_restores_terminal_when_serial_tool_raises(self):
		terminal = mock.Mock()
		terminal.TCSADRAIN = object()
		settings = ["original settings"]
		terminal.tcgetattr.return_value = settings
		stdin = mock.Mock()
		stdin.fileno.return_value = 42

		with mock.patch.object(discotool, "termios", terminal), \
				mock.patch.object(discotool.sys, "stdin", stdin), \
				mock.patch.object(
					discotool.subprocess,
					"run",
					side_effect=KeyboardInterrupt,
				):
			with self.assertRaises(KeyboardInterrupt):
				discotool.connect_to_port(
					{"name": "Test board"}, "/dev/tty.test"
				)

		terminal.tcsetattr.assert_called_once_with(
			42, terminal.TCSADRAIN, settings
		)

	def test_ignores_stdin_without_terminal_settings(self):
		terminal = mock.Mock()
		terminal.error = OSError
		terminal.tcgetattr.side_effect = OSError
		stdin = mock.Mock()
		stdin.fileno.return_value = 42

		with mock.patch.object(discotool, "termios", terminal), \
				mock.patch.object(discotool.sys, "stdin", stdin), \
				mock.patch.object(discotool.subprocess, "run") as run:
			discotool.connect_to_port({"name": "Test board"}, "/dev/tty.test")

		run.assert_called_once()
		terminal.tcsetattr.assert_not_called()


if __name__ == "__main__":
	unittest.main()
