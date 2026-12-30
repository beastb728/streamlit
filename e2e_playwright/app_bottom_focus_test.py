# Copyright (c) Streamlit Inc. (2018-2022) Snowflake Inc. (2022-2026)
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.


"""Focused widgets must not end up under the sticky bottom container."""

from __future__ import annotations

from playwright.sync_api import FloatRect, Locator, Page, expect

from e2e_playwright.conftest import wait_until

# Bounding boxes can land on fractional pixels.
SUBPIXEL_TOLERANCE = 1


def _box(locator: Locator) -> FloatRect:
    box = locator.bounding_box()
    assert box is not None
    return box


def _is_above_bottom_container(app: Page, locator: Locator) -> bool:
    box = _box(locator)
    bottom_top = _box(app.get_by_test_id("stBottom"))["y"]
    return box["y"] + box["height"] <= bottom_top + SUBPIXEL_TOLERANCE


def _tab_through_buttons_above_bottom(app: Page) -> None:
    """Tab forward through all buttons, checking each ends up above stBottom."""
    first = app.get_by_role("button", name="Button 0", exact=True)
    first.focus()
    expect(first).to_be_focused()

    for i in range(1, 40):
        app.keyboard.press("Tab")
        button = app.get_by_role("button", name=f"Button {i}", exact=True)
        expect(button).to_be_focused()
        wait_until(app, lambda button=button: _is_above_bottom_container(app, button))


def test_tab_keeps_focused_widget_above_chat_input(app: Page):
    """Moving focus forwards scrolls each widget out from under the chat input.

    Regression test for WCAG 2.4.11 (Focus Not Obscured).
    """
    app.set_viewport_size({"width": 1280, "height": 720})
    _tab_through_buttons_above_bottom(app)


def test_tab_accounts_for_a_taller_chat_input(app: Page):
    """The reserved space follows the chat input as it grows.

    The chat input itself is in the bottom container, so typing in it must not
    scroll the page.
    """
    app.set_viewport_size({"width": 1280, "height": 720})
    first = app.get_by_role("button", name="Button 0", exact=True)
    expect(first).to_be_in_viewport()
    chat_input = app.get_by_test_id("stChatInputTextArea")
    bottom = app.get_by_test_id("stBottom")
    initial_height = _box(bottom)["height"]

    chat_input.focus()
    app.keyboard.type("line 1")
    chat_input.fill("line 1\nline 2\nline 3\nline 4\nline 5")
    # The textarea grows with its content, and the bottom container with it.
    wait_until(app, lambda: _box(bottom)["height"] > initial_height)
    expect(chat_input).to_be_focused()
    # Focusing and typing in the chat input left the page where it was.
    expect(first).to_be_in_viewport()

    _tab_through_buttons_above_bottom(app)
