"""What the tests of Studio share: the application, and the guard against dialogs.

Studio is imported by the fixtures and not at the top: without Qt every file of
this folder skips itself, and this one has to load all the same.
"""

from __future__ import annotations

import sys

import pytest


@pytest.fixture(scope="module")
def qapp():
    """The application of the whole run, put in the language that is set for each file."""
    from lfs_telemetry.studio.app import create_app

    return create_app([sys.argv[0]])


@pytest.fixture
def no_unanswered_dialogs(monkeypatch):
    """An unexpected modal dialog fails the test instead of hanging the run."""
    from tests.studio._workbook_fixtures import forbid_modal_dialogs

    opened = forbid_modal_dialogs(monkeypatch)
    yield
    assert opened == []
