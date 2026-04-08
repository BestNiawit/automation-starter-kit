*** Settings ***
Documentation    Job position management feature-level keywords.


*** Keywords ***
Announcement Form Default Fields Should Be Pre-filled
    [Documentation]    Fill required announcement fields and submit.
    [Arguments]    ${professional_experiences}    ${year_professional_experiences}    ${input_language_description}
    job_position_keywords.Slect Type Of Employee
    job_position_keywords.Select Sub Menu On Announcement Page    ${announcement_page['tab_position_info']}
    job_position_keywords.Input Professional Experiences    ${professional_experiences}
    job_position_keywords.Input Year Of Professional Experiences    ${year_professional_experiences}
    job_position_keywords.Input Language Description    ${input_language_description}
    job_position_keywords.Select Sub Menu On Announcement Page    ${announcement_page['tab_manage_position']}
    job_position_keywords.Select Sub Menu On Announcement Page    ${announcement_page['tab_exam_info']}
    job_position_keywords.Select Sub Menu On Announcement Page    ${announcement_page['tab_form_personal']}
    job_position_keywords.Select Sub Menu On Announcement Page    ${announcement_page['tab_form_upload']}
    job_position_keywords.Click Save Announcement Button
