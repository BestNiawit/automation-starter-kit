*** Settings ***
Documentation    Authentication flow keywords.


*** Keywords ***
User Logs In Successfully
    [Documentation]    Open login page and submit credentials.
    [Arguments]    ${username}    ${password}
    login_keywords.Open Login Page
    login_keywords.Input Username    ${username}
    login_keywords.Enter Password    ${password}
    login_keywords.Submit Login Form

User Opens AT Login And Fills Credentials
    [Documentation]    Open login page and fill credentials without submitting.
    [Arguments]    ${username}    ${password}
    login_keywords.Open Login Page
    login_keywords.Username Field Should Be Visible
    login_keywords.Password Field Should Be Visible
    login_keywords.Fill AT Credentials    ${username}    ${password}
