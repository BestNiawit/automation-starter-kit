# robocop: disable=too-many-calls-in-keyword
*** Settings ***
Documentation    Common UI interaction keywords.
Library     OperatingSystem
Library     String
Library     SeleniumLibrary


*** Keywords ***
Open Browser To URL
    [Documentation]    Open browser with options and set Selenium timeout.
    [Arguments]    ${url}    ${browser}=chrome    ${headless}=${True}    ${timeout}=15s    ${driver_path}=${EMPTY}
    ${is_headless}=    BuiltIn.Convert To Boolean    ${headless}
    ${chrome_options}=    Build Chrome Options    ${is_headless}
    Open Browser With Optional Driver Path    ${url}    ${browser}    ${chrome_options}    ${driver_path}
    SeleniumLibrary.Set Selenium Timeout    ${timeout}

Build Chrome Options
    [Documentation]    Build Chrome options for test execution.
    [Arguments]    ${is_headless}
    ${chrome_options}=    BuiltIn.Evaluate    __import__('selenium.webdriver').webdriver.ChromeOptions()
    ${window_size_arg}=    BuiltIn.Set Variable    --window-size=1920,1080
    IF    ${is_headless}
        BuiltIn.Call Method    ${chrome_options}    add_argument    --headless
    END
    BuiltIn.Call Method    ${chrome_options}    add_argument    ${window_size_arg}
    BuiltIn.Call Method    ${chrome_options}    add_argument    --no-sandbox
    BuiltIn.Call Method    ${chrome_options}    add_argument    --disable-dev-shm-usage
    RETURN    ${chrome_options}

Open Browser With Optional Driver Path
    [Documentation]    Open browser using explicit driver path when provided, otherwise let Selenium auto-detect.
    [Arguments]    ${url}    ${browser}    ${chrome_options}    ${driver_path}
    ${has_driver_path}=    BuiltIn.Evaluate    bool('''${driver_path}'''.strip())
    IF    ${has_driver_path}
        ${abs_driver_path}=    BuiltIn.Evaluate    __import__('os').path.abspath(r'''${driver_path}''')
        SeleniumLibrary.Open Browser
        ...    ${url}
        ...    ${browser}
        ...    options=${chrome_options}
        ...    executable_path=${abs_driver_path}
    ELSE
        SeleniumLibrary.Open Browser    ${url}    ${browser}    options=${chrome_options}
    END

Wait Until Element Is Ready
    [Documentation]    Wait until element is visible.
    [Arguments]    ${locator}    ${timeout}=10s
    SeleniumLibrary.Wait Until Element Is Visible    ${locator}    ${timeout}

Click Element When Visible
    [Documentation]    Find and click element with fallback scrolling and JS click.
    [Arguments]    ${locator}    ${timeout}=10s
    ${found}=    BuiltIn.Set Variable    False

    FOR    ${i}    IN RANGE    5
        ${is_visible}=    BuiltIn.Run Keyword And Return Status
        ...    SeleniumLibrary.Element Should Be Visible    ${locator}
        IF    ${is_visible}
            ${found}=    BuiltIn.Set Variable    True
            BREAK
        END
        SeleniumLibrary.Execute JavaScript    window.scrollBy(0, 500)
        BuiltIn.Sleep    0.2s
    END

    IF    '${found}' == 'False'
        FOR    ${i}    IN RANGE    5
            SeleniumLibrary.Execute JavaScript    window.scrollBy(0, -500)
            ${is_visible}=    BuiltIn.Run Keyword And Return Status
            ...    SeleniumLibrary.Element Should Be Visible    ${locator}
            IF    ${is_visible}
                ${found}=    BuiltIn.Set Variable    True
                BREAK
            END
            BuiltIn.Sleep    0.2s
        END
    END

    IF    '${found}' == 'False'
        BuiltIn.Fail    Element not found after scrolling: ${locator}
    END

    SeleniumLibrary.Scroll Element Into View    ${locator}
    SeleniumLibrary.Wait Until Element Is Enabled    ${locator}    ${timeout}
    ${clicked}=    BuiltIn.Run Keyword And Return Status
    ...    SeleniumLibrary.Click Element    ${locator}
    IF    not ${clicked}
        ${el}=    SeleniumLibrary.Get WebElement    ${locator}
        SeleniumLibrary.Execute JavaScript    arguments[0].click();    ${el}
    END

Click Button When Element Is Visible
    [Documentation]    Wait and click button element.
    [Arguments]    ${locator}    ${timeout}=10s
    ui_keywords.Wait Until Element Is Ready    ${locator}    ${timeout}
    SeleniumLibrary.Click Button    ${locator}

Input Text When Ready
    [Documentation]    Wait for element and input text.
    [Arguments]    ${locator}    ${text}    ${timeout}=10s    ${clear}=${True}
    ui_keywords.Wait Until Element Is Ready    ${locator}    ${timeout}
    ${should_clear}=    BuiltIn.Convert To Boolean    ${clear}
    IF    ${should_clear}
        SeleniumLibrary.Clear Element Text    ${locator}
    END
    SeleniumLibrary.Input Text    ${locator}    ${text}

Input Password When Ready
    [Documentation]    Wait for element and input password.
    [Arguments]    ${locator}    ${password}    ${timeout}=10s    ${clear}=${True}
    ui_keywords.Wait Until Element Is Ready    ${locator}    ${timeout}
    ${should_clear}=    BuiltIn.Convert To Boolean    ${clear}
    IF    ${should_clear}
        SeleniumLibrary.Clear Element Text    ${locator}
    END
    SeleniumLibrary.Input Password    ${locator}    ${password}

Click Element With JavaScript
    [Documentation]    Click element using JavaScript.
    [Arguments]    ${locator}    ${timeout}=10s
    SeleniumLibrary.Wait Until Element Is Visible    ${locator}    ${timeout}
    ${element}=    SeleniumLibrary.Get WebElement    ${locator}
    SeleniumLibrary.Execute Javascript    arguments[0].click();    ARGUMENTS    ${element}

Replace String
    [Documentation]    Replace text fragment and return updated text.
    [Arguments]    ${text}    ${search_for}    ${replace_with}
    ${updated_text}=    String.Replace String    ${text}    ${search_for}    ${replace_with}
    RETURN    ${updated_text}
