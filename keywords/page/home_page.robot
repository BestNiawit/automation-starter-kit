*** Settings ***
Documentation    Home page keywords.


*** Keywords ***
Verify Home Page Welcome Message Should Be Displayed
    [Documentation]    Verify welcome message is visible on home page.
    ui_keywords.Wait Until Element Is Ready    ${HOME_WELCOME_MESSAGE_LOCATOR}
    SeleniumLibrary.Element Should Be Visible    ${HOME_WELCOME_MESSAGE_LOCATOR}
    SeleniumLibrary.Element Should Contain    ${HOME_WELCOME_MESSAGE_LOCATOR}    ${home_page['welcome_message']}
