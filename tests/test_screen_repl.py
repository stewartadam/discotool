# SPDX-FileCopyrightText: Copyright 2026 Neradoc, https://neradoc.me
# SPDX-License-Identifier: MIT

import unittest
from unittest import mock

from discotool import discotool as cli


class ScreenReplTests(unittest.TestCase):
	def setUp(self):
		self.original_conf = cli.conf.copy()
		self.addCleanup(self.restore_conf)

	def restore_conf(self):
		cli.conf.clear()
		cli.conf.update(self.original_conf)

	@mock.patch.object(cli, "echo")
	@mock.patch.object(cli.subprocess, "run")
	def test_screen_reuses_session_named_for_serial_port(self, run, echo):
		cli.conf["SERIALTOOL"] = cli.DEFAULT_UNIX_SERIAL_TOOLS["screen"]
		cli.conf["LINE_LENGTH"] = 0

		cli.connect_to_port(
			{"name": "Test Board"},
			"/dev/serial/by-id/usb-Adafruit_CircuitPython_123-if00",
		)

		run.assert_called_once_with(
			"screen -xRR -S discotool-usb-Adafruit_CircuitPython_123-if00 "
			"/dev/serial/by-id/usb-Adafruit_CircuitPython_123-if00 115200",
			shell=True,
		)


if __name__ == "__main__":
	unittest.main()
