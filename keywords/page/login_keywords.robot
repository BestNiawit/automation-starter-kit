*** Settings ***
Documentation    Login page keywords.


*** Keywords ***
Open Login Page
    [Documentation]    Open login page from current base URL.
    ${target_url}=    BuiltIn.Catenate    SEPARATOR=    ${SESSION_BASE_URL}
    SeleniumLibrary.Go To    ${target_url}

Input Username
    [Documentation]    Input username into login form.
    [Arguments]    ${username}
    ui_keywords.Input Text When Ready    ${LOGIN_USERNAME_INPUT_LOCATOR}    ${username}

Enter Password
    [Documentation]    Input password into login form.
    [Arguments]    ${password}
    ui_keywords.Input Password When Ready    ${LOGIN_PASSWORD_INPUT_LOCATOR}    ${password}

Submit Login Form
    [Documentation]    Submit login form.
    ui_keywords.Click Button When Element Is Visible    ${LOGIN_SUBMIT_BUTTON_LOCATOR}

Username Field Should Be Visible
    [Documentation]    Verify username field is visible.
    ui_keywords.Wait Until Element Is Ready    ${LOGIN_USERNAME_INPUT_LOCATOR}

Password Field Should Be Visible
    [Documentation]    Verify password field is visible.
    ui_keywords.Wait Until Element Is Ready    ${LOGIN_PASSWORD_INPUT_LOCATOR}

Fill AT Credentials
    [Documentation]    Fill username and password fields.
    [Arguments]    ${username}    ${password}
    ui_keywords.Input Text When Ready    ${LOGIN_USERNAME_INPUT_LOCATOR}    ${username}
    ui_keywords.Input Password When Ready    ${LOGIN_PASSWORD_INPUT_LOCATOR}    ${password}
