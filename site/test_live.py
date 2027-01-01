from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome",headless=True)
    page=browser.new_page()
    page.set_default_timeout(7000)
    page.goto("https://berneda.com/teebi-sql/")
    for width in [1280,375]:
        page.set_viewport_size(dict(width=width,height=820))
        for i in range(7):
            page.locator('#tabs button').nth(i).click()
            page.wait_for_selector('#output td')
            assert page.locator('#output tr').count()==[5,5,5,5,3,7,3][i]
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        print(width,'OK')
    page.locator('[data-kind="restaurants"]').click()
    page.wait_for_selector('#output td')
    page.fill('#sql',page.input_value('#sql').replace('>= 0','>= 999'))
    page.keyboard.press('Control+Enter')
    page.wait_for_selector('#output td')
    assert page.locator('#output tr').count()==5
    for url in ['?kind=other&min=0','?kind=csv&min=1234','?kind=csv&min=bad',
                '?kind=files&min=0&path=sample.csv', '?kind=files&min=0&sql=SELECT',
                '?kind=files&min=0&url=example', '?kind=files&min[]=1']:
        assert page.request.get('https://berneda.com/teebi-sql/query.php'+url).status==400
    print('validation OK')
    browser.close()
