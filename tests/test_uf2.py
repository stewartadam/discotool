# SPDX-FileCopyrightText: Copyright 2026 Neradoc, https://neradoc.me
# SPDX-License-Identifier: MIT

import unittest
from unittest import mock

from click.testing import CliRunner

from discotool import discotool


class ReplPortTests(unittest.TestCase):
	def test_prefers_repl_port(self):
		device = {
			"ports": [
				{"dev": "/dev/data", "iface": "CircuitPython CDC2 "},
				{"dev": "/dev/repl", "iface": "CircuitPython CDC "},
			],
		}

		self.assertEqual(discotool.get_repl_port(device), "/dev/repl")

	def test_falls_back_to_first_unidentified_port(self):
		device = {
			"ports": [
				{"dev": "/dev/ttyACM0", "iface": ""},
			],
		}

		self.assertEqual(discotool.get_repl_port(device), "/dev/ttyACM0")

	def test_returns_none_without_ports(self):
		self.assertIsNone(discotool.get_repl_port({"ports": []}))


class Uf2CommandTests(unittest.TestCase):
	@mock.patch.object(discotool.serial, "Serial")
	def test_uses_1200_baud_touch(self, serial):
		connection = serial.return_value

		discotool.reset_to_uf2("/dev/board")

		serial.assert_called_once_with("/dev/board", 1200)
		connection.close.assert_called_once_with()

	@mock.patch.object(discotool, "setup_command_tools")
	@mock.patch.object(discotool.usbinfos, "get_devices_list")
	@mock.patch.object(discotool, "reset_to_uf2")
	def test_resets_all_selected_devices(self, reset_to_uf2,
			get_devices_list, setup_command_tools):
		get_devices_list.return_value = ([
			{
				"name": "Board One",
				"serial_num": "one",
				"ports": [{"dev": "/dev/one", "iface": "CircuitPython CDC"}],
				"volumes": [],
			},
			{
				"name": "Board Two",
				"serial_num": "two",
				"ports": [{"dev": "/dev/two", "iface": "CircuitPython CDC"}],
				"volumes": [],
			},
		], [])

		result = CliRunner().invoke(discotool.main, ["uf2"])

		self.assertEqual(result.exit_code, 0, result.output)
		self.assertEqual(
			reset_to_uf2.call_args_list,
			[mock.call("/dev/one"), mock.call("/dev/two")],
		)

	@mock.patch.object(discotool, "setup_command_tools")
	@mock.patch.object(discotool.usbinfos, "get_devices_list")
	@mock.patch.object(discotool, "reset_to_uf2")
	def test_reports_devices_without_serial_ports(self, reset_to_uf2,
			get_devices_list, setup_command_tools):
		get_devices_list.return_value = ([
			{
				"name": "No Serial",
				"serial_num": "none",
				"ports": [],
				"volumes": [],
			},
		], [])

		result = CliRunner().invoke(discotool.main, ["uf2"])

		self.assertEqual(result.exit_code, 1, result.output)
		self.assertIn("No serial port found (No Serial).", result.output)
		self.assertIn("Failed to reset 1 device(s)", result.output)
		reset_to_uf2.assert_not_called()

	@mock.patch.object(discotool, "setup_command_tools")
	@mock.patch.object(discotool.usbinfos, "get_devices_list")
	@mock.patch.object(discotool, "reset_to_uf2")
	def test_continues_after_a_device_fails(self, reset_to_uf2,
			get_devices_list, setup_command_tools):
		get_devices_list.return_value = ([
			{
				"name": "Broken Board",
				"serial_num": "broken",
				"ports": [{"dev": "/dev/broken", "iface": ""}],
				"volumes": [],
			},
			{
				"name": "Working Board",
				"serial_num": "working",
				"ports": [{"dev": "/dev/working", "iface": ""}],
				"volumes": [],
			},
		], [])
		reset_to_uf2.side_effect = [
			discotool.serial.SerialException("port busy"),
			None,
		]

		result = CliRunner().invoke(discotool.main, ["uf2"])

		self.assertEqual(result.exit_code, 1, result.output)
		self.assertEqual(
			reset_to_uf2.call_args_list,
			[mock.call("/dev/broken"), mock.call("/dev/working")],
		)
		self.assertIn("Could not reset Broken Board", result.output)


if __name__ == "__main__":
	unittest.main()
