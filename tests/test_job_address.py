"""The scheduled-job address (/run_accumulator) runs only for a caller that sends the secret."""

import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Invented values, only so the config file loads. No database is opened by these tests.
ENV = {
    "MYSQL_HOST": "127.0.0.1", "MYSQL_USERNAME": "test", "MYSQL_PASSWORD": "test",
    "MYSQL_DB_NAME": "test", "CLIENT_ID_ACC": "", "CLIENT_SECRET_ACC": "", "USERNAME_ACC": "",
    "SEARCH_TERM_ACC": "", "SLEEP_TIME_ACC": "180", "NUM_COMMENTS_ACC": "50", "DROPBOX_API_KEY": "",
}


class JobAddressTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls._cwd = os.getcwd()
        os.chdir(ROOT)
        sys.path.insert(0, ROOT)
        with mock.patch.dict(os.environ, ENV):
            os.environ.pop("RETIRED_NOTICE", None)
            import flask_app
        cls.flask_app = flask_app

    @classmethod
    def tearDownClass(cls):
        os.chdir(cls._cwd)

    def post(self, secret, header):
        """POST to the job address with CRON_SECRET set to `secret` (None leaves it unset)."""
        env = {} if secret is None else {"CRON_SECRET": secret}
        step = mock.Mock(return_value={"exceptions": 0, "cnt": 1})
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(self.flask_app, "manager", return_value=mock.Mock(accumulator_step=step)):
            if secret is None:
                os.environ.pop("CRON_SECRET", None)
            headers = {} if header is None else {"Authorization": header}
            reply = self.flask_app.app.test_client().post(
                "/run_accumulator", json={"num_comments_to_check": 1}, headers=headers)
        return reply.status_code, step.call_count

    def test_no_secret_refuses_the_word_none(self):
        self.assertEqual(self.post(None, "Bearer None"), (401, 0))

    def test_empty_secret_refuses_a_bare_bearer(self):
        self.assertEqual(self.post("", "Bearer "), (401, 0))

    def test_a_wrong_secret_is_refused(self):
        self.assertEqual(self.post("first-value", "Bearer first-valuf"), (401, 0))

    def test_a_missing_header_is_refused(self):
        self.assertEqual(self.post("first-value", None), (401, 0))

    def test_the_right_secret_runs_the_job(self):
        self.assertEqual(self.post("first-value", "Bearer first-value"), (200, 1))


if __name__ == "__main__":
    unittest.main()
