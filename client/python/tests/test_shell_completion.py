#
# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.
#

import io
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import argcomplete

from apache_polaris.cli.polaris_cli import PolarisCli


class TestShellCompletion(unittest.TestCase):
    def test_registration_scripts(self) -> None:
        with patch("apache_polaris.cli.polaris_cli.ApiClientBuilder") as builder:
            for shell in ("bash", "zsh", "fish", "powershell"):
                with (
                    self.subTest(shell=shell),
                    redirect_stdout(io.StringIO()) as output,
                ):
                    PolarisCli.execute(["completion", shell])
                    expected = argcomplete.shellcode(
                        ["polaris"], shell=shell, use_defaults=False
                    )
                    self.assertEqual(output.getvalue(), expected)
            builder.assert_not_called()

    def test_completion_help(self) -> None:
        with (
            redirect_stdout(io.StringIO()) as output,
            self.assertRaises(SystemExit) as status,
        ):
            PolarisCli.execute(["completion", "--help"])
        self.assertEqual(status.exception.code, 0)
        for shell in ("bash", "zsh", "fish", "powershell"):
            self.assertIn(f"polaris completion {shell}", output.getvalue())

    def test_invalid_shell(self) -> None:
        for args in (["completion"], ["completion", "unknown"]):
            with (
                self.subTest(args=args),
                redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit) as status,
            ):
                PolarisCli.execute(args)
            self.assertEqual(status.exception.code, 2)

    def test_completion(self) -> None:
        for line, expected in (
            ("polaris comp", ["completion"]),
            ("polaris completion p", ["powershell"]),
            ("polaris prin", ["principals", "principal-roles"]),
            ("polaris --profile tables catalogs cr", ["create"]),
            ("polaris privileges namespace gr", ["grant"]),
            (
                "polaris catalogs create demo --stor",
                ["--storage-type", "--storage-name"],
            ),
            ("polaris catalogs get --storage", []),
            ("polaris tables list --prof", ["--profile"]),
            ("polaris catalogs create --type e", ["external"]),
            ("polaris find --type t", ["table"]),
            ("polaris --access-token ", []),
            ("polaris catalogs create --property a=b --prop", ["--property"]),
        ):
            with self.subTest(line=line):
                self.assertCountEqual(self.complete(line, "bash").split(), expected)

    def test_storage_type_completion(self) -> None:
        for shell in ("bash", "zsh", "fish", "powershell"):
            with self.subTest(shell=shell):
                result = self.complete(
                    "polaris catalogs create --storage-type s", shell
                )
                # Zsh appends the option description after a colon.
                self.assertEqual(result.partition(":")[0], "s3")

    def complete(self, line: str, shell: str) -> str:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "completions"
            result = subprocess.run(
                [sys.executable, "-m", "apache_polaris.cli"],
                env={
                    **os.environ,
                    "_ARGCOMPLETE": "1",
                    "_ARGCOMPLETE_SHELL": shell,
                    "_ARGCOMPLETE_SUPPRESS_SPACE": "1",
                    "_ARGCOMPLETE_STDOUT_FILENAME": str(output),
                    "COMP_LINE": line,
                    "COMP_POINT": str(len(line)),
                },
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(result.stdout, "")
            return output.read_text().strip()
