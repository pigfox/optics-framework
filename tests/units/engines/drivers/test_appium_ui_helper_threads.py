import threading

import pytest

from optics_framework.engines.drivers.appium_UI_helper import UIHelper

LOGIN_SCREEN = (
    '<hierarchy rotation="0">'
    '<android.widget.Button text="Login" resource-id="com.app:id/login" bounds="[0,0][200,50]"/>'
    "</hierarchy>"
)
SETTINGS_SCREEN = (
    '<hierarchy rotation="0">'
    '<android.widget.TextView text="Settings" resource-id="com.app:id/title" bounds="[0,60][200,110]"/>'
    "</hierarchy>"
)


class _Driver:
    """Shows the login screen to the test's thread and the settings screen to any other thread."""

    def __init__(self) -> None:
        self.owner = threading.get_ident()

    def page_source(self) -> str:
        return LOGIN_SCREEN if threading.get_ident() == self.owner else SETTINGS_SCREEN


def _read_elsewhere(read) -> None:
    reader = threading.Thread(target=read)
    reader.start()
    reader.join()


def _helper_raced_after_each_read() -> UIHelper:
    """A helper on which another thread reads its own screen right after each read of the test's thread."""
    helper = UIHelper(_Driver())
    read = helper.get_page_source

    def read_then_race():
        result = read()
        _read_elsewhere(read)
        return result

    helper.get_page_source = read_then_race
    return helper


@pytest.mark.parametrize(
    "lookup, expected",
    [
        (lambda helper: helper.find_xpath('//*[@resource-id="com.app:id/login"]')[0], '//*[@resource-id="com.app:id/login"]'),
        (lambda helper: helper.get_locator_and_strategy("Login", strict=True)["locator"], "Login"),
        (lambda helper: helper.get_view_locator("text", "Login"), '//android.widget.Button[@resource-id="com.app:id/login" and @text="Login"]'),
        (lambda helper: helper.get_locator_and_strategy_using_index("Login", 0, strict=True)["locator"], "Login"),
        (lambda helper: helper.get_bounding_box_for_xpath('//*[@text="Login"]'), ((0, 0), (200, 50))),
    ],
    ids=["find_xpath", "get_locator_and_strategy", "get_view_locator", "using_index", "bounding_box"],
)
def test_a_lookup_searches_the_screen_its_own_thread_read(lookup, expected):
    assert lookup(_helper_raced_after_each_read()) == expected


def test_a_thread_that_has_not_read_sees_the_latest_read():
    helper = UIHelper(_Driver())
    _read_elsewhere(helper.get_page_source)

    assert helper.root.find(".//*").get("text") == "Settings"
