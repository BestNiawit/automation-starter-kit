*** Settings ***
Documentation    Browser session management keywords.


*** Keywords ***
Open Browser Session
    [Documentation]    Initialize session variables and open browser.
    [Arguments]    ${path}=/
    session_variables.Initialize Session Variables
    ${base_url}=        config_loader.Get Base Url
    ${browser_name}=    config_loader.Get Env Value    browser.name    env=${SESSION_ENV}    default=${DEFAULT_BROWSER}
    ${driver_path}=     config_loader.Get Env Value    browser.driver_path    env=${SESSION_ENV}    default=${EMPTY}
    ${headless}=        config_loader.Get Env Value    browser.headless    env=${SESSION_ENV}    default=${False}
    ${implicit_wait}=   config_loader.Get Env Value    browser.implicit_wait    env=${SESSION_ENV}    default=5
    ${timeout}=         config_loader.Get Env Value    browser.timeout    env=${SESSION_ENV}    default=15
    ${target_url}=      BuiltIn.Catenate    SEPARATOR=    ${base_url}    ${path}
    ui_keywords.Open Browser To URL    ${target_url}    ${browser_name}    ${headless}    ${timeout}    ${driver_path}
    SeleniumLibrary.Set Selenium Implicit Wait    ${implicit_wait}

Close Browser Session
    [Documentation]    Close all browser instances.
    SeleniumLibrary.Close All Browsers

Capture Screenshot On Failure
    [Documentation]    Capture screenshot when current test failed.
    BuiltIn.Run Keyword If Test Failed    SeleniumLibrary.Capture Page Screenshot
