"""
Test: Login BankingApp - Credenciais Validas
Generated: 2026-12-14T20:00:06.722258
Description: Teste de login com credenciais validas no app BankingApp
Framework: Appium Python
"""

# This file was auto-generated from natural language specification.
# Do not edit manually - regenerate from the source TestSpec instead.


import pytest
import allure
from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.options.ios import XCUITestOptions
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import logging

class TestLoginBankingappCredenciaisValidas:

    @pytest.fixture(scope="class")
    def driver(self, device_config):
        """Initialize Appium driver."""
        options = self._get_driver_options(device_config)
        driver = webdriver.Remote("http://localhost:4723", options=options)
        driver.implicitly_wait(10)
        yield driver
        driver.quit()

    @pytest.fixture(scope="session")
    def device_config(self):
        """Device configuration from TestSpec."""
        return {"platform": "android", "device_serial": "emulator-5554", "app_package": null, "app_activity": null, "app_path": null, "orientation": "portrait", "grant_permissions": True, "disable_animations": True}

    @allure.story("Teste de login com credenciais validas no app BankingApp")
    @allure.severity(allure.severity_level.MEDIUM)
    def test_main(self, driver, device_config):
        """Teste de login com credenciais validas no app BankingApp"""
        # Step 1: deve ser direcionado para Home da área Logada com o saldo \"R$ 12.345,67\"
        with allure.step("deve ser direcionado para Home da área Logada com o saldo \"R$ 12.345,67\""):
            driver.press_keycode(3)  # Home key


    def _get_driver_options(self, device_config):
        """Create Appium driver options from device config."""
        if device_config.get("platform") == "ios":
            options = XCUITestOptions()
        else:
            options = UiAutomator2Options()

        if device_config.get("device_serial"):
            options.set_capability("udid", device_config["device_serial"])
        if device_config.get("app_package"):
            options.set_capability("appPackage", device_config["app_package"])
        if device_config.get("app_activity"):
            options.set_capability("appActivity", device_config["app_activity"])
        if device_config.get("app_path"):
            options.set_capability("app", device_config["app_path"])
        options.set_capability("autoGrantPermissions", device_config.get("grant_permissions", True))
        options.set_capability("skipDeviceInitialization", True)
        options.set_capability("disableIdLocatorAutocompletion", True)
        return options

    def _parse_coordinates(self, coord_str):
        """Parse coordinate string "x,y" into tuple."""
        x, y = map(int, coord_str.split(","))
        return x, y