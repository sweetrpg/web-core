# -*- coding: utf-8 -*-
__author__ = "Paul Schifferer <dm@sweetrpg.com>"
"""test_populate_session.py
populate_session ignores identity headers and keeps request values out of logs.
"""

import logging

import pytest
from flask import Flask, session

from sweetrpg_web_core import constants
from sweetrpg_web_core.helpers.context import populate_session

app = Flask(__name__)
app.config["SECRET_KEY"] = "test"

HEADERS = {
    "X-Forwarded-User": "sentinel-user",
    "X-Forwarded-Email": "sentinel@example.invalid",
    "X-Forwarded-Access-Token": "sentinel-token",
    "Authorization": "sentinel-authorization",
    "Cookie": "other=sentinel-cookie; sweetrpg-auth=sentinel-userinfo",
}


def test_identity_headers_do_not_change_the_session():
    with app.test_request_context(headers={k: v for k, v in HEADERS.items() if k != "Cookie"}):
        session["seeded"] = "kept"

        populate_session()

        assert dict(session) == {"seeded": "kept"}


def test_existing_identity_is_not_overwritten():
    with app.test_request_context(headers=HEADERS):
        session[constants.SESSION_EMAIL] = "stored@example.invalid"
        session[constants.SESSION_USER_ID] = "stored-user"

        populate_session()

        assert session[constants.SESSION_EMAIL] == "stored@example.invalid"
        assert session[constants.SESSION_USER_ID] == "stored-user"


@pytest.mark.parametrize(
    "value",
    [
        "sentinel-user",
        "sentinel@example.invalid",
        "sentinel-token",
        "sentinel-authorization",
        "sentinel-cookie",
        "sentinel-userinfo",
        "sentinel-arg",
        "sentinel-session",
    ],
)
def test_request_values_are_not_logged(caplog, capsys, value):
    caplog.set_level(logging.DEBUG)
    with app.test_request_context(headers=HEADERS, query_string={"q": "sentinel-arg"}):
        session["seeded"] = "sentinel-session"

        populate_session()

    captured = capsys.readouterr()
    assert value not in captured.out + captured.err + caplog.text
