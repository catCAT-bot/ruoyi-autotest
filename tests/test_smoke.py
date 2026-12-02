def test_browser_works(page):
    page.set_content("<h1 id='title'>Hello Playwright</h1>")
    assert page.inner_text("#title") == "Hello Playwright"