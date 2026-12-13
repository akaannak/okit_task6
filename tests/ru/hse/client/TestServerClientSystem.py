import os
import time
from pathlib import Path
from subprocess import PIPE, STDOUT, Popen, TimeoutExpired
from uuid import uuid4

import pytest

from ru.hse.client.Client import Client


LOCAL_SERVER_URL = "http://localhost:7000"


def _wait_for_server(process: Popen, log_path: Path, timeout_s: float = 12.0) -> None:
    deadline = time.monotonic() + timeout_s
    ready_line = f"Server is running on {LOCAL_SERVER_URL}"
    while process.poll() is None and time.monotonic() < deadline:
        if (
            ready_line
            in log_path.read_text(encoding="utf-8", errors="replace").splitlines()
        ):
            return
        time.sleep(0.1)

    log = log_path.read_text(encoding="utf-8", errors="replace")
    raise RuntimeError(f"Server did not become ready at {LOCAL_SERVER_URL}\n{log}")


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
                _wait_for_server(process, log_path)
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
        self.client = Client(os.getenv("SERVER_URL", LOCAL_SERVER_URL), None)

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
