*** Settings ***
Library    SSHLibrary

*** Variables ***
${ADMIN_USER}    admin
${ADMIN_PASSWORD}    Nethesis,1234
${module_id}    ${EMPTY}

*** Keywords ***
Login to cluster-admin
    New Page    https://${NODE_ADDR}/cluster-admin/
    Fill Text    text="Username"    ${ADMIN_USER}
    Click    button >> text="Continue"
    Fill Text    text="Password"    ${ADMIN_PASSWORD}
    Click    button >> text="Log in"
    Wait For Elements State    css=#main-content    visible    timeout=10s

*** Test Cases ***
Check if betterrepo is installed correctly
    ${output}  ${rc} =    Execute Command    add-module ${IMAGE_URL} 1
    ...    return_rc=True
    Should Be Equal As Integers    ${rc}  0
    &{output} =    Evaluate    ${output}
    Set Global Variable    ${module_id}    ${output.module_id}

Check get-configuration and configure-module
    ${output}  ${rc} =    Execute Command    api-cli run module/${module_id}/get-configuration
    ...    return_rc=True
    Should Be Equal As Integers    ${rc}  0
    ${rc} =    Execute Command    api-cli run module/${module_id}/configure-module --data '{"catalog_enabled":true,"show_testing_by_default":false,"auto_pin_on_install":true}'
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0

Check get-overview and repository priority actions
    ${output}  ${rc} =    Execute Command    api-cli run module/${module_id}/get-overview --data '{"include_catalog":false,"force_refresh":false}'
    ...    return_rc=True
    Should Be Equal As Integers    ${rc}  0
    ${rc} =    Execute Command    api-cli run module/${module_id}/set-repo-priority --data '{"name":"default","priority":110}'
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0
    ${rc} =    Execute Command    api-cli run module/${module_id}/set-repo-priority --data '{"name":"default","priority":null}'
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0

Check set-instance-policy and refresh-cache
    ${rc} =    Execute Command    api-cli run module/${module_id}/set-instance-policy --data '{"instance":"${module_id}","repository":"default","version_track":"1.x"}'
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0
    ${rc} =    Execute Command    api-cli run module/${module_id}/set-instance-policy --data '{"instance":"${module_id}","repository":"","version_track":""}'
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0
    ${rc} =    Execute Command    api-cli run module/${module_id}/refresh-cache
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0

Take screenshots
    [Tags]    ui
    Import Library    Browser
    New Browser    chromium    headless=True
    New Context    ignoreHTTPSErrors=True
    Login to cluster-admin
    Go To    https://${NODE_ADDR}/cluster-admin/#/apps/${module_id}
    Wait For Elements State    iframe >>> h2 >> text="Discover"    visible    timeout=15s
    Sleep    3s
    Take Screenshot    filename=${OUTPUT DIR}/browser/screenshot/1._Discover.png
    Click    iframe >>> a.bx--side-nav__link >> text="Installed & Updates"
    Wait For Elements State    iframe >>> h2 >> text="Installed & Updates"    visible    timeout=15s
    Sleep    2s
    Take Screenshot    filename=${OUTPUT DIR}/browser/screenshot/2._Installed.png
    Click    iframe >>> a.bx--side-nav__link >> text="Repositories"
    Wait For Elements State    iframe >>> h2 >> text="Repositories"    visible    timeout=15s
    Sleep    2s
    Take Screenshot    filename=${OUTPUT DIR}/browser/screenshot/3._Repositories.png
    Click    iframe >>> a.bx--side-nav__link >> text="Settings"
    Wait For Elements State    iframe >>> h2 >> text="Settings"    visible    timeout=15s
    Sleep    2s
    Take Screenshot    filename=${OUTPUT DIR}/browser/screenshot/4._Settings.png
    Close Browser

Check if betterrepo is removed correctly
    ${rc} =    Execute Command    remove-module --no-preserve ${module_id}
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0
