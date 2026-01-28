"""Shared Chrome/UC driver factory for all cron scrapers.

Goal: one place to configure Chrome options + driver resolution (uc/webdriver_manager/
Selenium Manager) so cron scripts don't duplicate setup logic.
"""

from __future__ import annotations

import os
import platform
import random
from typing import Iterable, Optional, Sequence, Tuple, Union

from selenium import webdriver
from selenium.webdriver.chrome.service import Service

from .constants import Constants

try:  # optional dependency
    import undetected_chromedriver as uc  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    uc = None

try:  # optional dependency
    from webdriver_manager.chrome import ChromeDriverManager  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    ChromeDriverManager = None


def _first_existing_path(candidates: Sequence[str]) -> Optional[str]:
    for p in candidates:
        if p and os.path.exists(p):
            return p
    return None


def _maybe_patch_uc_cleanup(driver) -> None:
    """Avoid Windows handle errors during undetected-chromedriver cleanup."""

    if platform.system() != "Windows":
        return
    try:
        original_del = driver.__class__.__del__

        def safe_del(self_driver):
            try:
                original_del(self_driver)
            except (OSError, Exception):
                pass

        driver.__class__.__del__ = safe_del
    except Exception:
        pass


def get_driver(
    driver_type: str = "",
    *,
    headless: bool = False,
    use_uc: Optional[bool] = None,
    return_options: Optional[bool] = None,
    prefer_webdriver_manager: bool = False,
    binary_location: Optional[str] = None,
    binary_location_candidates: Sequence[str] = (),
    driver_location: Optional[str] = None,
    driver_location_candidates: Sequence[str] = (),
    user_agent: Union[str, Sequence[str], None] = None,
    extra_args: Sequence[str] = (),
    remove_webdriver_flag: bool = True,
    uc_version_main: Optional[int] = None,
    uc_use_subprocess: Optional[bool] = None,
) -> Union[Tuple[webdriver.ChromeOptions, webdriver.Chrome], webdriver.Chrome]:
    """Create a Chrome WebDriver with consistent defaults + fallbacks.

    Back-compat:
      - Historically, get_driver(driver_type='uc') returned only `driver`.
      - Otherwise it returned `(options, driver)`.
    Use `return_options=True/False` to force.
    """

    if use_uc is None:
        use_uc = driver_type.lower() == "uc"

    if return_options is None:
        return_options = not use_uc

    # Options class selection
    options: webdriver.ChromeOptions
    if use_uc and uc is not None:
        options = uc.ChromeOptions()  # type: ignore[assignment]
    else:
        options = webdriver.ChromeOptions()

    # Baseline arguments
    if headless:
        # New headless mode is preferred on modern Chrome.
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-popup-blocking")

    # User agent
    if isinstance(user_agent, (list, tuple)):
        if user_agent:
            options.add_argument(f"user-agent={random.choice(list(user_agent))}")
    elif isinstance(user_agent, str) and user_agent.strip():
        options.add_argument(f"user-agent={user_agent.strip()}")

    for arg in extra_args:
        if arg:
            options.add_argument(arg)

    # Anti-detection toggles (works for regular selenium options)
    if remove_webdriver_flag:
        try:
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option("useAutomationExtension", False)
        except Exception:
            pass

    # Binary location resolution
    if binary_location is None:
        binary_location = getattr(Constants, "BINARY_LOCATION", None)
    if not binary_location:
        default_candidates = []
        if platform.system() == "Windows":
            default_candidates.append(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
        else:
            default_candidates.append("/usr/bin/google-chrome")
        binary_location = _first_existing_path(list(binary_location_candidates) + default_candidates)

    if binary_location and os.path.exists(binary_location):
        try:
            options.binary_location = binary_location
        except Exception:
            pass

    # Driver (chromedriver) location resolution (regular selenium only)
    service: Optional[Service] = None
    if not use_uc:
        if driver_location is None:
            driver_location = getattr(Constants, "DRIVER_LOCATION", None)
        if driver_location and os.path.exists(driver_location):
            service = Service(driver_location)
        else:
            candidate = _first_existing_path(list(driver_location_candidates))
            if candidate:
                service = Service(candidate)
            elif prefer_webdriver_manager and ChromeDriverManager is not None:
                service = Service(ChromeDriverManager().install())

    # Create driver
    if use_uc and uc is not None:
        kwargs = {}
        if uc_version_main is not None:
            kwargs["version_main"] = uc_version_main
        if uc_use_subprocess is not None:
            kwargs["use_subprocess"] = uc_use_subprocess
        driver = uc.Chrome(options=options, **kwargs)  # type: ignore[misc]
        _maybe_patch_uc_cleanup(driver)
    else:
        if service is not None:
            driver = webdriver.Chrome(service=service, options=options)
        else:
            driver = webdriver.Chrome(options=options)

    if remove_webdriver_flag:
        try:
            driver.execute_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )
        except Exception:
            pass

    return (options, driver) if return_options else driver
