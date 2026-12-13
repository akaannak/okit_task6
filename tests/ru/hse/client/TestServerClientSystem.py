import os
import time
import socket
import pytest
from subprocess import PIPE, STDOUT, Popen, TimeoutExpired
from pathlib import Path
from uuid import uuid4

from ru.hse.client.Client import Client


def _wait_port(host: str, port: int, timeout_s: float = 10.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.3):
                return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"Server did not start on {host}:{port} within {timeout_s}s")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self, tmp_path_factory):
        server_url = os.getenv("SERVER_URL")
        if server_url:
            yield "external-server"
            return

        project_root = Path(__file__).resolve().parents[4]
        jar_path = project_root / "server" / "HomeTask04Java.jar"
        run_dir = tmp_path_factory.mktemp("java-server")
        log_path = run_dir / "server.log"

        with log_path.open("w") as log:
            process = Popen(
                ["java", "-jar", str(jar_path)],
                cwd=run_dir,
                stdin=PIPE,
                stdout=log,
                stderr=STDOUT,
                text=True,
            )
            try:
                try:
                    _wait_port("127.0.0.1", 7000, timeout_s=12)
                except RuntimeError as error:
                    raise RuntimeError(
                        f"{error}\n{log_path.read_text(errors='replace')}"
                    ) from error
                yield "local-server"
            finally:
                try:
                    process.communicate("stop\n", timeout=5)
                except TimeoutExpired:
                    process.terminate()
                    try:
                        process.wait(timeout=3)
                    except TimeoutExpired:
                        process.kill()
                        process.wait()

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://localhost:7000"), None)

    def test_client_register_success(self):
        login = f"register_{uuid4().hex}"

        account = self.client.register(login, "somePassword")

        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)

    def test_client_login_success(self):
        login = f"relogin_{uuid4().hex}"
        account = self.client.register(login, "somePassword")
        self.client.logout(account)

        account = self.client.login(login, "somePassword")

        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)
