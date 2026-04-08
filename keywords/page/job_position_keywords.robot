*** Settings ***
Documentation    Job position management page keywords.


*** Keywords ***
Navigate To Job Position Management Menu
    [Documentation]    Open job position management page from recruit menu.
    ui_keywords.Click Element When Visible    ${JOB_RECRUIT_LOCATOR}
    SeleniumLibrary.Wait Until Element Is Visible    ${JOB_POSITION_MENU_LOCATOR}    timeout=10s
    ui_keywords.Click Element When Visible    ${JOB_POSITION_MENU_LOCATOR}

Verify Job Position Management Page Should Be Displayed
    [Documentation]    Verify job position management page header is visible.
    ui_keywords.Wait Until Element Is Ready    ${JOB_POSITION_PAGE_HEADER_LOCATOR}

Vacant Position Section Should Be Visible
    [Documentation]    Verify vacant position summary section is visible.
    ui_keywords.Wait Until Element Is Ready    ${VACANT_POSITION_SECTION_LOCATOR}
    SeleniumLibrary.Element Should Be Visible    ${VACANT_POSITION_SECTION_LOCATOR}

Vacant Position Count Should Be Displayed
    [Documentation]    Verify vacant position count is shown.
    ui_keywords.Wait Until Element Is Ready    ${VACANT_POSITION_COUNT_LOCATOR}
    ${count}=    SeleniumLibrary.Get Text    ${VACANT_POSITION_COUNT_LOCATOR}
    BuiltIn.Should Not Be Empty    ${count}

Soon Vacant Position Section Should Be Visible
    [Documentation]    Verify soon-vacant summary section is visible.
    ui_keywords.Wait Until Element Is Ready    ${SOON_VACANT_SECTION_LOCATOR}
    SeleniumLibrary.Element Should Be Visible    ${SOON_VACANT_SECTION_LOCATOR}

Soon Vacant Position Count Should Be Displayed
    [Documentation]    Verify soon-vacant position count is shown.
    ui_keywords.Wait Until Element Is Ready    ${SOON_VACANT_COUNT_LOCATOR}
    ${count}=    SeleniumLibrary.Get Text    ${SOON_VACANT_COUNT_LOCATOR}
    BuiltIn.Should Not Be Empty    ${count}

Select Company From Dropdown
    [Documentation]    Select company filter from dropdown.
    [Arguments]    ${company_name}
    ui_keywords.Click Element When Visible    ${SEARCH_COMPANY_DROPDOWN_LOCATOR}
    ${select_company_dropdown}=    ui_keywords.Replace String
    ...    ${SELECT_COMPANY_DROPDOWN_LOCATOR}
    ...    {{company_name}}
    ...    ${company_name}
    ui_keywords.Click Element When Visible    ${select_company_dropdown}

Select Department From Dropdown
    [Documentation]    Select department filter from dropdown.
    [Arguments]    ${department_name}
    ui_keywords.Click Element When Visible    ${SEARCH_DEPARTMENT_DROPDOWN_LOCATOR}
    ${select_department_dropdown}=    ui_keywords.Replace String
    ...    ${SELECT_DEPARTMENT_DROPDOWN_LOCATOR}
    ...    {{department_name}}
    ...    ${department_name}
    ui_keywords.Click Element When Visible    ${select_department_dropdown}

Input Position Code Search
    [Documentation]    Input position code in search field.
    [Arguments]    ${position_code}
    ui_keywords.Input Text When Ready    ${SEARCH_POSITION_CODE_INPUT_LOCATOR}    ${position_code}

Position List Should Be Displayed
    [Documentation]    Verify position list has at least one row.
    ui_keywords.Wait Until Element Is Ready    ${POSITION_LIST_TABLE_LOCATOR}
    ${row_count}=    SeleniumLibrary.Get Element Count    ${POSITION_LIST_ROWS_LOCATOR}
    BuiltIn.Should Be True    ${row_count} > 0    msg=ไม่พบรายการตำแหน่งงานในตาราง

Position List Should Contain Position Name
    [Documentation]    Verify position list contains expected position name.
    [Arguments]    ${position_name}
    ui_keywords.Wait Until Element Is Ready    ${POSITION_LIST_TABLE_LOCATOR}
    BuiltIn.Wait Until Keyword Succeeds    15s    1s
    ...    Position List Should Contain Position Name With Retry
    ...    ${position_name}

Position List Should Contain Position Name With Retry
    [Documentation]    Retry helper for position name assertion.
    [Arguments]    ${position_name}
    ui_keywords.Wait Until Element Is Ready    ${POSITION_LIST_TABLE_LOCATOR}
    ${table_text}=    SeleniumLibrary.Get Text    ${POSITION_LIST_TABLE_LOCATOR}
    BuiltIn.Should Contain    ${table_text}    ${position_name}

Click Create Announcement Icon
    [Documentation]    Click create announcement icon for selected company row.
    [Arguments]    ${company_name}
    ${create_announcement_icon_locator}=    ui_keywords.Replace String
    ...    ${CREATE_ANNOUNCEMENT_ICON_LOCATOR}
    ...    {{company_name}}
    ...    ${company_name}
    ui_keywords.Click Element When Visible    ${create_announcement_icon_locator}

Verify Create Announcement Page Should Be Displayed
    [Documentation]    Verify create announcement page is visible.
    ui_keywords.Wait Until Element Is Ready    ${ANNOUNCEMENT_FORM_HEADER_LOCATOR}

Select Sub Menu On Announcement Page
    [Documentation]    Select a tab on announcement page.
    [Arguments]    ${sub_menu}
    ${sub_menu_locator}=    ui_keywords.Replace String
    ...    ${SUB_MENE_LOCATOR}
    ...    {{sub_menu}}
    ...    ${sub_menu}
    ui_keywords.Click Element When Visible    ${sub_menu_locator}

Input Professional Experiences
    [Documentation]    Input professional experiences description.
    [Arguments]    ${professional_experiences}
    ui_keywords.Input Text When Ready    ${PROFESSIONAL_EXPERIENCES_LOCATOR}    ${professional_experiences}

Input Year Of Professional Experiences
    [Documentation]    Input years of professional experiences.
    [Arguments]    ${year_professional_experiences}
    ui_keywords.Input Text When Ready    ${YEAT_PROFESSIONAL_EXPERIENCES_LOCATOR}    ${year_professional_experiences}

Slect Type Of Employee
    [Documentation]    Select employee type on announcement form.
    [Arguments]    ${employee_type}=พนักงานปกติ
    ${select_type_employee_locator}=    ui_keywords.Replace String
    ...    ${SELECT_TYPE_EMPLOYEE_LOCATOR}
    ...    {{employee_type}}
    ...    ${employee_type}
    ui_keywords.Click Element When Visible    ${select_type_employee_locator}

Input Language Description
    [Documentation]    Input language description and wait for UI update.
    [Arguments]    ${text}
    ui_keywords.Input Text When Ready    ${LANGUAGE_DESCRIPTION_LOCATOR}    ${text}
    BuiltIn.Sleep    0.2s

Click Save Announcement Button
    [Documentation]    Click save button on announcement form.
    ui_keywords.Click Button When Element Is Visible    ${ANNOUNCEMENT_SAVE_BUTTON_LOCATOR}

Verify Able To Carate Announcement Successfully
    [Documentation]    Verify success modal is displayed after saving.
    ui_keywords.Wait Until Element Is Ready    ${MODEL_CREATE_ANNOUNCEMENT_LOCATOR}
